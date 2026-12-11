from types import SimpleNamespace

from xhs_cli.commands import user as user_cmd
from xhs_cli.output import Printer


class FakePrinter(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_info_calls_get_user_info():
    class Client:
        pc = SimpleNamespace(get_user_info=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"basic_info": {"nickname": "n"}}

    args = SimpleNamespace(user="u1")
    p = FakePrinter()
    assert (
        user_cmd.cmd_user_info(args, SimpleNamespace(printer=p, client=Client()))
        == 0
    )
    assert p.outputs[0]["basic_info"]["nickname"] == "n"


def test_notes_paginates_with_url_parts():
    seen = {}

    class Client:
        pc = SimpleNamespace(get_user_note_info=lambda *a, **kw: None)

        def parse_user_url(self, url):
            return ("u1", "tok", "pc_search")

        def paginate(self, fetch, limit):
            seen["limit"] = limit
            page, _ = fetch("")
            return page

        def call(self, fn, *a, **kw):
            seen["args"] = a
            return {"notes": [{"note_id": "n1"}], "cursor": "c", "has_more": True}

    args = SimpleNamespace(
        user="url", limit=5, all=False, download=False, output=None
    )
    user_cmd.cmd_user_notes(
        args, SimpleNamespace(printer=FakePrinter(), client=Client())
    )
    assert seen["limit"] == 5 and seen["args"][:2] == ("u1", "")


class HumanPrinter(Printer):
    def __init__(self):
        super().__init__(mode="human")
        self.lines = []

    def info(self, text):
        self.lines.append(text)


def test_notes_unwraps_data_envelope():
    class Client:
        pc = SimpleNamespace(get_user_note_info=lambda *a, **kw: None)

        def parse_user_url(self, url):
            return ("u1", "tok", "pc_search")

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

        def call(self, fn, *a, **kw):
            return {
                "success": True,
                "data": {
                    "notes": [{"note_id": "n1", "note_card": {"display_title": "t"}}],
                    "cursor": "",
                    "has_more": False,
                },
            }

    args = SimpleNamespace(
        user="url", limit=5, all=False, download=False, output=None
    )
    p = FakePrinter()
    user_cmd.cmd_user_notes(args, SimpleNamespace(printer=p, client=Client()))
    assert p.outputs[0][0]["note_id"] == "n1"


def test_note_rows_support_flat_like_items():
    rows = user_cmd._render_note_rows(
        [
            {
                "note_id": "n1",
                "display_title": "t",
                "type": "video",
                "interact_info": {"liked_count": "7"},
            }
        ]
    )
    assert rows[0][1] == "t"
    assert rows[0][2] == "视频"
    assert rows[0][3] == "7"


def test_cursor_mode_fetches_single_page():
    seen = {}

    class Pc:
        def get_user_note_info(self, user_id, cursor, token, source):
            seen["args"] = (user_id, cursor, token, source)
            return {"data": {"notes": [{"note_id": "n1"}], "has_more": False}}

    class Client:
        pc = Pc()

        def parse_user_url(self, url):
            return ("u1", "tok", "pc_user")

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

    args = SimpleNamespace(
        user="url", limit=5, all=False, cursor="c9",
        download=False, output=None,
    )
    p = FakePrinter()
    user_cmd.cmd_user_notes(
        args, SimpleNamespace(printer=p, client=Client())
    )
    assert seen["args"] == ("u1", "c9", "tok", "pc_user")
    assert p.outputs[0][0]["note_id"] == "n1"


def test_likes_default_to_current_user():
    seen = {}

    class Pc:
        auth = SimpleNamespace(user_id="me")

        def get_user_like_note_info(self, user_id, cursor, token, source):
            seen["args"] = (user_id, cursor, token, source)
            return {"notes": [], "cursor": "", "has_more": False}

    class Client:
        pc = Pc()

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

    args = SimpleNamespace(
        user=None, limit=5, all=False, download=False, output=None
    )
    user_cmd.cmd_user_likes(
        args, SimpleNamespace(printer=FakePrinter(), client=Client())
    )
    assert seen["args"] == ("me", "", "", "")


def test_follow_and_unfollow_choose_methods():
    called = []

    class Pc:
        def follow_user(self, user_id):
            called.append(("follow", user_id))
            return {}

        def unfollow_user(self, user_id):
            called.append(("unfollow", user_id))
            return {}

    class Client:
        pc = Pc()

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

    ctx = SimpleNamespace(printer=FakePrinter(), client=Client())
    user_cmd.cmd_user_follow(SimpleNamespace(user_id="u1"), ctx)
    user_cmd.cmd_user_unfollow(SimpleNamespace(user_id="u1"), ctx)
    assert called == [("follow", "u1"), ("unfollow", "u1")]


def test_user_info_unwraps_data_for_human():
    class Client:
        pc = SimpleNamespace(get_user_info=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"success": True, "data": {"basic_info": {"nickname": "n"}}}

    p = HumanPrinter()
    user_cmd.cmd_user_info(
        SimpleNamespace(user="u1"), SimpleNamespace(printer=p, client=Client())
    )
    assert any("昵称: n" in line for line in p.lines)


def test_likes_and_collects_use_distinct_methods(monkeypatch):
    called = []

    class Pc:
        def get_user_like_note_info(self, *a, **kw):
            pass

        def get_user_collect_note_info(self, *a, **kw):
            pass

    class Client:
        pc = Pc()

        def parse_user_url(self, url):
            return ("u1", "", "")

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

        def call(self, fn, *a, **kw):
            called.append(fn.__name__)
            return {"notes": []}

    user_cmd.cmd_user_likes(
        SimpleNamespace(user="u", limit=None, all=True, download=False, output=None),
        SimpleNamespace(printer=FakePrinter(), client=Client()),
    )
    assert called == ["get_user_like_note_info"]
