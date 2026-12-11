from __future__ import annotations

from pathlib import Path
from typing import Any

from ..args import add_common_options
from ..client import CliContext, raise_for_download_errors
from ..output import render_table
from ..refs import save_index

HOT_CATEGORIES = {
    "fashion": "homefeed.fashion_v3",
    "food": "homefeed.food_v3",
    "cosmetics": "homefeed.cosmetics_v3",
    "movie": "homefeed.movie_and_tv_v3",
    "career": "homefeed.career_v3",
    "love": "homefeed.love_v3",
    "home": "homefeed.household_product_v3",
    "gaming": "homefeed.gaming_v3",
    "travel": "homefeed.travel_v3",
    "fitness": "homefeed.fitness_v3",
}


def _list_items(response: Any) -> list[dict]:
    if isinstance(response, list):
        return [item for item in response if isinstance(item, dict)]
    if not isinstance(response, dict):
        return []
    data = response.get("data")
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        for key in ("items", "notes", "channel_list", "channels", "category_list"):
            value = data.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def cmd_feed_channels(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.pc.get_homefeed_all_channel)
    channels = _list_items(data)

    def render(_: Any) -> None:
        rows = []
        for channel in channels:
            rows.append(
                [
                    str(
                        channel.get("id")
                        or channel.get("channel_id")
                        or channel.get("category")
                        or ""
                    ),
                    str(
                        channel.get("name")
                        or channel.get("channel_name")
                        or channel.get("title")
                        or ""
                    ),
                ]
            )
        ctx.printer.info(render_table(["ID", "名称"], rows))

    ctx.printer.output(data, render)
    return 0


def _note_rows(items: list[dict]) -> list[list[str]]:
    rows = []
    for item in items:
        card = item.get("note_card") or {}
        user = card.get("user") or {}
        note_type = card.get("type")
        type_label = "视频" if note_type == "video" else "图文" if note_type == "normal" else ""
        rows.append(
            [
                str(card.get("display_title") or card.get("title") or ""),
                str(user.get("nickname") or ""),
                type_label,
                str((card.get("interact_info") or {}).get("liked_count") or ""),
                str(item.get("id") or item.get("note_id") or ""),
            ]
        )
    return rows


def _note_url(item: dict) -> str:
    return (
        f"https://www.xiaohongshu.com/explore/{item.get('id') or item.get('note_id') or ''}"
        f"?xsec_token={item.get('xsec_token') or ''}"
    )


def cmd_feed_recommend(args: Any, ctx: CliContext) -> int:
    items = ctx.client.call(
        ctx.client.pc.get_homefeed_recommend_by_num,
        args.category,
        args.limit,
    )
    items = [item for item in items or [] if isinstance(item, dict)]
    save_index(items, "pc_feed")

    downloads = []
    if args.download:
        downloads = ctx.client.download_notes(
            [_note_url(item) for item in items],
            Path(args.output or "downloads"),
            "all",
        )

    def render(data: list[dict]) -> None:
        ctx.printer.info(
            render_table(
                ["标题", "作者", "类型", "点赞", "笔记ID"],
                _note_rows(data),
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


def cmd_feed_hot(args: Any, ctx: CliContext) -> int:
    category = HOT_CATEGORIES[args.category]
    items = ctx.client.call(
        ctx.client.pc.get_homefeed_recommend_by_num,
        category,
        args.limit,
    )
    items = [item for item in items or [] if isinstance(item, dict)]
    save_index(items, "pc_feed")

    def render(data: list[dict]) -> None:
        ctx.printer.info(
            render_table(
                ["标题", "作者", "类型", "点赞", "笔记ID"],
                _note_rows(data),
            )
        )

    ctx.printer.output(items, render)
    return 0


def register(subparsers) -> None:
    feed = subparsers.add_parser("feed", help="主页推荐")
    add_common_options(feed)
    feed_sub = feed.add_subparsers(dest="feed_command", required=True)

    channels = feed_sub.add_parser("channels", help="频道列表")
    add_common_options(channels)
    channels.set_defaults(handler=cmd_feed_channels)

    recommend = feed_sub.add_parser("recommend", help="推荐笔记")
    add_common_options(recommend)
    recommend.add_argument("--category", default="", help="频道 ID")
    recommend.add_argument("--limit", type=int, default=20)
    recommend.add_argument("--download", action="store_true")
    recommend.add_argument("-o", "--output", default=None)
    recommend.set_defaults(handler=cmd_feed_recommend)

    hot = feed_sub.add_parser("hot", help="分类热门")
    add_common_options(hot)
    hot.add_argument(
        "-c",
        "--category",
        choices=list(HOT_CATEGORIES),
        default="food",
    )
    hot.add_argument("--limit", type=int, default=20)
    hot.set_defaults(handler=cmd_feed_hot)
