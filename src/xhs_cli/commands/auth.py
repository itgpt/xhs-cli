from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from apis.xhs_pc_apis import XHS_Apis
from xhs_utils.xhs_auth import XHSUnifiedAuth

from ..args import add_common_options, build_proxies
from ..browser_cookies import read_browser_cookie
from ..errors import SessionError, UsageError
from ..client import CliContext, unwrap_data


def read_cookie_arg(value: str | None, cookie_file: str | None) -> str:
    if cookie_file:
        try:
            text = Path(cookie_file).expanduser().read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise UsageError(f"无法读取 Cookie 文件: {cookie_file}") from exc
    elif value is not None:
        text = sys.stdin.read().strip() if value == "-" else value.strip()
    else:
        raise UsageError("请提供 --cookie 或 --cookie-file")
    if not text:
        raise UsageError("Cookie 为空")
    return text


def cmd_login(args: Any, ctx: CliContext) -> int:
    store = ctx.client.store
    try:
        existing = store.load()
    except SessionError:
        existing = None
    if args.no_overwrite and existing is not None and existing.cookies:
        raise UsageError("已有登录会话；如需覆盖请去掉 --no-overwrite")

    proxies = build_proxies(getattr(args, "proxy", None))
    if getattr(args, "phone", False):
        auth = XHSUnifiedAuth.from_phone_login(proxies=proxies)
        source = "phone"
    elif getattr(args, "browser", None) is not None:
        cookie = read_browser_cookie(
            None if args.browser in (None, "auto") else args.browser
        )
        auth = XHSUnifiedAuth.from_cookie(cookie, proxies=proxies)
        source = "browser"
    elif getattr(args, "cookie", None) is not None or getattr(args, "cookie_file", None):
        cookie = read_cookie_arg(args.cookie, args.cookie_file)
        auth = XHSUnifiedAuth.from_cookie(cookie, proxies=proxies)
        source = "cookie"
    else:
        auth = XHSUnifiedAuth.from_qrcode_login(
            show_in_terminal=True,
            proxies=proxies,
        )
        source = "qrcode"

    try:
        user = None
        try:
            success, _, response = XHS_Apis(auth.pc).get_user_me()
            if success:
                user = (response or {}).get("data")
        except Exception:  # noqa: BLE001
            user = None

        ctx.client.save_login(auth, source)
        payload = {
            "user": user,
            "session_file": str(store.path),
        }

        def render(data: dict) -> None:
            profile = data.get("user") or {}
            nickname = profile.get("nickname") or ""
            user_id = profile.get("user_id") or ""
            ctx.printer.info(f"登录成功: {nickname} ({user_id})")
            ctx.printer.info(f"会话已保存: {data['session_file']}")

        ctx.printer.output(payload, render)
        return 0
    finally:
        close = getattr(auth, "close", None)
        if callable(close):
            close()


def cmd_logout(args: Any, ctx: CliContext) -> int:
    store = ctx.client.store
    if args.all:
        store.delete_all()
        remaining = None
    else:
        remaining = store.clear_main()
    payload = {
        "logged_out": True,
        "all": bool(args.all),
        "platform_credentials_remain": bool(
            remaining is not None and (remaining.pgy or remaining.qianfan)
        ),
    }
    ctx.printer.output(payload, lambda _: ctx.printer.info("已退出登录"))
    return 0


def cmd_session(args: Any, ctx: CliContext) -> int:
    store = ctx.client.store
    session = store.load()
    payload = {
        "logged_in": bool(session and session.cookies),
        "session_file": str(store.path),
        "saved_at": session.saved_at if session else "",
        "user_id": session.user_id if session else "",
        "login_source": session.login_source if session else "",
        "pgy": bool(session and session.pgy),
        "qianfan": bool(session and session.qianfan),
    }

    def render(data: dict) -> None:
        if not data["logged_in"]:
            ctx.printer.info("未登录")
        else:
            ctx.printer.info(f"用户: {data['user_id']} ({data['login_source']})")
            ctx.printer.info(f"保存时间: {data['saved_at']}")
        ctx.printer.info(f"会话文件: {data['session_file']}")
        ctx.printer.info(
            f"蒲公英凭据: {'有' if data['pgy'] else '无'}；"
            f"千帆凭据: {'有' if data['qianfan'] else '无'}"
        )

    ctx.printer.output(payload, render)
    return 0


def cmd_whoami(args: Any, ctx: CliContext) -> int:
    data = ctx.client.call(ctx.client.pc.get_user_me)

    def render(profile: dict) -> None:
        profile = unwrap_data(profile) or {}
        labels = (
            ("昵称", "nickname"),
            ("小红书号", "red_id"),
            ("IP", "ip_location"),
            ("粉丝", "fans"),
        )
        for label, key in labels:
            if key in profile:
                ctx.printer.info(f"{label}: {profile[key]}")

    ctx.printer.output(data, render)
    return 0


def register(subparsers) -> None:
    login = subparsers.add_parser("login", help="登录并保存会话")
    add_common_options(login)
    mode = login.add_mutually_exclusive_group()
    mode.add_argument("--phone", action="store_true", help="手机验证码登录")
    mode.add_argument(
        "--browser",
        nargs="?",
        const="auto",
        default=None,
        help="从浏览器提取 Cookie，可选 chrome/edge/firefox/safari 等",
    )
    mode.add_argument(
        "--cookie",
        nargs="?",
        const="-",
        default=None,
        help="Cookie 字符串；省略值或传 - 时从 stdin 读取",
    )
    mode.add_argument("--cookie-file", default=None, help="从文件读取 Cookie")
    login.add_argument(
        "--no-overwrite",
        action="store_true",
        help="已有会话时拒绝覆盖",
    )
    login.set_defaults(handler=cmd_login)

    logout = subparsers.add_parser("logout", help="退出登录")
    add_common_options(logout)
    logout.add_argument("--all", action="store_true", help="同时清除平台凭据")
    logout.set_defaults(handler=cmd_logout)

    session = subparsers.add_parser("session", help="查看会话状态")
    add_common_options(session)
    session.set_defaults(handler=cmd_session)

    status = subparsers.add_parser("status", help="查看登录状态")
    add_common_options(status)
    status.set_defaults(handler=cmd_session)

    whoami = subparsers.add_parser("whoami", help="查看当前账号")
    add_common_options(whoami)
    whoami.set_defaults(handler=cmd_whoami)
