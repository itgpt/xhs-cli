from __future__ import annotations

import asyncio
from typing import Any

from ..args import add_common_options
from ..client import CliContext
from ..errors import UsageError
from ..output import render_table
from ..stream import format_frame


def cmd_live_listen(args: Any, ctx: CliContext) -> int:
    async def run() -> int:
        websocket = None
        try:
            websocket = await ctx.client.live.connect_push_from_storage(
                room_id=args.room_id
            )
            async for event in websocket.events():
                if ctx.printer.mode == "human":
                    for line in format_frame(event):
                        ctx.printer.info(line)
                else:
                    ctx.printer.stream(event)
            return 0
        finally:
            if websocket is not None:
                try:
                    await websocket.close()
                except Exception:  # noqa: BLE001
                    pass

    try:
        return asyncio.run(run())
    except KeyboardInterrupt:
        return 130


def _payload_items(response: Any, *keys: str) -> list[dict]:
    if not isinstance(response, dict):
        return []
    data = response.get("data")
    containers = [data, response]
    for container in containers:
        if not isinstance(container, dict):
            continue
        for key in keys:
            value = container.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def cmd_live_info(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.live.current_room_info, args.room_id)

    def render(payload: Any) -> None:
        body = payload.get("data") if isinstance(payload, dict) else {}
        body = body if isinstance(body, dict) else {}
        host = body.get("host_info") or body.get("hostInfo") or {}
        ctx.printer.info(f"房间: {body.get('title') or body.get('room_name') or ''}")
        ctx.printer.info(f"主播: {host.get('nickname') or host.get('user_id') or ''}")
        ctx.printer.info(
            f"在线: {body.get('audience_num') or body.get('online_count') or ''}"
        )

    ctx.printer.output(data, render)
    return 0


def cmd_live_categories(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.live.list_categories)
    categories = _payload_items(data, "category_list", "categories", "items")

    def render(items: list[dict]) -> None:
        rows = [
            [
                str(item.get("id") or item.get("category") or ""),
                str(item.get("name") or item.get("title") or ""),
            ]
            for item in items
        ]
        ctx.printer.info(render_table(["ID", "名称"], rows))

    ctx.printer.output(categories, render)
    return 0


def cmd_live_square(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(
        ctx.client.live.square_feed,
        category=args.category or "",
        size=args.limit,
    )
    rooms = _payload_items(data, "items", "rooms", "room_list", "list")

    def render(items: list[dict]) -> None:
        rows = [
            [
                str(item.get("title") or item.get("room_name") or ""),
                str(
                    (item.get("host_info") or item.get("host") or {}).get("nickname")
                    if isinstance(
                        item.get("host_info") or item.get("host") or {}, dict
                    )
                    else ""
                ),
                str(item.get("room_id") or item.get("id") or ""),
            ]
            for item in items
        ]
        ctx.printer.info(render_table(["标题", "主播", "房间ID"], rows))

    ctx.printer.output(rooms, render)
    return 0


def _extract_host_id(room_info: Any) -> str:
    if not isinstance(room_info, dict):
        return ""
    payload = room_info.get("data") if isinstance(room_info.get("data"), dict) else None
    for node in (payload, room_info):
        if not isinstance(node, dict):
            continue
        value = node.get("host_id") or node.get("hostId")
        if value:
            return str(value)
        host = node.get("host_info") or node.get("hostInfo")
        if isinstance(host, dict):
            value = host.get("user_id") or host.get("userId") or host.get("id")
            if value:
                return str(value)
    return ""


def cmd_live_comment(args: Any, ctx: CliContext) -> int:
    host_id = args.host_id
    if not host_id:
        room_info = ctx.client.call(
            ctx.client.live.current_room_info,
            args.room_id,
        )
        host_id = _extract_host_id(room_info)
        if not host_id:
            raise UsageError("无法从房间信息解析 host_id，请传 --host-id")

    data = ctx.client.call(
        ctx.client.live.send_comment,
        args.room_id,
        args.text,
        host_id=host_id,
    )
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(f"评论已发送: {args.text}"),
    )
    return 0


def register(subparsers) -> None:
    live = subparsers.add_parser("live", help="直播")
    add_common_options(live)
    live_sub = live.add_subparsers(dest="live_command", required=True)

    listen = live_sub.add_parser("listen", help="监听直播间事件")
    add_common_options(listen)
    listen.add_argument("room_id")
    listen.set_defaults(handler=cmd_live_listen)

    info = live_sub.add_parser("info", help="房间信息")
    add_common_options(info)
    info.add_argument("room_id")
    info.set_defaults(handler=cmd_live_info)

    categories = live_sub.add_parser("categories", help="直播分类")
    add_common_options(categories)
    categories.set_defaults(handler=cmd_live_categories)

    square = live_sub.add_parser("square", help="直播广场")
    add_common_options(square)
    square.add_argument("--category", default="")
    square.add_argument("--limit", type=int, default=27)
    square.set_defaults(handler=cmd_live_square)

    comment = live_sub.add_parser("comment", help="发送直播评论")
    add_common_options(comment)
    comment.add_argument("room_id")
    comment.add_argument("text")
    comment.add_argument("--host-id", default=None)
    comment.set_defaults(handler=cmd_live_comment)
