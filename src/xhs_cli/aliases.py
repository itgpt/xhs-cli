from __future__ import annotations

ALIASES = {
    "read": ["note", "get"],
    "comments": ["note", "comments"],
    "sub-comments": ["note", "replies"],
    "like": ["note", "like"],
    "favorite": ["note", "favorite"],
    "unfavorite": ["note", "favorite", "--undo"],
    "comment": ["note", "comment"],
    "reply": ["note", "reply"],
    "delete-comment": ["note", "delete-comment"],
    "search-user": ["search", "users"],
    "user-posts": ["user", "notes"],
    "favorites": ["user", "collects"],
    "likes": ["user", "likes"],
    "follow": ["user", "follow"],
    "unfollow": ["user", "unfollow"],
    "hot": ["feed", "hot"],
    "topics": ["search", "topics"],
    "my-notes": ["creator", "posts"],
    "post": ["creator", "publish"],
    "delete": ["creator", "delete"],
    "unread": ["messages", "unread"],
    "notifications": ["messages", "notifications"],
}

VALUE_OPTIONS = {"--proxy", "--session-file"}


def rewrite_aliases(argv: list[str]) -> list[str]:
    """Translate reference-CLI flat commands into grouped subcommands."""
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in ALIASES:
            return argv[:index] + ALIASES[token] + argv[index + 1:]
        if token in VALUE_OPTIONS:
            index += 2
            continue
        if token.startswith("-"):
            index += 1
            continue
        break
    return argv
