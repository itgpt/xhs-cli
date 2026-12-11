from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from apis.xhs_qianfan_apis import QianFanAPI
from xhs_utils.xhs_pc.state import parse_cookie_kv
from xhs_utils.xhs_qianfan_util import generate_qianfan_data

from ..args import add_common_options
from ..client import CliContext
from ..errors import AuthError, SessionError, UsageError
from ..output import render_table
from ..session import PlatformCredential, SessionData
from .auth import read_cookie_arg


def _api(client: Any) -> tuple[QianFanAPI, dict]:
    cookies = client.qianfan_cookies()
    if not cookies:
        raise AuthError(
            "未配置千帆 Cookie，请先运行: xhs qianfan login --cookie ..."
        )
    return QianFanAPI(), parse_cookie_kv(cookies)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def cmd_qianfan_login(args: Any, ctx: CliContext) -> int:
    cookie = read_cookie_arg(args.cookie, args.cookie_file)
    store = ctx.client.store
    try:
        session = store.load()
    except SessionError:
        session = None
    session = session or SessionData(cookies="")
    timestamp = _now()
    session.qianfan = PlatformCredential(cookies=cookie, saved_at=timestamp)
    session.saved_at = timestamp
    store.save(session)
    payload = {"platform": "qianfan", "session_file": str(store.path)}
    ctx.printer.output(
        payload,
        lambda data: ctx.printer.info(f"千帆 Cookie 已保存: {data['session_file']}"),
    )
    return 0


def cmd_qianfan_logout(args: Any, ctx: CliContext) -> int:
    remaining = ctx.client.store.clear_platform("qianfan")
    payload = {
        "logged_out": True,
        "platform": "qianfan",
        "credentials_remain": bool(remaining),
    }
    ctx.printer.output(
        payload,
        lambda _: ctx.printer.info("千帆 Cookie 已清除"),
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


def cmd_qianfan_categories(args: Any, ctx: CliContext) -> int:
    api, cookies = _api(ctx.client)
    tree = ctx.client.call(api.get_all_categories, cookies)

    def render(categories: list) -> None:
        for first_index, first in enumerate(categories or []):
            if not isinstance(first, dict):
                ctx.printer.info(f"[{first_index}] {first}")
                continue
            ctx.printer.info(
                f"[{first_index}] {first.get('first_category') or ''}"
            )
            for second_index, second in enumerate(
                first.get("second_category") or []
            ):
                ctx.printer.info(f"  [{second_index}] {second}")

    ctx.printer.output(tree, render)
    return 0


def _user_rows(users: list[dict]) -> list[list[str]]:
    rows = []
    for user in users:
        rows.append(
            [
                str(
                    user.get("nick_name")
                    or user.get("nickname")
                    or user.get("name")
                    or ""
                ),
                str(
                    user.get("fans_num")
                    or user.get("fans")
                    or user.get("fans_count")
                    or ""
                ),
                str(user.get("buyer_id") or user.get("user_id") or ""),
            ]
        )
    return rows


def cmd_qianfan_users(args: Any, ctx: CliContext) -> int:
    if args.num is not None and args.page is not None:
        raise UsageError("--num 与 --page 不能同时使用")
    api, cookies = _api(ctx.client)
    tree = ctx.client.call(api.get_all_categories, cookies)
    try:
        generate_qianfan_data(args.choice, tree, 1)
    except (ValueError, IndexError, KeyError, TypeError) as exc:
        raise UsageError("--choice 格式不合法") from exc

    if args.num is not None:
        users = ctx.client.call(
            api.get_some_user,
            args.choice,
            tree,
            args.num,
            cookies,
        )
    else:
        users, _total = ctx.client.call(
            api.get_user_by_page,
            args.choice,
            tree,
            args.page or 1,
            cookies,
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


def cmd_qianfan_user(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_detail", args, ctx)


def cmd_qianfan_cooperation(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_cooperation", args, ctx)


def cmd_qianfan_shop(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_shop", args, ctx)


def cmd_qianfan_item(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_item", args, ctx)


def cmd_qianfan_fans(args: Any, ctx: CliContext) -> int:
    return _detail("get_user_fans", args, ctx)


def register(subparsers) -> None:
    qianfan = subparsers.add_parser("qianfan", help="千帆")
    add_common_options(qianfan)
    qianfan_sub = qianfan.add_subparsers(dest="qianfan_command", required=True)

    login = qianfan_sub.add_parser("login", help="保存千帆 Cookie")
    add_common_options(login)
    cookie_group = login.add_mutually_exclusive_group(required=True)
    cookie_group.add_argument("--cookie", nargs="?", const="-", default=None)
    cookie_group.add_argument("--cookie-file", default=None)
    login.set_defaults(handler=cmd_qianfan_login)

    logout = qianfan_sub.add_parser("logout", help="清除千帆 Cookie")
    add_common_options(logout)
    logout.set_defaults(handler=cmd_qianfan_logout)

    categories = qianfan_sub.add_parser("categories", help="类目树")
    add_common_options(categories)
    categories.set_defaults(handler=cmd_qianfan_categories)

    users = qianfan_sub.add_parser("users", help="分销商列表")
    add_common_options(users)
    users.add_argument("--choice", default="-1", help="类目表达式，如 1(1,3)-2")
    size_group = users.add_mutually_exclusive_group()
    size_group.add_argument("--num", type=int, default=None)
    size_group.add_argument("--page", type=int, default=None)
    users.set_defaults(handler=cmd_qianfan_users)

    for name, handler in (
        ("user", cmd_qianfan_user),
        ("cooperation", cmd_qianfan_cooperation),
        ("shop", cmd_qianfan_shop),
        ("item", cmd_qianfan_item),
        ("fans", cmd_qianfan_fans),
    ):
        parser = qianfan_sub.add_parser(name, help=f"{name} 数据")
        add_common_options(parser)
        parser.add_argument("user_id")
        parser.set_defaults(handler=handler)
