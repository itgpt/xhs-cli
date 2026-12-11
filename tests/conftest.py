import pytest

from xhs_cli import refs


@pytest.fixture(autouse=True)
def _isolate_cli_caches(tmp_path, monkeypatch):
    monkeypatch.setattr(refs, "CONFIG_DIR", tmp_path / "xhs-config")
