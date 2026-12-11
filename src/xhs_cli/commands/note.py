from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from ..args import add_common_options
from ..client import CliContext, raise_for_download_errors
from ..errors import ApiError, UsageError
from ..output import render_table
from ..refs import note_id_from_ref, resolve_note_ref


def _note_card(response: dict) -> dict:
    items = ((response or {}).get("data") or {}).get("items") or []
    if not items:
        raise ApiError("笔记不存在或接口未返回 items")
    return (items[0] or {}).get("note_card") or {}


def _image_urls(card: dict) -> list[str]:
    urls: list[str] = []
    for image in card.get("image_list") or []:
        url = ""
        for info in reversed(image.get("info_list") or []):
            if isinstance(info, dict) and info.get("url"):
                url = str(info["url"])
                break
        if not url:
            url = str(image.get("url_default") or image.get("url") or "")
        if url:
            urls.append(url)
    return urls


def _video_url(card: dict) -> str:
    stream = ((card.get("video") or {}).get("media") or {}).get("stream") or {}
    codecs = ["h264", "EF4", "h265", "EF5"] + [
        key for key in stream if key not in ("h264", "EF4", "h265", "EF5")
    ]
    for codec in codecs:
        for item in stream.get(codec) or []:
            url = item.get("master_url") or item.get("url")
            if url:
                return str(url)
    return ""


def _format_time(value: Any) -> str:
    try:
        return datetime.fromtimestamp(int(value) / 1000).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OSError):
        return ""


def _render_note(response: dict, ctx: CliContext) -> None:
    card = _note_card(response)
    user = card.get("user") or {}
    stats = card.get("interact_info") or {}
    note_type = "视频" if card.get("type") == "video" else "图集"
    title = card.get("title") or card.get("display_title") or ""
    ctx.printer.info(f"[{note_type}] {title}")
    ctx.printer.info(f"作者: {user.get('nickname') or ''} ({user.get('user_id') or ''})")
    ctx.printer.info(
        "互动: "
        f"赞 {stats.get('liked_count', '')} / "
        f"藏 {stats.get('collected_count', '')} / "
        f"评 {stats.get('comment_count', '')} / "
        f"分享 {stats.get('share_count', '')}"
    )
    if card.get("time"):
        ctx.printer.info(f"发布: {_format_time(card.get('time'))}")
    if card.get("ip_location"):
        ctx.printer.info(f"IP: {card['ip_location']}")
    tags = [tag.get("name") for tag in card.get("tag_list") or [] if tag.get("name")]
    if tags:
        ctx.printer.info(f"标签: {', '.join(tags)}")
    images = _image_urls(card)
    if images:
        ctx.printer.info(f"图片 ({len(images)}):")
        for url in images:
            ctx.printer.info(f"  {url}")
    video = _video_url(card)
    if video:
        ctx.printer.info(f"视频: {video}")


def cmd_note_get(args: Any, ctx: CliContext) -> int:
    urls = [
        ctx.client.normalize_note_url(resolve_note_ref(value))
        for value in args.note
    ]
    responses = []
    for url in urls:
        response = ctx.client.call(ctx.client.pc.get_note_info, url)
        _note_card(response or {})
        responses.append(response)

    downloads = None
    if args.download:
        downloads = ctx.client.download_notes(
            urls,
            Path(args.output or "downloads"),
            args.media,
        )

    def render(data: list[dict]) -> None:
        for response in data:
            _render_note(response, ctx)
        for result in downloads or []:
            if result.path is not None:
                ctx.printer.info(f"已保存: {result.path}")
            elif result.error:
                ctx.printer.info(f"下载失败: {result.url}: {result.error}")

    ctx.printer.output(responses, render)
    raise_for_download_errors(downloads or [])
    return 0


def _comments_container(response: Any) -> dict:
    if not isinstance(response, dict):
        return {}
    data = response.get("data")
    return data if isinstance(data, dict) else response


