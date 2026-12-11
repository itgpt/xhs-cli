from xhs_cli.aliases import rewrite_aliases


def test_aliases_rewrite_flat_commands():
    assert rewrite_aliases(["read", "1"]) == ["note", "get", "1"]
    assert rewrite_aliases(["comments", "1", "--all"]) == [
        "note",
        "comments",
        "1",
        "--all",
    ]
    assert rewrite_aliases(["like", "1", "--undo"]) == [
        "note",
        "like",
        "1",
        "--undo",
    ]
    assert rewrite_aliases(["unfavorite", "1"]) == [
        "note",
        "favorite",
        "--undo",
        "1",
    ]
    assert rewrite_aliases(["search-user", "x"]) == ["search", "users", "x"]
    assert rewrite_aliases(["my-notes", "--page", "0"]) == [
        "creator",
        "posts",
        "--page",
        "0",
    ]
    assert rewrite_aliases(["delete", "n1", "-y"]) == [
        "creator",
        "delete",
        "n1",
        "-y",
    ]


def test_aliases_respect_global_options_and_unknown_commands():
    assert rewrite_aliases(["--json", "like", "1"]) == [
        "--json",
        "note",
        "like",
        "1",
    ]
    assert rewrite_aliases(["--session-file", "x", "comments", "1"]) == [
        "--session-file",
        "x",
        "note",
        "comments",
        "1",
    ]
    assert rewrite_aliases(["note", "get", "1"]) == ["note", "get", "1"]
