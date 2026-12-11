import os
import stat

import pytest

from xhs_cli.errors import SessionError
from xhs_cli.session import (
    PlatformCredential,
    SessionData,
    SessionStore,
    default_session_path,
)


def make_session(**kw):
    base = dict(
        version=1,
        saved_at="2026-12-09T12:00:00+08:00",
        login_source="qrcode",
        cookies="a1=x; web_session=y",
        user_id="u1",
        cookie_source_url="https://edith.xiaohongshu.com",
        host_cookies={"edith.xiaohongshu.com": {"acw_tc": "1"}},
        host_cookie_state={"values": {}, "order": []},
        local_storage={"k": "v"},
        session_storage={},
        pgy=None,
        qianfan=None,
    )
    base.update(kw)
    return SessionData(**base)


def test_roundtrip_and_permissions(tmp_path):
    store = SessionStore(tmp_path / "session.json")
    store.save(make_session())
    assert store.load() == make_session()
    assert stat.S_IMODE((tmp_path / "session.json").stat().st_mode) == 0o600
    assert stat.S_IMODE(tmp_path.stat().st_mode) == 0o700


def test_missing_file_returns_none(tmp_path):
    assert SessionStore(tmp_path / "none.json").load() is None


def test_world_readable_session_raises(tmp_path):
    path = tmp_path / "session.json"
    store = SessionStore(path)
    store.save(make_session())
    os.chmod(path, 0o644)
    with pytest.raises(SessionError):
        store.load()


def test_corrupt_file_raises(tmp_path):
    path = tmp_path / "session.json"
    path.write_text("{bad", encoding="utf-8")
    os.chmod(path, 0o600)
    with pytest.raises(SessionError):
        SessionStore(path).load()


def test_missing_cookies_raises(tmp_path):
    path = tmp_path / "session.json"
    path.write_text('{"version": 1}', encoding="utf-8")
    os.chmod(path, 0o600)
    with pytest.raises(SessionError):
        SessionStore(path).load()


def test_clear_main_keeps_platform_credentials(tmp_path):
    store = SessionStore(tmp_path / "session.json")
    cred = PlatformCredential(cookies="pgy=1", saved_at="x")
    store.save(make_session(pgy=cred))
    updated = store.clear_main()
    assert updated is not None and updated.cookies == "" and updated.pgy is not None
    assert store.load().pgy is not None


def test_clear_main_deletes_file_when_empty(tmp_path):
    store = SessionStore(tmp_path / "session.json")
    store.save(make_session())
    assert store.clear_main() is None
    assert not store.path.exists()


def test_clear_platform_only_removes_named_credential(tmp_path):
    store = SessionStore(tmp_path / "session.json")
    pgy = PlatformCredential(cookies="pgy=1", saved_at="x")
    qf = PlatformCredential(cookies="qf=1", saved_at="y")
    store.save(make_session(pgy=pgy, qianfan=qf))
    updated = store.clear_platform("pgy")
    assert updated.pgy is None and updated.qianfan is not None
    assert store.load().cookies == "a1=x; web_session=y"


def test_default_path_env_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("XHS_SESSION_FILE", str(tmp_path / "a.json"))
    assert default_session_path() == tmp_path / "a.json"
    monkeypatch.delenv("XHS_SESSION_FILE")
    monkeypatch.setenv("XHS_CONFIG_DIR", str(tmp_path / "cfg"))
    assert default_session_path() == tmp_path / "cfg" / "session.json"