def cmd_note_comments(args: Any, ctx: CliContext) -> int:
    url = ctx.client.normalize_note_url(resolve_note_ref(args.url))
    note_id, token = ctx.client.parse_note_url(url)
    if args.all:
        comments = ctx.client.call(ctx.client.pc.get_note_all_comment, url)
        if not args.replies:
            for comment in comments:
                if isinstance(comment, dict):
                    comment["sub_comments"] = []
    else:
        def fetch(cursor: str):
            response = ctx.client.call(
                ctx.client.pc.get_note_out_comment,
                note_id,
                cursor,
                token,
            )
            container = _comments_container(response)
            page = list(container.get("comments") or [])
            next_cursor = str(container.get("cursor") or "")
            has_more = bool(container.get("has_more"))
            return page, next_cursor if has_more and next_cursor else None

        comments = ctx.client.paginate(fetch, args.limit)
        if args.replies:
            for comment in comments:
                if not comment.get("sub_comment_has_more"):
                    continue
                try:
                    ctx.client.call(
                        ctx.client.pc.get_note_all_inner_comment,
                        comment,
                        token,
                    )
                except Exception:  # noqa: BLE001
                    continue

    def render(items: list[dict]) -> None:
        rows = []
        for comment in items:
            user = comment.get("user_info") or {}
            rows.append(
                [
                    str(user.get("nickname") or ""),
                    str(comment.get("content") or ""),
                    str(comment.get("like_count") or ""),
                    str(len(comment.get("sub_comments") or [])),
                ]
            )
        ctx.printer.info(render_table(["作者", "内容", "点赞", "回复"], rows))

    ctx.printer.output(comments, render)
    return 0


def cmd_note_like(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note)
    method = ctx.client.pc.unlike_note if args.undo else ctx.client.pc.like_note
    data = ctx.client.call(method, note_id)
    action = "已取消点赞" if args.undo else "已点赞"
    ctx.printer.output(data, lambda _: ctx.printer.info(f"{action}: {note_id}"))
    return 0


def cmd_note_favorite(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note)
    method = (
        ctx.client.pc.unfavorite_note
        if args.undo
        else ctx.client.pc.favorite_note
    )
    data = ctx.client.call(method, note_id)
    action = "已取消收藏" if args.undo else "已收藏"
    ctx.printer.output(data, lambda _: ctx.printer.info(f"{action}: {note_id}"))
    return 0


def cmd_note_comment(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note)
    data = ctx.client.call(ctx.client.pc.post_comment, note_id, args.content)
    ctx.printer.output(data, lambda _: ctx.printer.info(f"评论已发送: {note_id}"))
    return 0


def cmd_note_reply(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note)
    data = ctx.client.call(
        ctx.client.pc.reply_comment,
        note_id,
        args.comment_id,
        args.content,
    )
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(f"回复已发送: {args.comment_id}"),
    )
    return 0


