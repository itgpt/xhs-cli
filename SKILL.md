---
name: xhs-cli
description: Use the `xhs-cli` command for Xiaohongshu (小红书 / XHS / RedNote) reading, searching, interactions, publishing, live/IM, and KOL data. Invoke whenever the user asks for Xiaohongshu operations, mentions 小红书/XHS/RedNote, or wants to use the `xhs-cli` command.
whenToUse: 小红书 / XHS / RedNote 的搜索、阅读、评论、点赞、收藏、关注、发布、直播、私信、蒲公英/千帆数据，或用户提到 `xhs-cli` 命令时。
---

# xhs-cli

Binary: `xhs-cli` (compatibility alias: `xhs`)

## CLI location

- Installed on this machine: `/home/hyh/.local/bin/xhs-cli`
- Check first:

```bash
command -v xhs-cli && xhs-cli --version
# Fallback:
"$HOME/.local/bin/xhs-cli" --version
```

- If missing, install from this project:

```bash
pipx install /home/hyh/code/xhs-cli
```

- If this skill ships `scripts/xhs-cli`, use it as a fallback when PATH lacks the
  binary. Do not reinstall/upgrade without the user's request.

## Authentication

```bash
xhs-cli login                    # QR code in terminal
xhs-cli login --phone            # SMS
xhs-cli login --browser chrome   # extract from installed browser
xhs-cli login --cookie '...'     # paste a complete Cookie header
xhs-cli login --cookie-file cookie.txt
xhs-cli status                   # same as xhs-cli session
xhs-cli whoami
xhs-cli logout [--all]
```

Session file: `~/.config/xhs/session.json` (0600). Never print its contents.

## Reading

```bash
xhs-cli note get <id|url|index> [--download]
xhs-cli note comments <id|url|index> [--limit N|--all] [--replies|--no-replies]
xhs-cli note replies <note> <comment_id>
xhs-cli search notes "关键词" [--sort latest] [--type video] [--page N]
xhs-cli search users "关键词"
xhs-cli search topics "关键词"
xhs-cli user info <user_id|url>
xhs-cli user notes|likes|collects [user] [--limit N|--all|--cursor C] [--download]
xhs-cli feed recommend [--category ID] [--limit N]
xhs-cli feed hot -c food
xhs-cli feed channels
```

Short index: after a list command (`search notes`, `feed recommend`, `feed hot`,
`user notes`, `creator posts`), `xhs-cli read 1`, `comments 1`, `like 1` refer
to the first note in that list.

## Interactions (write)

```bash
xhs-cli note like <id|url|index> [--undo]
xhs-cli note favorite <id|url|index> [--undo]
xhs-cli note comment <id|url|index> -c "内容"
xhs-cli note reply <id|url|index> --comment-id ID -c "内容"
xhs-cli note delete-comment <note> <comment_id> [--dry-run] [-y]
xhs-cli user follow <user_id>
xhs-cli user unfollow <user_id>
```

Write commands affect the real account. Confirm the target with the user before
running them; never run them in bulk or in parallel.

## Creator

```bash
xhs-cli creator posts [--page N|--all]
xhs-cli creator publish --title "..." --desc "..." --images a.jpg b.jpg
xhs-cli creator publish --video v.mp4 --title "..." --desc "..."
xhs-cli creator delete <note_id> [--dry-run] [-y]
xhs-cli creator topics "关键词"
xhs-cli creator locations "地点"
```

`creator delete` uses an experimental public endpoint; always run with
`--dry-run` first and require explicit user confirmation before `--yes`.

## Messages, live, IM

```bash
xhs-cli messages unread
xhs-cli messages mentions|likes|follows [--limit N|--all]
xhs-cli live listen <room_id>
xhs-cli im send <user_id> "消息"
xhs-cli im chats --limit 20
```

## KOL data

```bash
xhs-cli pgy login --cookie-file pgy.txt
xhs-cli pgy users --choice '1(1,3)-2' --num 20
xhs-cli qianfan login --cookie-file qianfan.txt
xhs-cli qianfan users --choice '1-2' --num 20
```

## Output and exit codes

- Human output by default.
- `--json`, `--yaml`, `--jsonl` (streams), `--envelope` (`ok/schema_version/data/error`).
- Exit codes: `0` success, `1` API/runtime, `2` usage, `3` auth/session, `130` interrupt.
- `--delay SECONDS` / `XHS_REQUEST_DELAY` adds Gaussian request jitter (default 0.8s).
- `--proxy` applies to auth and business APIs; media downloads and WebSockets are not proxied.

## Reference-compatible aliases

`read`, `comments`, `sub-comments`, `like`, `favorite`, `unfavorite`, `comment`,
`reply`, `delete-comment`, `search-user`, `user-posts`, `favorites`, `likes`,
`follow`, `unfollow`, `hot`, `topics`, `my-notes`, `post`, `delete`, `unread`,
`notifications`, `status`.

## Agent rules

1. Run `xhs-cli status` before authenticated commands; if it exits 3, ask the user to log in.
2. Treat the session file and cookies as secrets; never echo them.
3. Do not parallelize requests; use `--delay` for bulk work. Default delay is 0.8s.
4. Confirm before any write/delete action; prefer `--dry-run` for destructive commands.
5. If the API reports captcha/verification, ask the user to finish it in a browser, then retry.
6. If the user says 小红书 detected “账号存在风险/账号异常”: stop all commands, ask them
   to complete verification in the official app, cool down 24–72 hours, and do not
   retry login or switch proxies/IPs. Resume with low-frequency read-only commands
   (`xhs-cli --delay 2 whoami`) only after the official prompt is gone.
7. Before a batch job, ask how many notes/pages and use `--delay 1.5` or higher;
   never run bulk write actions.
