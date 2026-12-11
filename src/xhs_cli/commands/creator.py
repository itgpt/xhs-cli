from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from ..args import add_common_options
from ..client import CliContext
from ..errors import ApiError, UsageError
from ..output import render_table
from ..refs import note_id_from_ref, save_index


def _check_files(paths: list[str]) -> list[Path]:
    resolved = [Path(path).expanduser().resolve() for path in paths]
    missing = [str(path) for path in resolved if not path.is_file()]
    if missing:
        raise UsageError(f"文件不存在: {', '.join(missing)}")
    return resolved


def cmd_creator_publish(args: Any, ctx: CliContext) -> int:
    if bool(args.images) == bool(args.video):
        raise UsageError("--images 与 --video 必须二选一")

    if args.images:
        media_type = "image"
        paths = _check_files(list(args.images))
    else:
        media_type = "video"
        path = _check_files([args.video])[0]

    topics = [
        topic.strip()
        for topic in str(args.topics or "").split(",")
        if topic.strip()
    ]

    post_time = None
    if args.schedule:
        try:
            scheduled = datetime.strptime(args.schedule, "%Y-%m-%d %H:%M")
        except ValueError as exc:
            raise UsageError("--schedule 格式应为 YYYY-MM-DD HH:MM") from exc
        if scheduled <= datetime.now():
            raise UsageError("--schedule 必须是未来时间")
        post_time = str(int(scheduled.timestamp() * 1000))

    if args.private and args.type is not None:
        raise UsageError("--private 与 --type 不能同时使用")
    privacy_type = args.type if args.type is not None else (0 if args.private else 1)

    note_info: dict[str, Any] = {
        "title": args.title or "",
        "desc": args.desc or "",
        "media_type": media_type,
        "topics": topics,
        "type": privacy_type,
    }
    if media_type == "image":
        note_info["images"] = [str(item) for item in paths]
    else:
        note_info["video"] = str(path)
    if args.location:
        note_info["location"] = args.location
    if post_time is not None:
        note_info["postTime"] = post_time

    success, message, result = ctx.client.creator.post_note(note_info)
    if not success:
        raise ApiError(str(message) or "发布失败")

    def render(_: Any) -> None:
        ctx.printer.info("发布成功")
        if message:
            ctx.printer.info(str(message))

    ctx.printer.output(result, render)
    return 0


def _posted_rows(notes: list[dict]) -> list[list[str]]:
    rows = []
    for note in notes:
        rows.append(
            [
                str(note.get("id") or note.get("note_id") or ""),
                str(
                    note.get("title")
                    or note.get("display_title")
                    or note.get("desc")
                    or ""
                ),
                str(note.get("type") or ""),
                str(
                    note.get("time")
                    or note.get("publish_time")
                    or note.get("create_time")
                    or ""
                ),
            ]
        )
    return rows


def _posted_notes_page(ctx: CliContext, page: int, tab: int) -> list[dict]:
    response = ctx.client.call(
        ctx.client.creator.get_posted_notes_page,
        page,
        tab,
    )
    notes = ((response or {}).get("data") or {}).get("notes") or []
    if not notes and page == 0:
        # The first Creator page can be a cold/warm-up response; retry once.
        response = ctx.client.call(
            ctx.client.creator.get_posted_notes_page,
            page,
            tab,
        )
        notes = ((response or {}).get("data") or {}).get("notes") or []
    return notes


def cmd_creator_posts(args: Any, ctx: CliContext) -> int:
    if args.all:
        notes = ctx.client.call(
            ctx.client.creator.get_all_posted_notes,
            args.tab,
        )
    else:
        notes = _posted_notes_page(ctx, args.page, args.tab)
    notes = [note for note in notes or [] if isinstance(note, dict)]
    save_index(notes, "pc_creatormng")

    ctx.printer.output(
        notes,
        lambda data: ctx.printer.info(
            render_table(["ID", "标题", "类型", "发布时间"], _posted_rows(data))
        ),
    )
    return 0


def cmd_creator_topics(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.creator.get_topic, args.keyword)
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


def cmd_creator_locations(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.creator.get_location_info, args.keyword)
    pois = ((data or {}).get("data") or {}).get("poi_list") or []

    def render(items: list[dict]) -> None:
        rows = [
            [
                str(item.get("name") or ""),
                str(item.get("full_address") or ""),
                str(item.get("poi_id") or ""),
            ]
            for item in items
        ]
        ctx.printer.info(render_table(["名称", "地址", "POI ID"], rows))

    ctx.printer.output(pois, render)
    return 0


def _confirm(text: str) -> bool:
    try:
        return input(f"{text} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def cmd_creator_delete(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note_id)
    if args.dry_run:
        ctx.printer.output(
            {"dry_run": True, "note_id": note_id},
            lambda data: ctx.printer.info(f"将删除笔记: {data['note_id']}"),
        )
        return 0
    if not args.yes and not _confirm(f"删除笔记 {note_id}?"):
        raise UsageError("已取消")

    success, message, result = ctx.client.creator.delete_note(note_id)
    if not success:
        raise ApiError(str(message) or "删除失败")
    payload = result or {"success": True, "note_id": note_id}
    ctx.printer.output(
        payload,
        lambda _: ctx.printer.info(f"笔记已删除: {note_id}"),
    )
    return 0


def register(subparsers) -> None:
    creator = subparsers.add_parser("creator", help="创作者平台")
    add_common_options(creator)
    creator_sub = creator.add_subparsers(dest="creator_command", required=True)

    posts = creator_sub.add_parser("posts", help="已发布作品")
    add_common_options(posts)
    page_group = posts.add_mutually_exclusive_group()
    page_group.add_argument("--page", type=int, default=0)
    page_group.add_argument("--all", action="store_true")
    posts.add_argument("--tab", type=int, default=0)
    posts.set_defaults(handler=cmd_creator_posts)

    publish = creator_sub.add_parser("publish", help="发布作品")
    add_common_options(publish)
    publish.add_argument("--title", default="")
    publish.add_argument("--desc", "--body", dest="desc", default="")
    media = publish.add_mutually_exclusive_group(required=True)
    media.add_argument("--images", nargs="+", help="图片路径")
    media.add_argument("--video", help="视频路径")
    publish.add_argument("--topics", default=None, help="逗号分隔的话题")
    publish.add_argument("--location", default=None, help="地点名称")
    publish.add_argument("--schedule", default=None, help="YYYY-MM-DD HH:MM")
    privacy = publish.add_mutually_exclusive_group()
    privacy.add_argument("--private", action="store_true")
    privacy.add_argument("--type", type=int, default=None)
    publish.set_defaults(handler=cmd_creator_publish)

    topics = creator_sub.add_parser("topics", help="查询话题")
    add_common_options(topics)
    topics.add_argument("keyword")
    topics.set_defaults(handler=cmd_creator_topics)

    locations = creator_sub.add_parser("locations", help="查询地点")
    add_common_options(locations)
    locations.add_argument("keyword")
    locations.set_defaults(handler=cmd_creator_locations)

    delete = creator_sub.add_parser("delete", help="删除笔记")
    add_common_options(delete)
    delete.add_argument("note_id", help="笔记 ID、链接或短索引")
    delete.add_argument("-y", "--yes", action="store_true")
    delete.add_argument("--dry-run", action="store_true")
    delete.set_defaults(handler=cmd_creator_delete)
