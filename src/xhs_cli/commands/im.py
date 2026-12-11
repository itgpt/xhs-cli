from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from ..args import add_common_options
from ..client import CliContext
from ..output import render_table
from ..stream import format_frame, format_im_entry


def cmd_im_send(args: Any, ctx: CliContext) -> int:
    async def run() -> dict:
        websocket = await ctx.client.live.connect_push_from_storage()
        try:
            result = await websocket.send_private_message(
                args.user_id,
                args.message,
            )
        finally:
            try:
                await websocket.close()
            except Exception:  # noqa: BLE001
                pass
        return result or {}

    try:
        result = asyncio.run(run())
    except KeyboardInterrupt:
        return 130

    payload = {"mid": result.get("mid")}
    ctx.printer.output(
        payload,
        lambda data: ctx.printer.info(f"私信已发送 | mid={data['mid']}"),
    )
    return 0


def _im_entries(event: Any) -> list[Any]:
    decoded = event.get("decoded") if isinstance(event, dict) else None
    decoded = decoded or {}
    im = decoded.get("im")
    if isinstance(im, list):
        return im
    if isinstance(im, dict):
        return [im]
    return []


def cmd_im_listen(args: Any, ctx: CliContext) -> int:
    async def run() -> int:
        websocket = await ctx.client.live.connect_push_from_storage()
        try:
            async for event in websocket.events():
                entries = _im_entries(event)
                if ctx.printer.mode == "human":
                    for line in format_frame(event):
                        ctx.printer.info(line)
                elif entries:
                    for entry in entries:
                        ctx.printer.stream(entry)
                else:
                    ctx.printer.stream(event)
            return 0
        finally:
            try:
                await websocket.close()
            except Exception:  # noqa: BLE001
                pass

    try:
        return asyncio.run(run())
    except KeyboardInterrupt:
        return 130


def _items(response: Any, *keys: str) -> list[dict]:
    if not isinstance(response, dict):
        return []
    data = response.get("data")
    for container in (data, response):
        if not isinstance(container, dict):
            continue
        for key in keys:
            value = container.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def _format_ts(value: Any) -> str:
    try:
        number = int(value)
        if number > 10**12:
            number = number // 1000
        return datetime.fromtimestamp(number).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OSError):
        return str(value or "")


def _chat_rows(items: list[dict]) -> list[list[str]]:
    rows = []
    for item in items:
        user = item.get("info") or item.get("user") or item.get("user_info") or {}
        rows.append(
            [
                _format_ts(item.get("last_msg_time") or item.get("update_time")),
                str(
                    user.get("nickname")
                    or user.get("user_name")
                    or item.get("nickname")
                    or ""
                ),
                str(item.get("unread") or item.get("unread_count") or ""),
                str(
                    item.get("last_msg_content")
                    or item.get("last_message")
                    or item.get("last_msg")
                    or item.get("content")
                    or ""
                )[:80],
                str(
                    item.get("chat_user_id")
                    or item.get("chat_id")
                    or item.get("user_id")
                    or item.get("id")
                    or ""
                ),
            ]
        )
    return rows


def _run_chats(args: Any, ctx: CliContext, method_name: str) -> int:
    method = getattr(ctx.client.live, method_name)
    data = ctx.client.call(method, limit=args.limit, page=args.page)
    items = _items(data, "chats", "items", "list")
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(
            render_table(
                ["时间", "昵称", "未读", "最后消息", "会话ID"],
                _chat_rows(items),
            )
        ),
    )
    return 0


def cmd_im_chats(args: Any, ctx: CliContext) -> int:
    return _run_chats(args, ctx, "get_chats")


def cmd_im_groups(args: Any, ctx: CliContext) -> int:
    return _run_chats(args, ctx, "get_group_chats")


def cmd_im_history(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(
        ctx.client.live.get_message_history,
        args.chat_user_id,
        last_id=args.last_id,
        start_id=args.start_id,
        limit=args.limit,
    )
    items = _items(data, "messages", "items", "list")

    def render(_: Any) -> None:
        rows = []
        for item in items:
            sender = item.get("sender") or item.get("user") or {}
            if isinstance(sender, dict):
                sender = sender.get("nickname") or sender.get("user_id") or ""
            rows.append(
                [
                    str(item.get("time") or item.get("ts") or ""),
                    str(sender),
                    str(item.get("content") or item.get("text") or "")[:80],
                ]
            )
        ctx.printer.info(render_table(["时间", "发送者", "内容"], rows))

    ctx.printer.output(data, render)
    return 0


def cmd_im_following(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(
        ctx.client.live.get_following,
        page=args.page,
        size=args.size,
    )
    items = _items(data, "users", "items", "list")

    def render(_: Any) -> None:
        rows = [
            [
                str(item.get("user_id") or item.get("id") or ""),
                str(item.get("nickname") or item.get("name") or ""),
            ]
            for item in items
        ]
        ctx.printer.info(render_table(["用户ID", "昵称"], rows))

    ctx.printer.output(data, render)
    return 0


def register(subparsers) -> None:
    im = subparsers.add_parser("im", help="私信")
    add_common_options(im)
    im_sub = im.add_subparsers(dest="im_command", required=True)

    send = im_sub.add_parser("send", help="发送私信")
    add_common_options(send)
    send.add_argument("user_id")
    send.add_argument("message")
    send.set_defaults(handler=cmd_im_send)

    listen = im_sub.add_parser("listen", help="监听私信")
    add_common_options(listen)
    listen.set_defaults(handler=cmd_im_listen)

    for name, handler in (("chats", cmd_im_chats), ("groups", cmd_im_groups)):
        parser = im_sub.add_parser(name, help=f"{name} 列表")
        add_common_options(parser)
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--page", type=int, default=0)
        parser.set_defaults(handler=handler)

    history = im_sub.add_parser("history", help="历史消息")
    add_common_options(history)
    history.add_argument("chat_user_id")
    history.add_argument("--limit", type=int, default=30)
    history.add_argument("--last-id", type=int, default=0)
    history.add_argument("--start-id", type=int, default=0)
    history.set_defaults(handler=cmd_im_history)

    following = im_sub.add_parser("following", help="关注列表")
    add_common_options(following)
    following.add_argument("--page", type=int, default=1)
    following.add_argument("--size", type=int, default=200)
    following.set_defaults(handler=cmd_im_following)
