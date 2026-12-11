from types import SimpleNamespace

import pytest

from xhs_cli.client import XHSClient
from xhs_cli.commands import qianfan as qf_cmd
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


def test_missing_cookie():
    with pytest.raises(AuthError):
        qf_cmd._api(SimpleNamespace(qianfan_cookies=lambda: ""))


def test_users_num_and_page_conflict():
    args = SimpleNamespace(choice="-1", num=5, page=1)
    with pytest.raises(UsageError):
        qf_cmd.cmd_qianfan_users(
            args,
            SimpleNamespace(
                printer=P(),
                client=SimpleNamespace(qianfan_cookies=lambda: "x"),
            ),
        )


def test_categories_tree_output(monkeypatch):
    tree = [{"first_category": "a", "second_category": ["b"]}]

    class Api:
        def get_all_categories(self, cookies):
            return tree

    monkeypatch.setattr(qf_cmd, "QianFanAPI", lambda: Api())
    p = P()
    qf_cmd.cmd_qianfan_categories(
        SimpleNamespace(),
        SimpleNamespace(
            printer=p,
            client=SimpleNamespace(
                qianfan_cookies=lambda: "a1=x", call=passthrough
            ),
        ),
    )
    assert p.outputs[0] == tree


def test_api_parses_cookie_header():
    _, cookies = qf_cmd._api(
        SimpleNamespace(qianfan_cookies=lambda: "a1=x; web_session=y")
    )
    assert isinstance(cookies, dict) and cookies["a1"] == "x"


def test_qianfan_categories_raise_on_success_false(monkeypatch):
    class Api:
        def get_all_categories(self, cookies):
            return {"success": False, "msg": "no"}

    monkeypatch.setattr(qf_cmd, "QianFanAPI", lambda: Api())
    client = XHSClient(SessionStore())
    client.qianfan_cookies = lambda: "a1=x"
    with pytest.raises(ApiError):
        qf_cmd.cmd_qianfan_categories(
            SimpleNamespace(), SimpleNamespace(printer=P(), client=client)
        )


def test_qianfan_login_requires_cookie():
    with pytest.raises(UsageError):
        qf_cmd.cmd_qianfan_login(
            SimpleNamespace(cookie=None, cookie_file=None),
            SimpleNamespace(client=object()),
        )


def test_qianfan_login_recovers_from_corrupt_session(tmp_path):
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
    assert qf_cmd.cmd_qianfan_login(args, ctx) == 0
    assert store.saved.qianfan.cookies == "a1=x"
