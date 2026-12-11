from types import SimpleNamespace

import pytest

from xhs_cli.client import XHSClient
from xhs_cli.commands import pgy as pgy_cmd
from xhs_cli.errors import ApiError, AuthError, SessionError, UsageError
from xhs_cli.output import Printer
from xhs_cli.session import SessionStore


def passthrough(fn, *args, **kwargs):
    return fn(*args, **kwargs)


class P(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_users_choice_uses_tree(monkeypatch):
    tree = [{"taxonomy1Tag": {"id": "1", "name": "美妆"}, "taxonomy2Tags": []}]
    seen = {}

    class Api:
        def get_all_categories(self, cookies):
            return tree

        def get_some_user(self, num, cookies, contentTag=None):
            seen["contentTag"] = contentTag
            return []

    client = SimpleNamespace(pgy_cookies=lambda: "pgy=1", call=passthrough)
    monkeypatch.setattr(pgy_cmd, "PuGongYingAPI", lambda: Api())
    args = SimpleNamespace(choice="-1", num=5, page=None)
    pgy_cmd.cmd_pgy_users(args, SimpleNamespace(printer=P(), client=client))
    assert seen["contentTag"] is None


def test_users_requires_choice_format(monkeypatch):
    class Api:
        def get_all_categories(self, cookies):
            return []

        def get_some_user(self, *a, **kw):
            raise AssertionError

    monkeypatch.setattr(pgy_cmd, "PuGongYingAPI", lambda: Api())
    args = SimpleNamespace(choice="bad-choice", num=1, page=None)
    with pytest.raises(UsageError):
        pgy_cmd.cmd_pgy_users(
            args,
            SimpleNamespace(
                printer=P(),
                client=SimpleNamespace(
                    pgy_cookies=lambda: "a1=x", call=passthrough
                ),
            ),
        )


def test_missing_cookie_raises_auth_error():
    client = SimpleNamespace(pgy_cookies=lambda: "")
    with pytest.raises(AuthError):
        pgy_cmd._api(client)


def test_api_parses_cookie_header():
    _, cookies = pgy_cmd._api(
        SimpleNamespace(pgy_cookies=lambda: "a1=x; web_session=y")
    )
    assert isinstance(cookies, dict) and cookies["a1"] == "x"


def test_pgy_me_raises_on_success_false(monkeypatch):
    class Api:
        def get_self_info(self, cookies):
            return {"success": False, "msg": "no"}

    monkeypatch.setattr(pgy_cmd, "PuGongYingAPI", lambda: Api())
    client = XHSClient(SessionStore())
    client.pgy_cookies = lambda: "a1=x"
    with pytest.raises(ApiError):
        pgy_cmd.cmd_pgy_me(
            SimpleNamespace(), SimpleNamespace(printer=P(), client=client)
        )


def test_pgy_login_requires_cookie():
    with pytest.raises(UsageError):
        pgy_cmd.cmd_pgy_login(
            SimpleNamespace(cookie=None, cookie_file=None),
            SimpleNamespace(client=object()),
        )


def test_pgy_login_recovers_from_corrupt_session(tmp_path):
    class Store:
        path = tmp_path / "s.json"

        def load(self):
            raise SessionError("bad")

        def save(self, session):
            self.saved = session

    store = Store()
    args = SimpleNamespace(cookie="a1=x", cookie_file=None)
    ctx = SimpleNamespace(
        printer=P(), client=SimpleNamespace(store=store)
    )
    assert pgy_cmd.cmd_pgy_login(args, ctx) == 0
    assert store.saved.pgy.cookies == "a1=x"


def test_invite_dry_run_does_not_send(monkeypatch):
    sent = []

    class Api:
        def send_invite(self, *a, **kw):
            sent.append(a)
            return {}

    monkeypatch.setattr(pgy_cmd, "PuGongYingAPI", lambda: Api())
    args = SimpleNamespace(
        user_id="u1",
        product="p",
        start="2026-01-01",
        end="2026-02-01",
        content="c",
        contact="me",
        dry_run=True,
    )
    pgy_cmd.cmd_pgy_invite(
        args,
        SimpleNamespace(
            printer=P(),
            client=SimpleNamespace(pgy_cookies=lambda: "x"),
        ),
    )
    assert sent == []