def _confirm(text: str) -> bool:
    try:
        return input(f"{text} [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def cmd_note_delete_comment(args: Any, ctx: CliContext) -> int:
    note_id = note_id_from_ref(args.note_id)
    if args.dry_run:
        ctx.printer.output(
            {
                "dry_run": True,
                "note_id": note_id,
                "comment_id": args.comment_id,
            },
            lambda data: ctx.printer.info(
                f"将删除评论 {data['comment_id']} (笔记 {data['note_id']})"
            ),
        )
        return 0
    if not args.yes and not _confirm(
        f"删除评论 {args.comment_id} (笔记 {note_id})?"
    ):
        raise UsageError("已取消")
    data = ctx.client.call(
        ctx.client.pc.delete_comment,
        note_id,
        args.comment_id,
    )
    ctx.printer.output(
        data,
        lambda _: ctx.printer.info(f"评论已删除: {args.comment_id}"),
    )
    return 0


def cmd_note_replies(args: Any, ctx: CliContext) -> int:
    url = ctx.client.normalize_note_url(resolve_note_ref(args.note))
    note_id, token = ctx.client.parse_note_url(url)

    def fetch(cursor: str):
        response = ctx.client.call(
            ctx.client.pc.get_note_inner_comment,
            {"note_id": note_id, "id": args.comment_id},
            cursor,
            token,
        )
        container = _comments_container(response)
        page = list(container.get("comments") or [])
        next_cursor = str(container.get("cursor") or "")
        return page, next_cursor if container.get("has_more") and next_cursor else None

    replies = ctx.client.paginate(fetch, args.limit)

    def render(items: list[dict]) -> None:
        rows = []
        for comment in items:
            user = comment.get("user_info") or {}
            rows.append(
                [
                    str(user.get("nickname") or ""),
                    str(comment.get("content") or ""),
                    str(comment.get("like_count") or ""),
                ]
            )
        ctx.printer.info(render_table(["作者", "内容", "点赞"], rows))

    ctx.printer.output(replies, render)
    return 0


def register(subparsers) -> None:
    note = subparsers.add_parser("note", help="笔记")
    add_common_options(note)
    note_sub = note.add_subparsers(dest="note_command", required=True)

    get = note_sub.add_parser("get", help="获取笔记详情")
    add_common_options(get)
    get.add_argument("note", nargs="+", help="笔记链接或 ID")
    get.add_argument("--download", action="store_true", help="下载媒体")
    get.add_argument("-o", "--output", default=None, help="下载目录")
    get.add_argument(
        "--media",
        choices=["all", "image", "video"],
        default="all",
        help="下载内容",
    )
    get.set_defaults(handler=cmd_note_get)

    comments = note_sub.add_parser("comments", help="获取笔记评论")
    add_common_options(comments)
    comments.add_argument("url", help="笔记链接或 ID")
    comments.add_argument("--limit", type=int, default=20, help="一级评论数量")
    comments.add_argument("--all", action="store_true", help="获取全部评论")
    replies = comments.add_mutually_exclusive_group()
    replies.add_argument("--replies", dest="replies", action="store_true", default=True)
    replies.add_argument("--no-replies", dest="replies", action="store_false")
    comments.set_defaults(handler=cmd_note_comments)

    like = note_sub.add_parser("like", help="点赞/取消点赞")
    add_common_options(like)
    like.add_argument("note", help="笔记链接、ID 或短索引")
    like.add_argument("--undo", action="store_true", help="取消点赞")
    like.set_defaults(handler=cmd_note_like)

    favorite = note_sub.add_parser("favorite", help="收藏/取消收藏")
    add_common_options(favorite)
    favorite.add_argument("note", help="笔记链接、ID 或短索引")
    favorite.add_argument("--undo", action="store_true", help="取消收藏")
    favorite.set_defaults(handler=cmd_note_favorite)

    comment = note_sub.add_parser("comment", help="发表评论")
    add_common_options(comment)
    comment.add_argument("note", help="笔记链接、ID 或短索引")
    comment.add_argument("-c", "--content", required=True)
    comment.set_defaults(handler=cmd_note_comment)

    reply = note_sub.add_parser("reply", help="回复评论")
    add_common_options(reply)
    reply.add_argument("note", help="笔记链接、ID 或短索引")
    reply.add_argument("--comment-id", required=True)
    reply.add_argument("-c", "--content", required=True)
    reply.set_defaults(handler=cmd_note_reply)

    delete_comment = note_sub.add_parser(
        "delete-comment",
        help="删除自己的评论",
    )
    add_common_options(delete_comment)
    delete_comment.add_argument("note_id", help="笔记链接、ID 或短索引")
    delete_comment.add_argument("comment_id")
    delete_comment.add_argument("-y", "--yes", action="store_true")
    delete_comment.add_argument("--dry-run", action="store_true")
    delete_comment.set_defaults(handler=cmd_note_delete_comment)

    replies_cmd = note_sub.add_parser("replies", help="查看评论的回复")
    add_common_options(replies_cmd)
    replies_cmd.add_argument("note", help="笔记链接、ID 或短索引")
    replies_cmd.add_argument("comment_id")
    replies_cmd.add_argument("--limit", type=int, default=30)
    replies_cmd.set_defaults(handler=cmd_note_replies)
