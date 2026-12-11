import json

from xhs_cli.main import main
from xhs_cli.output import Printer


def test_json_envelope(capsys):
    Printer(mode="json", envelope=True).output({"a": 1}, lambda _: None)
    assert json.loads(capsys.readouterr().out) == {
        "ok": True,
        "schema_version": "1",
        "data": {"a": 1},
    }


def test_yaml_output(capsys):
    Printer(mode="yaml").output({"a": 1}, lambda _: None)
    assert "a: 1" in capsys.readouterr().out


def test_envelope_error_has_code(capsys):
    Printer(mode="json", envelope=True).error(
        "expired", "not_authenticated"
    )
    payload = json.loads(capsys.readouterr().err)
    assert payload["ok"] is False
    assert payload["error"] == {
        "code": "not_authenticated",
        "message": "expired",
    }


def test_conflicting_output_modes_exit_2(capsys):
    assert main(["--json", "--yaml"]) == 2
    assert "只能选一个" in capsys.readouterr().err
