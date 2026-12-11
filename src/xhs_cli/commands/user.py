from __future__ import annotations

from pathlib import Path
from typing import Any

from ..args import add_common_options
from ..client import CliContext, raise_for_download_errors, unwrap_data
from ..output import render_table
from ..refs import save_index


def _user_id(ctx: CliContext, value: str) -> str:
    if value.startswith(("http://", "https://")):
        user_id, _, _ = ctx.client.parse_user_url(value)
        return user_id
    return value


def cmd_user_info(args: Any, ctx: CliContext) -> int:
    user_id = _user_id(ctx, args.user)
    data = ctx.client.call(ctx.client.pc.get_user_info, user_id)
    data = data or {}

    def render(profile: dict) -> None:
        profile = unwrap_data(profile) or {}
        basic = profile.get("basic_info") or {}
        interactions = profile.get("interactions") or []
        values = {
            str(item.get("type")): item.get("count")
            for item in interactions
            if isinstance(item, dict)
        }
        ctx.printer.info(f"昵称: {basic.get('nickname') or ''}")
        ctx.printer.info(f"小红书号: {basic.get('red_id') or ''}")
        gender = basic.get("gender")
        ctx.printer.info(f"性别: {'男' if gender == 0 else '女' if gender == 1 else '未知'}")
        ctx.printer.info(f"IP: {basic.get('ip_location') or ''}")
        ctx.printer.info(f"介绍: {basic.get('desc') or ''}")
        ctx.printer.info(
            "关注: {} / 粉丝: {} / 获赞与收藏: {}".format(
                values.get("follows", ""),
                values.get("fans", ""),
                values.get("interaction", ""),
            )
        )
        tags = [
            tag.get("name")
            for tag in profile.get("tags") or []
            if isinstance(tag, dict) and tag.get("name")
        ]
        if tags:
            ctx.printer.info(f"标签: {', '.join(tags)}")

    ctx.printer.output(data, render)
    return 0


def _fetch_notes(ctx: CliContext, method, user_id: str, token: str, source: str):
    def fetch(cursor: str):
        data = unwrap_data(
            ctx.client.call(method, user_id, cursor, token, source)
        ) or {}
        notes = list(data.get("notes") or [])
        next_cursor = str(data.get("cursor") or "")
        return notes, next_cursor if data.get("has_more") and next_cursor else None

    return fetch


def _note_url(note: dict) -> str:
    note_id = note.get("note_id") or note.get("id") or ""
    token = note.get("xsec_token") or ""
    return (
        f"https://www.xiaohongshu.com/explore/{note_id}"
        f"?xsec_token={token}"
    )


def _render_note_rows(notes: list[dict]) -> list[list[str]]:
    rows = []
    for note in notes:
        card = note.get("note_card") or note
        note_type = card.get("type")
        type_label = "视频" if note_type == "video" else "图集" if note_type == "normal" else ""
        rows.append(
            [
                str(note.get("note_id") or note.get("id") or ""),
                str(card.get("display_title") or card.get("title") or ""),
                type_label,
                str((card.get("interact_info") or {}).get("liked_count") or ""),
            ]
        )
    return rows


def _run_notes(args: Any, ctx: CliContext, method_name: str) -> int:
    if args.user:
        user_id, token, source = ctx.client.parse_user_url(args.user)
    else:
        user_id = ctx.client.pc.auth.user_id
        token, source = "", ""
    method = getattr(ctx.client.pc, method_name)
    cursor = getattr(args, "cursor", None)
    if cursor is not None:
        data = unwrap_data(
            ctx.client.call(method, user_id, cursor, token, source)
        ) or {}
        notes = list(data.get("notes") or [])
    else:
        fetch = _fetch_notes(ctx, method, user_id, token, source)
        limit = None if args.all else args.limit
        notes = ctx.client.paginate(fetch, limit)
    save_index(notes, "pc_user")

    downloads = []
    if args.download:
        urls = [_note_url(note) for note in notes]
        downloads = ctx.client.download_notes(
            urls,
            Path(args.output or "downloads"),
            "all",
        )

    def render(items: list[dict]) -> None:
        ctx.printer.info(
            render_table(
                ["笔记ID", "标题", "类型", "点赞"],
                _render_note_rows(items),
            )
        )
        for result in downloads:
            if result.path is not None:
                ctx.printer.info(f"已保存: {result.path}")
            elif result.error:
                ctx.printer.info(f"下载失败: {result.url}: {result.error}")

    ctx.printer.output(notes, render)
    raise_for_download_errors(downloads)
    return 0


def cmd_user_notes(args: Any, ctx: CliContext) -> int:
    return _run_notes(args, ctx, "get_user_note_info")


def cmd_user_likes(args: Any, ctx: CliContext) -> int:
    return _run_notes(args, ctx, "get_user_like_note_info")


def cmd_user_collects(args: Any, ctx: CliContext) -> int:
    return _run_notes(args, ctx, "get_user_collect_note_info")


def cmd_user_follow(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.pc.follow_user, args.user_id)
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(f"已关注: {args.user_id}"),
    )
    return 0


def cmd_user_unfollow(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.pc.unfollow_user, args.user_id)
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(f"已取消关注: {args.user_id}"),
    )
    return 0


def register(subparsers) -> None:
    user = subparsers.add_parser("user", help="用户")
    add_common_options(user)
    user_sub = user.add_subparsers(dest="user_command", required=True)

    info = user_sub.add_parser("info", help="用户信息")
    add_common_options(info)
    info.add_argument("user", help="用户 ID 或主页链接")
    info.set_defaults(handler=cmd_user_info)

    for name, handler in (
        ("notes", cmd_user_notes),
        ("likes", cmd_user_likes),
        ("collects", cmd_user_collects),
    ):
        parser = user_sub.add_parser(name, help=f"用户的 {name} 列表")
        add_common_options(parser)
        parser.add_argument(
            "user",
            nargs="?",
            default=None,
            help="用户主页链接；省略时默认当前账号",
        )
        limit_group = parser.add_mutually_exclusive_group()
        limit_group.add_argument("--limit", type=int, default=20)
        limit_group.add_argument("--all", action="store_true")
        parser.add_argument("--cursor", default=None)
        parser.add_argument("--download", action="store_true")
        parser.add_argument("-o", "--output", default=None)
        parser.set_defaults(handler=handler)

    follow = user_sub.add_parser("follow", help="关注用户")
    add_common_options(follow)
    follow.add_argument("user_id")
    follow.set_defaults(handler=cmd_user_follow)

    unfollow = user_sub.add_parser("unfollow", help="取消关注")
    add_common_options(unfollow)
    unfollow.add_argument("user_id")
    unfollow.set_defaults(handler=cmd_user_unfollow)
