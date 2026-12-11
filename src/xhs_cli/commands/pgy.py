from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from apis.xhs_pugongying_apis import PuGongYingAPI
from xhs_utils.xhs_pc.state import parse_cookie_kv
from xhs_utils.xhs_pugongying_util import generate_pugongying_data

from ..args import add_common_options
from ..client import CliContext
from ..errors import AuthError, SessionError, UsageError
from ..output import render_table
from ..session import PlatformCredential, SessionData
from .auth import read_cookie_arg


def _api(client: Any) -> tuple[PuGongYingAPI, dict]:
    cookies = client.pgy_cookies()
    if not cookies:
        raise AuthError(
            "未配置蒲公英 Cookie，请先运行: xhs pgy login --cookie ..."
        )
    return PuGongYingAPI(), parse_cookie_kv(cookies)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def cmd_pgy_login(args: Any, ctx: CliContext) -> int:
    cookie = read_cookie_arg(args.cookie, args.cookie_file)
    store = ctx.client.store
    try:
        session = store.load()
    except SessionError:
        session = None
    session = session or SessionData(cookies="")
    timestamp = _now()
    session.pgy = PlatformCredential(cookies=cookie, saved_at=timestamp)
    session.saved_at = timestamp
    store.save(session)
    payload = {"platform": "pgy", "session_file": str(store.path)}
    ctx.printer.output(
        payload,
        lambda data: ctx.printer.info(f"蒲公英 Cookie 已保存: {data['session_file']}"),
    )
    return 0


def cmd_pgy_logout(args: Any, ctx: CliContext) -> int:
    remaining = ctx.client.store.clear_platform("pgy")
    payload = {
        "logged_out": True,
        "platform": "pgy",
        "credentials_remain": bool(remaining),
    }
    ctx.printer.output(
        payload,
        lambda _: ctx.printer.info("蒲公英 Cookie 已清除"),
    )
    return 0


def _render_mapping(ctx: CliContext, payload: Any) -> None:
    if not isinstance(payload, dict):
        ctx.printer.info(str(payload))
        return
    for key, value in payload.items():
        if isinstance(value, (dict, list)):
            text = json.dumps(value, ensure_ascii=False)
        else:
            text = str(value)
        ctx.printer.info(f"{key}: {text[:160]}")


