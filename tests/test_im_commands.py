from types import SimpleNamespace

from xhs_cli.commands import im as im_cmd
from xhs_cli.output import Printer


class P(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.outputs = []

    def output(self, data, human):
        self.outputs.append(data)


def test_send_returns_mid():
    class Ws:
        async def send_private_message(self, uid, msg):
            return {"mid": "m1"}

        async def close(self):
            pass

    class Live:
        async def connect_push_from_storage(self):
            return Ws()

    p = P()
    args = SimpleNamespace(user_id="u1", message="hi")
    assert (
        im_cmd.cmd_im_send(
            args, SimpleNamespace(printer=p, client=SimpleNamespace(live=Live()))
        )
        == 0
    )
    assert p.outputs[0]["mid"] == "m1"


def test_chat_rows_use_real_fields():
    rows = im_cmd._chat_rows(
        [
            {
                "chat_user_id": "u1",
                "last_msg_time": 1790764959000,
                "last_msg_content": "可以拼车吗？",
                "info": {"nickname": "巧珍"},
            }
        ]
    )
    assert rows[0][1] == "巧珍"
    assert "可以拼车吗" in rows[0][3]
    assert "u1" in rows[0][-1]


def test_chats_calls_client_method():
    seen = {}

    class Live:
        def get_chats(self, limit=100, page=0):
            seen["args"] = (limit, page)
            return {"data": []}

    args = SimpleNamespace(limit=5, page=2)
    im_cmd.cmd_im_chats(
        args,
        SimpleNamespace(
            printer=P(),
            client=SimpleNamespace(
                live=Live(), call=lambda fn, *a, **kw: fn(*a, **kw)
            ),
        ),
    )
    assert seen["args"] == (5, 2)
