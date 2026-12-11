import sys
import types

import pytest

from xhs_cli.browser_cookies import read_browser_cookie
from xhs_cli.errors import UsageError


def test_read_browser_cookie_from_fake_browser(monkeypatch):
    cookies = [
        types.SimpleNamespace(name="a1", value="x"),
        types.SimpleNamespace(name="web_session", value="y"),
    ]
    fake = types.SimpleNamespace(chrome=lambda domain_name=None: cookies)
    monkeypatch.setitem(sys.modules, "browser_cookie3", fake)
    assert read_browser_cookie("chrome") == "a1=x; web_session=y"


def test_read_browser_cookie_missing(monkeypatch):
    fake = types.SimpleNamespace(chrome=lambda domain_name=None: [])
    monkeypatch.setitem(sys.modules, "browser_cookie3", fake)
    with pytest.raises(UsageError):
        read_browser_cookie("chrome")
