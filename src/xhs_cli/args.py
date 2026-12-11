import argparse


def add_common_options(parser: argparse.ArgumentParser) -> None:
    group = parser.add_argument_group("global options")
    mode = group.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    mode.add_argument("--jsonl", action="store_true", default=argparse.SUPPRESS)
    mode.add_argument("--yaml", action="store_true", default=argparse.SUPPRESS)
    group.add_argument("--envelope", action="store_true", default=argparse.SUPPRESS)
    group.add_argument("--proxy", default=argparse.SUPPRESS)
    group.add_argument("--delay", type=float, default=argparse.SUPPRESS)
    group.add_argument("--session-file", default=argparse.SUPPRESS)
    group.add_argument("-v", "--verbose", action="count", default=argparse.SUPPRESS)
    group.add_argument("-q", "--quiet", action="store_true", default=argparse.SUPPRESS)


def build_proxies(proxy: str | None) -> dict | None:
    if not proxy:
        return None
    return {"http": proxy, "https": proxy}