def cmd_pgy_me(args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    data = ctx.client.call(api.get_self_info, cookies)
    ctx.printer.output(data, lambda payload: _render_mapping(ctx, payload))
    return 0


def cmd_pgy_categories(args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    tree = ctx.client.call(api.get_all_categories, cookies)

    def render(categories: list) -> None:
        for first_index, first in enumerate(categories or []):
            first_tag = first.get("taxonomy1Tag") if isinstance(first, dict) else first
            if isinstance(first_tag, dict):
                first_tag = first_tag.get("name") or first_tag.get("id") or ""
            ctx.printer.info(f"[{first_index}] {first_tag}")
            second_tags = first.get("taxonomy2Tags") if isinstance(first, dict) else []
            for second_index, second in enumerate(second_tags or []):
                if isinstance(second, dict):
                    second = second.get("name") or second.get("id") or ""
                ctx.printer.info(f"  [{second_index}] {second}")

    ctx.printer.output(tree, render)
    return 0


def _user_rows(users: list[dict]) -> list[list[str]]:
    rows = []
    for user in users:
        rows.append(
            [
                str(
                    user.get("nickName")
                    or user.get("nickname")
                    or user.get("name")
                    or ""
                ),
                str(
                    user.get("fansNum")
                    or user.get("fans_num")
                    or user.get("fans")
                    or ""
                ),
                str(user.get("userId") or user.get("user_id") or ""),
            ]
        )
    return rows


def cmd_pgy_users(args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    tree = ctx.client.call(api.get_all_categories, cookies)
    try:
        content_tag = generate_pugongying_data(args.choice, tree)
    except (ValueError, IndexError, KeyError, TypeError) as exc:
        raise UsageError("--choice 格式不合法") from exc

    if args.num is not None:
        users = ctx.client.call(
            api.get_some_user,
            args.num,
            cookies,
            content_tag,
        )
    else:
        users, _total = ctx.client.call(
            api.get_user_by_page,
            args.page or 1,
            cookies,
            content_tag,
        )
    users = [user for user in users or [] if isinstance(user, dict)]
    ctx.printer.output(
        users,
        lambda data: ctx.printer.info(
            render_table(["昵称", "粉丝", "用户ID"], _user_rows(data))
        ),
    )
    return 0


def _detail(method_name: str, args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    data = ctx.client.call(
        getattr(api, method_name),
        args.user_id,
        cookies,
    )
    ctx.printer.output(data, lambda payload: _render_mapping(ctx, payload))
    return 0


def cmd_pgy_user(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_detail", args, ctx)


def cmd_pgy_notes(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_notes_detail", args, ctx)


def cmd_pgy_fans(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_fans_detail", args, ctx)


def cmd_pgy_fans_history(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_fans_history", args, ctx)


def cmd_pgy_invite(args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    payload = {
        "user_id": args.user_id,
        "productName": args.product,
        "expectedPublishTimeStart": args.start,
        "expectedPublishTimeEnd": args.end,
        "inviteContent": args.content,
        "contactInfo": args.contact,
    }
    if args.dry_run:
        ctx.printer.output(
            payload,
            lambda data: _render_mapping(ctx, data),
        )
        return 0

    data = ctx.client.call(
        api.send_invite,
        args.user_id,
        cookies,
        args.product,
        (args.start, args.end),
        args.content,
        args.contact,
    )
    ctx.printer.output(data, lambda result: _render_mapping(ctx, result))
    return 0


def register(subparsers) -> None:
    pgy = subparsers.add_parser("pgy", help="蒲公英")
    add_common_options(pgy)
    pgy_sub = pgy.add_subparsers(dest="pgy_command", required=True)

    login = pgy_sub.add_parser("login", help="保存蒲公英 Cookie")
    add_common_options(login)
    cookie_group = login.add_mutually_exclusive_group(required=True)
    cookie_group.add_argument("--cookie", nargs="?", const="-", default=None)
    cookie_group.add_argument("--cookie-file", default=None)
    login.set_defaults(handler=cmd_pgy_login)

    logout = pgy_sub.add_parser("logout", help="清除蒲公英 Cookie")
    add_common_options(logout)
    logout.set_defaults(handler=cmd_pgy_logout)

    me = pgy_sub.add_parser("me", help="自己的信息")
    add_common_options(me)
    me.set_defaults(handler=cmd_pgy_me)

    categories = pgy_sub.add_parser("categories", help="类目树")
    add_common_options(categories)
    categories.set_defaults(handler=cmd_pgy_categories)

    users = pgy_sub.add_parser("users", help="博主列表")
    add_common_options(users)
    users.add_argument("--choice", default="-1", help="类目表达式，如 1(1,3)-2")
    size_group = users.add_mutually_exclusive_group()
    size_group.add_argument("--num", type=int, default=None)
    size_group.add_argument("--page", type=int, default=1)
    users.set_defaults(handler=cmd_pgy_users)

    for name, handler in (
        ("user", cmd_pgy_user),
        ("notes", cmd_pgy_notes),
        ("fans", cmd_pgy_fans),
        ("fans-history", cmd_pgy_fans_history),
    ):
        parser = pgy_sub.add_parser(name, help=f"{name} 数据")
        add_common_options(parser)
        parser.add_argument("user_id")
        parser.set_defaults(handler=handler)

    invite = pgy_sub.add_parser("invite", help="发起合作邀请")
    add_common_options(invite)
    invite.add_argument("user_id")
    invite.add_argument("--product", required=True)
    invite.add_argument("--start", required=True, help="期望开始时间，原样传给接口")
    invite.add_argument("--end", required=True, help="期望结束时间，原样传给接口")
    invite.add_argument("--content", required=True)
    invite.add_argument("--contact", required=True)
    invite.add_argument("--dry-run", action="store_true")
    invite.set_defaults(handler=cmd_pgy_invite)
