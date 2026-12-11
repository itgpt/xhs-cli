import stat

from xhs_cli import refs


def use_tmp(monkeypatch, tmp_path):
    monkeypatch.setattr(refs, "CONFIG_DIR", tmp_path)


def test_short_index_resolves_to_note_url(monkeypatch, tmp_path):
    use_tmp(monkeypatch, tmp_path)
    refs.save_index(
        [
            {"id": "n1", "xsec_token": "t1", "xsec_source": "pc_feed"},
            {"id": "n2"},
        ]
    )
    assert refs.resolve_note_ref("1") == (
        "https://www.xiaohongshu.com/explore/n1"
        "?xsec_token=t1&xsec_source=pc_feed"
    )
    assert refs.resolve_note_ref("2") == "n2"
    assert refs.resolve_note_ref("9") == "9"


def test_note_context_cache_and_url_capture(monkeypatch, tmp_path):
    use_tmp(monkeypatch, tmp_path)
    url = "https://www.xiaohongshu.com/explore/n3?xsec_token=t3&xsec_source=pc_user"
    assert refs.resolve_note_ref(url) == url
    assert refs.resolve_note_ref("n3") == url
    assert refs.note_id_from_ref("n3") == "n3"
    assert stat.S_IMODE((tmp_path / "note_context.json").stat().st_mode) == 0o600


def test_index_cache_is_0600(monkeypatch, tmp_path):
    use_tmp(monkeypatch, tmp_path)
    refs.save_index([{"id": "n1", "xsec_token": "t1"}])
    assert stat.S_IMODE((tmp_path / "index_cache.json").stat().st_mode) == 0o600
