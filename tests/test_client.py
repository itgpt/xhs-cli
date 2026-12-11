from types import SimpleNamespace

import pytest

from xhs_cli.client import XHSClient
from xhs_cli.errors import ApiError, AuthError
from xhs_cli.session import SessionData, SessionStore


class FakePc:
    def __init__(self):
        self.cookies = "a1=x; web_session=y"
        self.user_id = "u1"
        self.cookie_source_url = "https://edith.xiaohongshu.com"
        self.local_storage = {"k": "v"}
        self.session_storage = {}
        self.host_cookies_snapshot = lambda: {"h": {"a": "b"}}

    def export_host_cookie_state(self):
        return {"values": {"h": {"a": "b"}}, "order": []}


def test_restore_skips_bootstrap_when_user_id_saved(tmp_path, monkeypatch):
    store = SessionStore(tmp_path / "s.json")
    store.save(SessionData(cookies="a1=x; web_session=y", user_id="u1"))
    import xhs_cli.client as mod

    captured = {}

    def fake_from_cookie(cls, cookie, **kwargs):
        captured.update(kwargs)
        return FakePc()

    monkeypatch.setattr(mod.XHSPcAuth, "from_cookie", classmethod(fake_from_cookie))
    assert XHSClient(store).auth.pc is not None
    assert captured["bootstrap"] is False
    assert captured["user_id"] == "u1"


def test_pc_property_skips_unnecessary_bootstrap(monkeypatch):
    import xhs_cli.client as mod

    client = XHSClient(SessionStore())
    client._auth = SimpleNamespace(pc=SimpleNamespace(user_id="u1"))

    class Api:
        def __init__(self, pc):
            pass

        def bootstrap(self):
            raise AssertionError("bootstrap must not run")

    monkeypatch.setattr(mod, "XHS_Apis", Api)
    assert client.pc is not None


def test_login_failure_maps_to_auth_error():
    with pytest.raises(AuthError):
        XHSClient(SessionStore()).call(lambda: (False, "登录已过期", None))


def test_call_applies_optional_delay(monkeypatch):
    import xhs_cli.client as mod

    slept = []
    monkeypatch.setattr(mod.random, "gauss", lambda mu, sigma: 1.5)
    monkeypatch.setattr(mod.time, "sleep", slept.append)
    client = XHSClient(SessionStore(), delay=1.0)
    assert client.call(lambda: (True, "ok", {"x": 1})) == {"x": 1}
    assert slept == [1.5]


def test_inner_unwraps_data_envelope():
    client = XHSClient(SessionStore())
    assert client.inner({"data": {"a": 1}}) == {"a": 1}
    assert client.inner({"a": 1}) == {"a": 1}
    assert client.inner([1, 2]) == [1, 2]


def test_call_unwraps_triple():
    client = XHSClient(SessionStore())
    assert client.call(lambda: (True, "ok", {"x": 1})) == {"x": 1}


def test_call_raises_on_failure():
    client = XHSClient(SessionStore())
    with pytest.raises(ApiError):
        client.call(lambda: (False, "no", None))
    with pytest.raises(ApiError):
        client.call(lambda: {"success": False, "msg": "bad"})
    with pytest.raises(ApiError):
        client.call(lambda: {"code": 401, "msg": "expired"})


def test_normalize_and_parse_urls():
    client = XHSClient(SessionStore())
    assert client.normalize_note_url("abc") == "https://www.xiaohongshu.com/explore/abc"
    url = "https://www.xiaohongshu.com/explore/123?xsec_token=t&xsec_source=pc_feed"
    assert client.normalize_note_url(url) == url
    assert client.parse_note_url(url) == ("123", "t")
    user = "https://www.xiaohongshu.com/user/profile/u1?xsec_token=t&xsec_source=pc_search"
    assert client.parse_user_url(user) == ("u1", "t", "pc_search")


def test_paginate_limit_and_all():
    def fetch(cursor):
        if cursor == "":
            return [1, 2], "c2"
        return [3], None

    client = XHSClient(SessionStore())
    assert client.paginate(fetch, 2) == [1, 2]
    assert client.paginate(fetch, None) == [1, 2, 3]


def test_missing_session_raises_auth_error(tmp_path, monkeypatch):
    monkeypatch.delenv("COOKIES", raising=False)
    import xhs_cli.client as mod

    monkeypatch.setattr(mod, "load_dotenv", lambda: None)
    client = XHSClient(SessionStore(tmp_path / "none.json"))
    with pytest.raises(AuthError):
        _ = client.auth


def test_expired_session_maps_to_auth_error(tmp_path, monkeypatch):
    store = SessionStore(tmp_path / "s.json")
    store.save(SessionData(cookies="a1=x; web_session=y"))
    import xhs_cli.client as mod

    monkeypatch.setattr(
        mod.XHSPcAuth,
        "from_cookie",
        classmethod(lambda cls, c, **kw: (_ for _ in ()).throw(RuntimeError("expired"))),
    )
    with pytest.raises(AuthError):
        _ = XHSClient(store).auth


def test_env_cookie_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("COOKIES", "a1=x; web_session=y")
    import xhs_cli.client as mod

    monkeypatch.setattr(mod, "load_dotenv", lambda: None)
    captured = {}

    def fake_from_cookie(cls, cookie, **kwargs):
        captured["cookie"] = cookie
        return FakePc()

    monkeypatch.setattr(mod.XHSPcAuth, "from_cookie", classmethod(fake_from_cookie))
    client = XHSClient(SessionStore(tmp_path / "none.json"))
    assert client.auth.pc is not None
    assert captured["cookie"] == "a1=x; web_session=y"


def test_save_login_roundtrip(tmp_path):
    store = SessionStore(tmp_path / "s.json")
    client = XHSClient(store)

    class FakeAuth:
        pc = FakePc()

    session = client.save_login(FakeAuth(), "qrcode")
    assert session.user_id == "u1"
    assert store.load().cookies == "a1=x; web_session=y"


def test_download_notes_maps_choice(monkeypatch, tmp_path):
    import xhs_cli.client as mod

    calls = {}
    monkeypatch.setattr(mod, "handle_note_info", lambda item: {"note_id": "1"})

    def fake_download(info, path, choice):
        calls["choice"] = choice
        return str(tmp_path / "out")

    monkeypatch.setattr(mod, "download_note", fake_download)
    client = XHSClient(SessionStore())
    fake_pc = type(
        "P",
        (),
        {
            "get_note_info": lambda self, url, proxies=None: (
                True,
                "",
                {"data": {"items": [{"note_card": {}}]}},
            )
        },
    )()
    client._pc = fake_pc
    results = client.download_notes(["https://x/explore/1"], tmp_path, "image")
    assert calls["choice"] == "media-image"
    assert results[0].path == tmp_path / "out"
