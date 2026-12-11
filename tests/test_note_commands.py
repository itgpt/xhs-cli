from types import SimpleNamespace

import pytest

from xhs_cli.commands import note as note_cmd
from xhs_cli.errors import ApiError
from xhs_cli.output import Printer


class FakePrinter(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def ctx_with(client, printer=None):
    return SimpleNamespace(printer=printer or FakePrinter(), client=client)


def test_note_get_returns_list_of_raw_results():
    class Client:
        pc = SimpleNamespace(get_note_info=lambda *a, **kw: None)

        def normalize_note_url(self, v):
            return f"https://x/explore/{v}"

        def call(self, fn, *a, **kw):
            return {
                "data": {
                    "items": [{"note_card": {"title": "t", "type": "normal"}}]
                }
            }

    args = SimpleNamespace(note=["1", "2"], download=False, output=None, media="all")
    printer = FakePrinter()
    assert note_cmd.cmd_note_get(args, ctx_with(Client(), printer)) == 0
    assert len(printer.outputs[0]) == 2


def test_note_get_missing_items_raises():
    class Client:
        pc = SimpleNamespace(get_note_info=lambda *a, **kw: None)

        def normalize_note_url(self, v):
            return v

        def call(self, fn, *a, **kw):
            return {"data": {}}

    args = SimpleNamespace(note=["1"], download=False, output=None, media="all")
    with pytest.raises(ApiError):
        note_cmd.cmd_note_get(args, ctx_with(Client()))


def test_note_get_download_failure_raises(tmp_path):
    from xhs_cli.client import DownloadResult

    class Client:
        pc = SimpleNamespace(get_note_info=lambda *a, **kw: None)

        def normalize_note_url(self, v):
            return v

        def call(self, fn, *a, **kw):
            return {"data": {"items": [{"note_card": {}}]}}

        def download_notes(self, urls, dest, choice):
            return [DownloadResult(url="u", error="boom")]

    args = SimpleNamespace(
        note=["u"], download=True, output=str(tmp_path), media="all"
    )
    with pytest.raises(ApiError):
        note_cmd.cmd_note_get(args, ctx_with(Client()))


def test_note_get_download_invokes_client(tmp_path):
    calls = []

    class Client:
        pc = SimpleNamespace(get_note_info=lambda *a, **kw: None)

        def normalize_note_url(self, v):
            return v

        def call(self, fn, *a, **kw):
            return {"data": {"items": [{"note_card": {}}]}}

        def download_notes(self, urls, dest, choice):
            calls.append((urls, dest, choice))
            return []

    args = SimpleNamespace(
        note=["u"], download=True, output=str(tmp_path), media="video"
    )
    assert note_cmd.cmd_note_get(args, ctx_with(Client())) == 0
    assert calls == [(["u"], tmp_path, "video")]


def test_like_and_favorite_choose_methods():
    called = []

    class Pc:
        def like_note(self, note_id):
            called.append(("like", note_id))
            return {}

        def unlike_note(self, note_id):
            called.append(("unlike", note_id))
            return {}

        def favorite_note(self, note_id):
            called.append(("favorite", note_id))
            return {}

        def unfavorite_note(self, note_id):
            called.append(("unfavorite", note_id))
            return {}

    class Client:
        pc = Pc()

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

    ctx = ctx_with(Client())
    note_cmd.cmd_note_like(SimpleNamespace(note="n1", undo=False), ctx)
    note_cmd.cmd_note_like(SimpleNamespace(note="n1", undo=True), ctx)
    note_cmd.cmd_note_favorite(SimpleNamespace(note="n1", undo=False), ctx)
    note_cmd.cmd_note_favorite(SimpleNamespace(note="n1", undo=True), ctx)
    assert called == [
        ("like", "n1"),
        ("unlike", "n1"),
        ("favorite", "n1"),
        ("unfavorite", "n1"),
    ]


def test_comment_reply_and_delete_comment():
    called = []

    class Pc:
        def post_comment(self, note_id, content):
            called.append(("comment", note_id, content))
            return {}

        def reply_comment(self, note_id, comment_id, content):
            called.append(("reply", note_id, comment_id, content))
            return {}

        def delete_comment(self, note_id, comment_id):
            called.append(("delete", note_id, comment_id))
            return {}

    class Client:
        pc = Pc()

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

    ctx = ctx_with(Client())
    note_cmd.cmd_note_comment(
        SimpleNamespace(note="n1", content="hi"), ctx
    )
    note_cmd.cmd_note_reply(
        SimpleNamespace(note="n1", comment_id="c1", content="hi"), ctx
    )
    note_cmd.cmd_note_delete_comment(
        SimpleNamespace(note_id="n1", comment_id="c1", yes=True, dry_run=False),
        ctx,
    )
    assert called == [
        ("comment", "n1", "hi"),
        ("reply", "n1", "c1", "hi"),
        ("delete", "n1", "c1"),
    ]


def test_delete_comment_dry_run_does_not_call():
    class Client:
        pc = SimpleNamespace(delete_comment=lambda *a: None)

        def call(self, fn, *a, **kw):
            raise AssertionError("must not call")

    p = FakePrinter()
    note_cmd.cmd_note_delete_comment(
        SimpleNamespace(note_id="n1", comment_id="c1", yes=False, dry_run=True),
        ctx_with(Client(), p),
    )
    assert p.outputs[0]["dry_run"] is True


def test_replies_paginates_and_renders():
    class Pc:
        def get_note_inner_comment(self, comment, cursor, token):
            return {
                "comments": [{"content": "r1", "user_info": {"nickname": "n"}}],
                "has_more": False,
            }

    class Client:
        pc = Pc()

        def normalize_note_url(self, value):
            return value

        def parse_note_url(self, url):
            return ("n1", "tok")

        def call(self, fn, *a, **kw):
            return fn(*a, **kw)

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

    p = FakePrinter()
    note_cmd.cmd_note_replies(
        SimpleNamespace(note="n1", comment_id="c1", limit=10),
        ctx_with(Client(), p),
    )
    assert p.outputs[0][0]["content"] == "r1"


def test_comments_all_skips_reply_refetch():
    calls = []

    class Pc:
        def get_note_all_comment(self, *a, **kw):
            pass

        def get_note_all_inner_comment(self, *a, **kw):
            pass

    class Client:
        pc = Pc()

        def normalize_note_url(self, value):
            return value

        def parse_note_url(self, url):
            return ("n1", "tok")

        def call(self, fn, *a, **kw):
            calls.append(fn.__name__)
            return [{"content": "c1", "sub_comment_has_more": True}]

    args = SimpleNamespace(url="u", limit=20, all=True, replies=True)
    note_cmd.cmd_note_comments(args, ctx_with(Client()))
    assert calls == ["get_note_all_comment"]


def test_comments_all_no_replies_strips_subcomments():
    class Client:
        pc = SimpleNamespace(get_note_all_comment=lambda *a, **kw: None)

        def normalize_note_url(self, value):
            return value

        def parse_note_url(self, url):
            return ("n1", "tok")

        def call(self, fn, *a, **kw):
            return [
                {
                    "content": "c1",
                    "sub_comments": [{"content": "r1"}],
                }
            ]

    args = SimpleNamespace(url="u", limit=20, all=True, replies=False)
    p = FakePrinter()
    note_cmd.cmd_note_comments(args, ctx_with(Client(), p))
    assert p.outputs[0][0]["sub_comments"] == []


def test_comments_limit_and_replies():
    calls = []

    class Client:
        pc = SimpleNamespace(get_note_out_comment=lambda *a, **kw: None)

        def normalize_note_url(self, value):
            return value

        def parse_note_url(self, url):
            return ("n1", "tok")

        def call(self, fn, *a, **kw):
            calls.append(a)
            return {
                "comments": [{"content": "c1", "sub_comments": []}],
                "has_more": False,
            }

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

    args = SimpleNamespace(url="u", limit=20, all=False, replies=True)
    note_cmd.cmd_note_comments(args, ctx_with(Client()))
    assert calls[0][:3] == ("n1", "", "tok")
