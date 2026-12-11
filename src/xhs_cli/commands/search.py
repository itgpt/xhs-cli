from __future__ import annotations

from pathlib import Path
from typing import Any

from ..args import add_common_options
from ..client import CliContext, raise_for_download_errors
from ..errors import UsageError
from ..output import render_table
from ..refs import save_index

SORT_CHOICES = {
    "general": 0,
    "latest": 1,
    "likes": 2,
    "comments": 3,
    "collects": 4,
}
TYPE_CHOICES = {"all": 0, "video": 1, "image": 2}
TIME_CHOICES = {"all": 0, "day": 1, "week": 2, "halfyear": 3}
RANGE_CHOICES = {"all": 0, "viewed": 1, "unviewed": 2, "followed": 3}
POS_CHOICES = {"all": 0, "city": 1, "nearby": 2}


def _parse_geo(value: str) -> dict:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 2:
        raise UsageError("--geo 格式应为 LAT,LNG")
    try:
        return {"latitude": float(parts[0]), "longitude": float(parts[1])}
    except ValueError as exc:
        raise UsageError("--geo 格式应为 LAT,LNG") from exc


def _note_url(item: dict) -> str:
    return (
        f"https://www.xiaohongshu.com/explore/{item.get('id') or ''}"
        f"?xsec_token={item.get('xsec_token') or ''}"
    )


def _note_rows(items: list[dict]) -> list[list[str]]:
    rows = []
    for index, item in enumerate(items, 1):
        card = item.get("note_card") or {}
        user = card.get("user") or {}
        note_type = card.get("type")
        type_label = "视频" if note_type == "video" else "图文" if note_type == "normal" else ""
        rows.append(
            [
                str(index),
                str(card.get("display_title") or card.get("title") or ""),
                str(user.get("nickname") or ""),
                type_label,
                str((card.get("interact_info") or {}).get("liked_count") or ""),
                str(item.get("id") or ""),
            ]
        )
    return rows


def cmd_search_notes(args: Any, ctx: CliContext) -> int:
    sort = SORT_CHOICES[args.sort]
    note_type = TYPE_CHOICES[args.type]
    note_time = TIME_CHOICES[args.time]
    note_range = RANGE_CHOICES[args.range]
    pos_distance = POS_CHOICES[args.pos]
    if pos_distance and not args.geo:
        raise UsageError("--pos city/nearby 时必须提供 --geo LAT,LNG")
    geo = _parse_geo(args.geo) if args.geo else ""

    page = getattr(args, "page", None)
    if page is not None:
        response = ctx.client.call(
            ctx.client.pc.search_note,
            args.query,
            page,
            sort,
            note_type,
            note_time,
            note_range,
            pos_distance,
            geo,
        )
        items = ((response or {}).get("data") or {}).get("items") or []
    else:
        items = ctx.client.call(
            ctx.client.pc.search_some_note,
            args.query,
            args.limit,
            sort,
            note_type,
            note_time,
            note_range,
            pos_distance,
            geo,
        )
    items = list(items or [])
    notes = [item for item in items if item.get("model_type") == "note"]
    save_index(notes, "pc_search")

    downloads = []
    if args.download:
        downloads = ctx.client.download_notes(
            [_note_url(item) for item in notes],
            Path(args.output or "downloads"),
            "all",
        )

    def render(data: list[dict]) -> None:
        filtered = [item for item in data if item.get("model_type") == "note"]
        ctx.printer.info(
            render_table(
                ["#", "标题", "作者", "类型", "点赞", "笔记ID"],
                _note_rows(filtered),
            )
        )
        for result in downloads:
            if result.path is not None:
                ctx.printer.info(f"已保存: {result.path}")
            elif result.error:
                ctx.printer.info(f"下载失败: {result.url}: {result.error}")

    ctx.printer.output(items, render)
    raise_for_download_errors(downloads)
    return 0


def _user_rows(users: list[dict]) -> list[list[str]]:
    rows = []
    for user in users:
        info = user.get("user_info") or user
        basic = info.get("basic_info") or {}
        interactions = info.get("interactions") or []
        fans = ""
        for item in interactions:
            if isinstance(item, dict) and str(item.get("type")) == "fans":
                fans = str(item.get("count") or "")
                break
        rows.append(
            [
                str(info.get("nickname") or basic.get("nickname") or ""),
                str(info.get("red_id") or basic.get("red_id") or ""),
                fans,
                str(info.get("user_id") or user.get("id") or ""),
            ]
        )
    return rows


def cmd_search_users(args: Any, ctx: CliContext) -> int:
    users = ctx.client.call(
        ctx.client.pc.search_some_user,
        args.query,
        args.limit,
    )
    users = list(users or [])
    ctx.printer.output(
        users,
        lambda data: ctx.printer.info(
            render_table(["昵称", "小红书号", "粉丝", "用户ID"], _user_rows(data))
        ),
    )
    return 0


def cmd_search_topics(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.creator.get_topic, args.query)
    topics = ((data or {}).get("data") or {}).get("topic_info_dtos") or []

    def render(items: list[dict]) -> None:
        rows = [
            [
                str(item.get("id") or ""),
                str(item.get("name") or ""),
                str(item.get("view_num") or item.get("view_count") or ""),
            ]
            for item in items
        ]
        ctx.printer.info(render_table(["话题ID", "名称", "浏览数"], rows))

    ctx.printer.output(topics, render)
    return 0


def register(subparsers) -> None:
    search = subparsers.add_parser("search", help="搜索")
    add_common_options(search)
    search_sub = search.add_subparsers(dest="search_command", required=True)

    notes = search_sub.add_parser("notes", help="搜索笔记")
    add_common_options(notes)
    notes.add_argument("query", help="关键词")
    notes.add_argument("--limit", type=int, default=20)
    notes.add_argument("--page", type=int, default=None)
    notes.add_argument("--sort", choices=list(SORT_CHOICES), default="general")
    notes.add_argument("--type", choices=list(TYPE_CHOICES), default="all")
    notes.add_argument("--time", choices=list(TIME_CHOICES), default="all")
    notes.add_argument("--range", choices=list(RANGE_CHOICES), default="all")
    notes.add_argument("--pos", choices=list(POS_CHOICES), default="all")
    notes.add_argument("--geo", default=None, help="LAT,LNG")
    notes.add_argument("--download", action="store_true")
    notes.add_argument("-o", "--output", default=None)
    notes.set_defaults(handler=cmd_search_notes)

    users = search_sub.add_parser("users", help="搜索用户")
    add_common_options(users)
    users.add_argument("query", help="关键词")
    users.add_argument("--limit", type=int, default=20)
    users.set_defaults(handler=cmd_search_users)

    topics = search_sub.add_parser("topics", help="搜索话题")
    add_common_options(topics)
    topics.add_argument("query")
    topics.set_defaults(handler=cmd_search_topics)
