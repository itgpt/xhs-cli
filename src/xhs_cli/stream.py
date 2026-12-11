from __future__ import annotations

import json
import time
from typing import Any

_ROOM_EVENT_NAMES = {
    "text": "弹幕",
    "praise": "点赞",
    "light": "点亮",
    "gift": "礼物",
    "come": "进场",
    "enter": "进场",
    "enter_room": "进场",
    "follow": "关注",
    "share": "分享",
    "viewer_heart": "心跳",
    "audience_num": "人气",
    "room_notify": "通知",
}

_ROOM_ENVELOPE_KEYS = {
    "type",
    "profile",
    "current_time",
    "room_id",
    "host_id",
    "source",
    "pre_source",
    "view_session_id",
}


def _shorten(value: Any, limit: int = 120) -> str:
    text = (
        value
        if isinstance(value, str)
        else json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)
    )
    return text if len(text) <= limit else text[:limit] + "…"


def _fmt_ts(ms: Any = None) -> str:
    try:
        seconds = int(ms) / 1000
    except (TypeError, ValueError):
        seconds = time.time()
    return time.strftime("%H:%M:%S", time.localtime(seconds))


def format_room_event(event: dict) -> str:
    payload = event.get("payload") or {}
    custom = payload.get("customData")
    custom = custom if isinstance(custom, dict) else {}
    event_type = str(event.get("event_type") or payload.get("command") or "?")
    action = _ROOM_EVENT_NAMES.get(event_type, event_type)
    profile = custom.get("profile") or {}
    who = profile.get("nickname") or profile.get("user_id") or "?"
    if event_type == "text":
        content = str(custom.get("desc", ""))
    elif event_type == "praise":
        content = f"x{(custom.get('praise_info') or {}).get('count', '?')}"
    else:
        rest = {
            key: value
            for key, value in custom.items()
            if key not in _ROOM_ENVELOPE_KEYS
        }
        content = _shorten(rest) if rest else ""
    when = _fmt_ts(payload.get("ts") or custom.get("current_time"))
    if content:
        return f"[{when}] {action} | {content} | {who}"
    return f"[{when}] {action} | {who}"


def _im_text(body: Any) -> tuple[str, str]:
    sender = str(body.get("sender") or "") if isinstance(body, dict) else ""
    content = body
    for _ in range(6):
        if isinstance(content, dict) and "content" in content:
            content = content["content"]
            continue
        if isinstance(content, str):
            try:
                parsed = json.loads(content)
            except (TypeError, json.JSONDecodeError):
                break
            if isinstance(parsed, (dict, list)):
                content = parsed
                continue
        break
    text = content if isinstance(content, str) else _shorten(content)
    return text, sender


def format_im_entry(entry: Any) -> list[str]:
    if not isinstance(entry, dict):
        return [f"[{_fmt_ts()}] 私信 | {_shorten(entry)}"]
    lines: list[str] = []
    if "chatMessage" in entry:
        message = entry["chatMessage"]
        body = message.get("payload_json", message.get("payload"))
        text, sender = _im_text(body)
        line = f"[{_fmt_ts(message.get('ts'))}] 私信 | {_shorten(text)}"
        if sender:
            line += f" | {sender}"
        lines.append(line)
    if "chatACK" in entry:
        ack = entry["chatACK"]
        note = (
            "成功"
            if ack.get("code") == 0
            else f"code={ack.get('code')} {ack.get('msg') or ''}".rstrip()
        )
        lines.append(
            f"[{_fmt_ts(ack.get('ts'))}] 私信回执 | {note} | mid={ack.get('mid')}"
        )
    if "decode_error" in entry:
        lines.append(
            f"[{_fmt_ts()}] 私信 | 解码失败: {entry['decode_error']} | "
            f"{_shorten(entry.get('envelope'))}"
        )
    return lines or [f"[{_fmt_ts()}] 私信 | {_shorten(entry)}"]


def format_frame(frame: Any) -> list[str]:
    lines: list[str] = []
    decoded = frame.get("decoded") if isinstance(frame, dict) else None
    decoded = decoded or {}
    for event in decoded.get("room") or []:
        lines.append(format_room_event(event))
    im = decoded.get("im")
    entries = im if isinstance(im, list) else [im] if isinstance(im, dict) else []
    for entry in entries:
        lines.extend(format_im_entry(entry))
    if lines:
        return lines
    if isinstance(frame, dict) and frame.get("t") == 2:
        ack = (frame.get("b") or {}).get("a") or {}
        note = (
            "成功"
            if ack.get("c") == 0
            else f"c={ack.get('c')} {ack.get('m') or ''}".rstrip()
        )
        return [f"[{_fmt_ts()}] 系统应答 | {note}"]
    return [f"[{_fmt_ts()}] 其他 | {_shorten(frame, 200)}"]
