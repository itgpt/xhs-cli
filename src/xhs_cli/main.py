from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from loguru import logger

from . import __version__
from .aliases import rewrite_aliases
from .args import build_proxies
from .errors import CliError
from .output import Printer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xhs-cli",
        description="Xiaohongshu command line tool built on Spider_XHS",
    )
    parser.add_argument("--json", action="store_true", default=False)
    parser.add_argument("--jsonl", action="store_true", default=False)
    parser.add_argument("--yaml", action="store_true", default=False)
    parser.add_argument("--envelope", action="store_true", default=False)
    parser.add_argument("--proxy", default=None)
    parser.add_argument("--delay", type=float, default=None)
    parser.add_argument("--session-file", default=None)
    parser.add_argument("-v", "--verbose", action="count", default=0)
    parser.add_argument("-q", "--quiet", action="store_true", default=False)
    parser.add_argument("--version", action="version", version=__version__)

    subparsers = parser.add_subparsers(dest="command")
    from .commands import register_all

    register_all(subparsers)
    return parser


def _configure_logging(verbose: int, quiet: bool) -> None:
    logger.remove()
    if quiet:
        return
    level = "DEBUG" if verbose >= 2 else "INFO" if verbose == 1 else "WARNING"
    logger.add(sys.stderr, level=level)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    raw_argv = sys.argv[1:] if argv is None else list(argv)
    try:
        args = parser.parse_args(rewrite_aliases(raw_argv))
    except SystemExit as exc:
        return int(exc.code or 0)

    selected = [
        name
        for name, enabled in (
            ("json", args.json),
            ("jsonl", args.jsonl),
            ("yaml", args.yaml),
        )
        if enabled
    ]
    mode = selected[0] if selected else "human"
    printer = Printer(
        mode=mode,
        quiet=args.quiet,
        verbose=args.verbose,
        envelope=args.envelope,
    )
    if len(selected) > 1:
        printer.error("--json、--jsonl、--yaml 只能选一个", "usage_error")
        return 2

    _configure_logging(args.verbose, args.quiet)

    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0

    client = None
    try:
        from .client import CliContext, XHSClient
        from .session import SessionStore

        store = SessionStore(Path(args.session_file) if args.session_file else None)
        proxies = build_proxies(args.proxy or os.getenv("XHS_PROXY"))
        delay = args.delay if args.delay is not None else float(
            os.getenv("XHS_REQUEST_DELAY") or 0.8
        )
        client = XHSClient(store, proxies, delay=delay)
        ctx = CliContext(printer=printer, client=client)
        return int(handler(args, ctx))
    except CliError as exc:
        printer.error(
            str(exc),
            getattr(exc, "code", "api_error"),
        )
        if getattr(exc, "exit_code", 1) == 3:
            printer.info("提示: 运行 xhs login 重新登录")
        return int(getattr(exc, "exit_code", 1))
    except KeyboardInterrupt:
        printer.error("已中断", "interrupted")
        return 130
    except Exception as exc:  # noqa: BLE001
        logger.opt(exception=True).debug("unexpected CLI error")
        printer.error(f"未预期错误: {exc}", "internal_error")
        return 1
    finally:
        if client is not None:
            client.close()
