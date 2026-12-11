from types import SimpleNamespace

from xhs_cli.commands import feed as feed_cmd
from xhs_cli.commands import messages as msg_cmd
from xhs_cli.output import Printer


class P(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_feed_recommend_calls_by_num():
    seen = {}

    class Client:
        pc = SimpleNamespace(get_homefeed_recommend_by_num=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            seen["args"] = a
            return []

    feed_cmd.cmd_feed_recommend(
        SimpleNamespace(category="c", limit=7, download=False, output=None),
        SimpleNamespace(printer=P(), client=Client()),
    )
    assert seen["args"] == ("c", 7)


def test_feed_hot_maps_category():
    seen = {}

    class Client:
        pc = SimpleNamespace(get_homefeed_recommend_by_num=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            seen["args"] = a
            return []

    feed_cmd.cmd_feed_hot(
        SimpleNamespace(category="food", limit=5),
        SimpleNamespace(printer=P(), client=Client()),
    )
    assert seen["args"] == ("homefeed.food_v3", 5)


def test_messages_limit_pagination():
    seen = {}

    class Client:
        pc = SimpleNamespace(get_metions=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {
                "message_list": [{"id": 1}],
                "cursor": "c2",
                "has_more": True,
            }

        def paginate(self, fetch, limit):
            seen["limit"] = limit
            page, _ = fetch("")
            return page

    args = SimpleNamespace(limit=1, all=False)
    msg_cmd.cmd_messages_mentions(
        args, SimpleNamespace(printer=P(), client=Client())
    )
    assert seen["limit"] == 1


class HumanPrinter(Printer):
    def __init__(self):
        super().__init__(mode="human")
        self.lines = []

    def info(self, text):
        self.lines.append(text)


def test_messages_unwraps_data_envelope():
    class Client:
        pc = SimpleNamespace(get_metions=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {
                "success": True,
                "data": {
                    "message_list": [{"id": 1}],
                    "cursor": "",
                    "has_more": False,
                },
            }

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

    p = P()
    msg_cmd.cmd_messages_mentions(
        SimpleNamespace(limit=1, all=False),
        SimpleNamespace(printer=p, client=Client()),
    )
    assert p.outputs[0][0]["id"] == 1


def test_unread_human_unwraps_data():
    class Client:
        pc = SimpleNamespace(get_unread_message=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"success": True, "data": {"message": 1}}

    p = HumanPrinter()
    msg_cmd.cmd_messages_unread(
        SimpleNamespace(), SimpleNamespace(printer=p, client=Client())
    )
    assert "message: 1" in p.lines


def test_message_rows_use_real_fields():
    rows = msg_cmd._message_rows(
        [
            {
                "time": 1795878398,
                "title": "回复了你的评论",
                "user_info": {"nickname": "🌙🌾"},
                "comment_info": {"content": "带回来了"},
            }
        ]
    )
    assert rows[0][1] == "🌙🌾"
    assert "带回来了" in rows[0][2]
    assert rows[0][0].startswith("20")


def test_notifications_dispatch():
    seen = {}

    class Pc:
        def get_likesAndcollects(self, *a, **kw):
            pass

    class Client:
        pc = Pc()

        def call(self, fn, *a, **kw):
            seen["fn"] = fn.__name__
            return {"message_list": [], "has_more": False}

        def paginate(self, fetch, limit):
            page, _ = fetch("")
            return page

    msg_cmd.cmd_messages_notifications(
        SimpleNamespace(type="likes", limit=1, all=False),
        SimpleNamespace(printer=P(), client=Client()),
    )
    assert seen["fn"] == "get_likesAndcollects"


def test_unread_outputs_raw():
    class Client:
        pc = SimpleNamespace(get_unread_message=lambda *a, **kw: None)

        def call(self, fn, *a, **kw):
            return {"message": 1}

    p = P()
    msg_cmd.cmd_messages_unread(
        SimpleNamespace(), SimpleNamespace(printer=p, client=Client())
    )
    assert p.outputs[0] == {"message": 1}
