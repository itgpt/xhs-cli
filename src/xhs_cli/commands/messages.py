from __future__ import annotations

from datetime import datetime
from typing import Any

from ..args import add_common_options
from ..client import CliContext, unwrap_data
from ..output import render_table


def cmd_messages_unread(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.pc.get_unread_message)

    def render(payload: Any) -> None:
        payload = unwrap_data(payload)
        if isinstance(payload, dict):
            for key, value in payload.items():
                ctx.printer.info(f"{key}: {value}")

    ctx.printer.output(data, render)
    return 0


def _format_ts(value: Any) -> str:
    try:
        number = int(value)
        if number > 10**12:
            number = number // 1000
        return datetime.fromtimestamp(number).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OSError):
        return str(value or "")


def _message_rows(messages: list[dict]) -> list[list[str]]:
    rows = []
    for message in messages:
        user = message.get("user") or message.get("user_info") or {}
        nickname = (
            user.get("nickname")
            or user.get("user_name")
            or message.get("nickname")
            or ""
        )
        comment = (message.get("comment_info") or {}).get("content") or ""
        title = message.get("title") or ""
        content = (
            comment
            or message.get("content")
            or message.get("comment")
            or message.get("desc")
            or message.get("text")
            or ""
        )
        if title and comment:
            content = f"{title}: {comment}"
        when = (
            message.get("time")
            or message.get("create_time")
            or message.get("timestamp")
            or ""
        )
        rows.append([_format_ts(when), str(nickname), str(content)[:100]])
    return rows


def _run_messages(args: Any, ctx: CliContext, method_name: str) -> int:
    method = getattr(ctx.client.pc, method_name)

    def fetch(cursor: str):
        data = unwrap_data(ctx.client.call(method, cursor)) or {}
        messages = list(data.get("message_list") or [])
        next_cursor = str(data.get("cursor") or "")
        return messages, next_cursor if data.get("has_more") and next_cursor else None

    limit = None if args.all else args.limit
    messages = ctx.client.paginate(fetch, limit)

    def render(items: list[dict]) -> None:
        ctx.printer.info(
            render_table(["时间", "用户", "内容"], _message_rows(items))
        )

    ctx.printer.output(messages, render)
    return 0


def cmd_messages_mentions(args: Any, ctx: CliContext) -> int:
    return _run_messages(args, ctx, "get_metions")


def cmd_messages_likes(args: Any, ctx: CliContext) -> int:
    return _run_messages(args, ctx, "get_likesAndcollects")


def cmd_messages_follows(args: Any, ctx: CliContext) -> int:
    return _run_messages(args, ctx, "get_new_connections")


def cmd_messages_notifications(args: Any, ctx: CliContext) -> int:
    handlers = {
        "mentions": cmd_messages_mentions,
        "likes": cmd_messages_likes,
        "connections": cmd_messages_follows,
    }
    return handlers[args.type](args, ctx)


def register(subparsers) -> None:
    messages = subparsers.add_parser("messages", help="消息中心")
    add_common_options(messages)
    messages_sub = messages.add_subparsers(dest="messages_command", required=True)

    unread = messages_sub.add_parser("unread", help="未读消息")
    add_common_options(unread)
    unread.set_defaults(handler=cmd_messages_unread)

    for name, handler in (
        ("mentions", cmd_messages_mentions),
        ("likes", cmd_messages_likes),
        ("follows", cmd_messages_follows),
    ):
        parser = messages_sub.add_parser(name, help=f"{name} 消息")
        add_common_options(parser)
        limit_group = parser.add_mutually_exclusive_group()
        limit_group.add_argument("--limit", type=int, default=20)
        limit_group.add_argument("--all", action="store_true")
        parser.set_defaults(handler=handler)

    notifications = messages_sub.add_parser(
        "notifications",
        help="按类型查看通知",
    )
    add_common_options(notifications)
    notifications.add_argument(
        "--type",
        choices=["mentions", "likes", "connections"],
        default="mentions",
    )
    limit_group = notifications.add_mutually_exclusive_group()
    limit_group.add_argument("--limit", type=int, default=20)
    limit_group.add_argument("--all", action="store_true")
    notifications.set_defaults(handler=cmd_messages_notifications)
