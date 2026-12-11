import json

import xhs_cli
from xhs_cli.output import Printer, display_width, render_table, truncate


def test_version(capsys):
    from xhs_cli.main import main

    assert main(["--version"]) == 0
    assert xhs_cli.__version__ in capsys.readouterr().out


def test_json_error_envelope(capsys):
    Printer(mode="json").error("boom")
    assert json.loads(capsys.readouterr().err) == {"success": False, "error": "boom"}


def test_cjk_width_and_truncate():
    assert display_width("小红书abc") == 9
    assert truncate("小红书笔记", 6) == "小红…"


def test_render_table_aligns_display_width():
    table = render_table(["名称", "值"], [["小红书", "1"], ["ab", "22"]])
    widths = {display_width(line) for line in table.splitlines()}
    assert len(widths) == 1
