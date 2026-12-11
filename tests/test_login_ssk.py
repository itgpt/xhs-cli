import base64

import pytest

import apis.xhs_pc_login_apis as login_api


def test_ssk_falls_back_to_node_when_strict_decrypt_fails(monkeypatch):
    monkeypatch.setattr(
        login_api,
        "decrypt_ssk_base64",
        lambda *a, **kw: (_ for _ in ()).throw(ValueError("strict")),
    )
    seen = {}

    def fake_accept(private_key_base64, encrypted_ssk):
        seen["private_key_base64"] = private_key_base64
        seen["encrypted_ssk"] = encrypted_ssk
        return "ssk"

    monkeypatch.setattr(login_api, "accept_web_ssk", fake_accept)
    private_key = b"\x01" * 32
    assert login_api._decrypt_login_ssk(private_key, "enc") == "ssk"
    assert seen["private_key_base64"] == base64.b64encode(private_key).decode()
    assert seen["encrypted_ssk"] == "enc"


def test_ssk_reports_both_failures(monkeypatch):
    monkeypatch.setattr(
        login_api,
        "decrypt_ssk_base64",
        lambda *a, **kw: (_ for _ in ()).throw(ValueError("strict")),
    )
    monkeypatch.setattr(
        login_api,
        "accept_web_ssk",
        lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("node")),
    )
    with pytest.raises(ValueError, match="node fallback"):
        login_api._decrypt_login_ssk(b"\x01" * 32, "enc")
