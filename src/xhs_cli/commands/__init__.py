import importlib

COMMAND_MODULES: list[str] = [
    "xhs_cli.commands.auth",
    "xhs_cli.commands.note",
    "xhs_cli.commands.user",
    "xhs_cli.commands.search",
    "xhs_cli.commands.feed",
    "xhs_cli.commands.messages",
    "xhs_cli.commands.creator",
    "xhs_cli.commands.live",
    "xhs_cli.commands.im",
    "xhs_cli.commands.pgy",
    "xhs_cli.commands.qianfan",
]


def register_all(subparsers) -> None:
    for module_name in COMMAND_MODULES:
        importlib.import_module(module_name).register(subparsers)
