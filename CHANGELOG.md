# Changelog

All notable changes to this project are documented here.

## 0.1.0 - 2026-12-11

Initial standalone release.

- CLI package `xhs_cli`, commands `xhs-cli` and `xhs`.
- Authentication: QR, phone, cookie, browser cookie extraction.
- Session persistence at `~/.config/xhs/session.json` (0600).
- Reading: notes, comments, replies, users, feeds, topics, hot categories.
- Interactions: like/unlike, favorite/unfavorite, comment, reply, delete comment,
  follow/unfollow.
- Creator: image/video publish, topics/locations, posted notes, experimental delete.
- Notifications, live room events, private messages.
- Pgy KOL data and Qianfan distributor data.
- Media download, short-index navigation, `xsec_token` cache.
- `--json`, `--yaml`, `--jsonl`, `--envelope`, structured exit codes.
- Request jitter (`--delay`) and reduced auth bootstrap requests.
- dsh skill installer and `SKILL.md`.
