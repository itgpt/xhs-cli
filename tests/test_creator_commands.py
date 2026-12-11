from types import SimpleNamespace

import pytest

from xhs_cli.commands import creator as creator_cmd
from xhs_cli.errors import UsageError
from xhs_cli.output import Printer


class P(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_publish_builds_note_info_and_parses_topics(tmp_path, monkeypatch):
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    seen = {}

    class Api:
        def post_note(self, info, proxies=None):
            seen["info"] = info
            return True, "ok", {"success": True}

    class Client:
        creator = Api()

    args = SimpleNamespace(
        title="t",
        desc="d",
        images=[str(img)],
        video=None,
        topics="美食,旅行",
        location=None,
        schedule=None,
        private=False,
        type=None,
    )
    assert (
        creator_cmd.cmd_creator_publish(
            args, SimpleNamespace(printer=P(), client=Client())
        )
        == 0
    )
    assert seen["info"]["topics"] == ["美食", "旅行"]
    assert seen["info"]["media_type"] == "image"


def test_publish_requires_one_media(tmp_path):
    args = SimpleNamespace(
        title="t",
        desc="d",
        images=None,
        video=None,
        topics=None,
        location=None,
        schedule=None,
        private=False,
        type=None,
    )
    with pytest.raises(UsageError):
        creator_cmd.cmd_creator_publish(
            args, SimpleNamespace(printer=P(), client=object())
        )


def test_publish_rejects_past_schedule(tmp_path):
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    args = SimpleNamespace(
        title="t",
        desc="d",
        images=[str(img)],
        video=None,
        topics=None,
        location=None,
        schedule="2000-01-01 00:00",
        private=False,
        type=None,
    )
    with pytest.raises(UsageError):
        creator_cmd.cmd_creator_publish(
            args, SimpleNamespace(printer=P(), client=object())
        )


def test_posts_retries_empty_first_page():
    calls = []

    class Creator:
        def get_posted_notes_page(self, page, tab):
            calls.append(page)
            if len(calls) == 1:
                return True, "ok", {"data": {"notes": [], "page": -1}}
            return True, "ok", {"data": {"notes": [{"id": "n1", "title": "t"}]}}

    def fake_call(fn, *a, **kw):
        result = fn(*a, **kw)
        if isinstance(result, tuple) and len(result) == 3 and isinstance(result[0], bool):
            return result[2]
        return result

    args = SimpleNamespace(page=0, all=False, tab=0)
    p = P()
    creator_cmd.cmd_creator_posts(
        args,
        SimpleNamespace(
            printer=p,
            client=SimpleNamespace(creator=Creator(), call=fake_call),
        ),
    )
    assert calls == [0, 0]
    assert p.outputs[0][0]["id"] == "n1"


def test_delete_note_dry_run_does_not_call():
    class Creator:
        def delete_note(self, note_id):
            raise AssertionError("must not call")

    p = P()
    creator_cmd.cmd_creator_delete(
        SimpleNamespace(note_id="n1", yes=False, dry_run=True),
        SimpleNamespace(printer=p, client=SimpleNamespace(creator=Creator())),
    )
    assert p.outputs[0] == {"dry_run": True, "note_id": "n1"}


def test_delete_note_calls_creator():
    seen = {}

    class Creator:
        def delete_note(self, note_id):
            seen["note_id"] = note_id
            return True, "ok", {"success": True}

    p = P()
    creator_cmd.cmd_creator_delete(
        SimpleNamespace(note_id="n1", yes=True, dry_run=False),
        SimpleNamespace(printer=p, client=SimpleNamespace(creator=Creator())),
    )
    assert seen["note_id"] == "n1"
    assert p.outputs[0] == {"success": True}


def test_private_maps_type_zero(tmp_path):
    img = tmp_path / "a.jpg"
    img.write_bytes(b"x")
    seen = {}

    class Api:
        def post_note(self, info, proxies=None):
            seen.update(info)
            return True, "", {}

    args = SimpleNamespace(
        title="",
        desc="",
        images=[str(img)],
        video=None,
        topics=None,
        location=None,
        schedule=None,
        private=True,
        type=None,
    )
    creator_cmd.cmd_creator_publish(
        args,
        SimpleNamespace(printer=P(), client=SimpleNamespace(creator=Api())),
    )
    assert seen["type"] == 0
