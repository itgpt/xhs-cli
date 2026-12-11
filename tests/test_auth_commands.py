import json
from types import SimpleNamespace

import pytest

from xhs_cli.commands import auth as auth_cmd
from xhs_cli.errors import SessionError, UsageError
from xhs_cli.output import Printer


class HumanPrinter(Printer):
    def __init__(self):
        super().__init__(mode="human")
        self.lines = []

    def info(self, text):
        self.lines.append(text)


def _fake_login_auth(monkeypatch):
    class FakePc:
        cookies = "a1=x; web_session=y"
        user_id = "u1"
        cookie_source_url = "https://edith.xiaohongshu.com"
        local_storage = {}
        session_storage = {}
        host_cookies_snapshot = lambda self: {}
        export_host_cookie_state = lambda self: {"values": {}, "order": []}

    class FakeAuth:
        pc = FakePc()

        def close(self):
            pass

    class FakeApi:
        def __init__(self, pc):
            pass

        def get_user_me(self, proxies=None):
            return True, "ok", {"data": {"nickname": "n", "user_id": "u1"}}

    monkeypatch.setattr(
        auth_cmd.XHSUnifiedAuth,
        "from_cookie",
        classmethod(lambda cls, c, **kw: FakeAuth()),
    )
    monkeypatch.setattr(auth_cmd, "XHS_Apis", FakeApi)
    return FakeAuth


class FakePrinter(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.errors = []

    def error(self, message):
        self.errors.append(message)


def fake_ctx(client=None):
    return SimpleNamespace(printer=FakePrinter(), client=client)


def test_login_cookie_saves_session(monkeypatch, tmp_path, capsys):
    calls = {}

    class FakePc:
        cookies = "a1=x; web_session=y"
        user_id = "u1"
        cookie_source_url = "https://edith.xiaohongshu.com"
        local_storage = {}
        session_storage = {}
        host_cookies_snapshot = lambda self: {}
        export_host_cookie_state = lambda self: {"values": {}, "order": []}

    class FakeAuth:
        pc = FakePc()

        def close(self):
            pass

    class FakeApi:
        def __init__(self, pc):
            pass

        def get_user_me(self, proxies=None):
            return True, "ok", {"data": {"nickname": "n", "user_id": "u1"}}

    monkeypatch.setattr(
        auth_cmd.XHSUnifiedAuth,
        "from_cookie",
        classmethod(lambda cls, c, **kw: FakeAuth()),
    )
    monkeypatch.setattr(auth_cmd, "XHS_Apis", FakeApi)

    class FakeClient:
        store = SimpleNamespace(path=tmp_path / "s.json", load=lambda: None)

        def save_login(self, auth, source):
            calls["source"] = source
            return SimpleNamespace()

    args = SimpleNamespace(
        cookie="a1=x; web_session=y",
        cookie_file=None,
        phone=False,
        no_overwrite=False,
        proxy=None,
    )
    assert auth_cmd.cmd_login(args, fake_ctx(FakeClient())) == 0
    assert calls["source"] == "cookie"
    payload = json.loads(capsys.readouterr().out)
    assert payload["session_file"] == str(tmp_path / "s.json")


def test_login_browser_cookie(monkeypatch, tmp_path, capsys):
    _fake_login_auth(monkeypatch)
    monkeypatch.setattr(
        auth_cmd,
        "read_browser_cookie",
        lambda source: "a1=x; web_session=y",
    )

    class FakeClient:
        store = SimpleNamespace(path=tmp_path / "s.json", load=lambda: None)

        def save_login(self, auth, source):
            return SimpleNamespace()

    args = SimpleNamespace(
        cookie=None,
        cookie_file=None,
        phone=False,
        browser="chrome",
        no_overwrite=False,
        proxy=None,
    )
    assert auth_cmd.cmd_login(args, fake_ctx(FakeClient())) == 0
    assert json.loads(capsys.readouterr().out)["session_file"] == str(
        tmp_path / "s.json"
    )


def test_login_refuses_overwrite():
    class FakeClient:
        store = SimpleNamespace(
            load=lambda: SimpleNamespace(cookies="a1=x; web_session=y")
        )

    args = SimpleNamespace(
        cookie="x",
        cookie_file=None,
        phone=False,
        no_overwrite=True,
        proxy=None,
    )
    with pytest.raises(UsageError):
        auth_cmd.cmd_login(args, fake_ctx(FakeClient()))


def test_session_output_redacts_cookie(capsys, tmp_path):
    class FakeStore:
        path = tmp_path / "s.json"

        def load(self):
            return SimpleNamespace(
                saved_at="t",
                user_id="u1",
                login_source="qrcode",
                cookies="SECRET",
                pgy=None,
                qianfan=None,
            )

    client = SimpleNamespace(store=FakeStore())
    args = SimpleNamespace()
    assert auth_cmd.cmd_session(args, fake_ctx(client)) == 0
    out = capsys.readouterr().out
    assert "SECRET" not in out and "u1" in out


def test_whoami_human_unwraps_data():
    class Client:
        pc = SimpleNamespace(get_user_me=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"success": True, "data": {"nickname": "n", "user_id": "u1"}}

    p = HumanPrinter()
    auth_cmd.cmd_whoami(
        SimpleNamespace(), SimpleNamespace(printer=p, client=Client())
    )
    assert any("昵称: n" in line for line in p.lines)


def test_login_recovers_from_corrupt_session(monkeypatch, tmp_path, capsys):
    _fake_login_auth(monkeypatch)

    class Store:
        path = tmp_path / "s.json"

        def load(self):
            raise SessionError("bad")

    class FakeClient:
        store = Store()

        def save_login(self, auth, source):
            return SimpleNamespace()

    args = SimpleNamespace(
        cookie="a1=x; web_session=y",
        cookie_file=None,
        phone=False,
        no_overwrite=False,
        proxy=None,
    )
    assert auth_cmd.cmd_login(args, fake_ctx(FakeClient())) == 0
    assert json.loads(capsys.readouterr().out)["session_file"] == str(
        tmp_path / "s.json"
    )


def test_whoami_missing_session_exits_3(monkeypatch, capsys, tmp_path):
    monkeypatch.delenv("COOKIES", raising=False)
    import xhs_cli.client as mod

    monkeypatch.setattr(mod, "load_dotenv", lambda: None)
    from xhs_cli.main import main

    assert main(["--session-file", str(tmp_path / "none.json"), "whoami"]) == 3
