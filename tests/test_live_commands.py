from types import SimpleNamespace

import pytest

from xhs_cli.client import XHSClient
from xhs_cli.commands import live as live_cmd
from xhs_cli.errors import ApiError
from xhs_cli.output import Printer
from xhs_cli.session import SessionStore
from xhs_cli.stream import format_im_entry, format_room_event


class P(Printer):
    def __init__(self):
        super().__init__(mode="json")
        self.lines = []

    def stream(self, record):
        self.lines.append(record)


def test_room_text_event():
    line = format_room_event(
        {
            "event_type": "text",
            "payload": {
                "ts": 1700000000000,
                "customData": {"desc": "hi", "profile": {"nickname": "n"}},
            },
        }
    )
    assert "弹幕" in line and "hi" in line and "n" in line


def test_im_entry():
    lines = format_im_entry(
        {
            "chatMessage": {
                "ts": 1700000000000,
                "payload_json": {"content": "hello"},
            }
        }
    )
    assert any("私信" in line and "hello" in line for line in lines)


def test_live_info_raises_on_success_false():
    client = XHSClient(SessionStore())
    client._live = SimpleNamespace(
        current_room_info=lambda room_id: {"success": False, "msg": "no"}
    )
    args = SimpleNamespace(room_id="1")
    with pytest.raises(ApiError):
        live_cmd.cmd_live_info(
            args, SimpleNamespace(printer=P(), client=client)
        )


def test_listen_streams_events(monkeypatch):
    class Ws:
        async def events(self):
            yield {"event_type": "text", "payload": {"customData": {"desc": "x"}}}

        async def close(self):
            pass

    class Live:
        async def connect_push_from_storage(self, room_id=None):
            return Ws()

    args = SimpleNamespace(room_id="1")
    p = P()
    assert (
        live_cmd.cmd_live_listen(
            args, SimpleNamespace(printer=p, client=SimpleNamespace(live=Live()))
        )
        == 0
    )
    assert len(p.lines) == 1
