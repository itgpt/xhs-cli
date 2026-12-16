import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - Python 3.10
    import tomli as tomllib

from xhs_cli.main import main


def test_creator_impersonation_supported():
    from curl_cffi.requests.impersonate import BrowserType

    assert "chrome150" in {item.value for item in BrowserType}


def test_login_runtime_dependency_declared():
    root = Path(__file__).resolve().parents[1]
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    dependencies = [item.lower() for item in data["project"]["dependencies"]]
    assert any(item.startswith("cryptography") for item in dependencies)
    assert "cryptography" in (root / "requirements.txt").read_text(
        encoding="utf-8"
    ).lower()


def test_all_command_groups_registered(capsys):
    assert main(["--help"]) == 0
    out = capsys.readouterr().out
    for group in (
        "login",
        "note",
        "user",
        "search",
        "feed",
        "messages",
        "creator",
        "live",
        "im",
        "pgy",
        "qianfan",
    ):
        assert group in out


def test_json_flag_after_subcommand(capsys, tmp_path):
    # 无会话时 whoami 退出 3，且错误走 stderr
    code = main(
        ["whoami", "--json", "--session-file", str(tmp_path / "none.json")]
    )
    assert code == 3
    assert '"success": false' in capsys.readouterr().err
