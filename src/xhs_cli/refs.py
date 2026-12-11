from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .session import default_session_path

CONFIG_DIR = default_session_path().parent


def _path(name: str) -> Path:
    return CONFIG_DIR / name


def _load(name: str) -> dict:
    path = _path(name)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _save(name: str, data: dict) -> None:
    path = _path(name)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp_path = path.with_suffix(".tmp")
    try:
        tmp_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.chmod(tmp_path, 0o600)
        os.replace(tmp_path, path)
        os.chmod(path, 0o600)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


def save_index(notes: list[dict], source: str = "pc_feed") -> None:
    entries = []
    for note in notes or []:
        if not isinstance(note, dict):
            continue
        card = note.get("note_card") or {}
        note_id = note.get("id") or note.get("note_id")
        if not note_id:
            continue
        entries.append(
            {
                "id": str(note_id),
                "xsec_token": str(note.get("xsec_token") or ""),
                "xsec_source": str(note.get("xsec_source") or source),
                "title": str(
                    note.get("display_title")
                    or note.get("title")
                    or card.get("display_title")
                    or card.get("title")
                    or ""
                ),
            }
        )
    _save(
        "index_cache.json",
        {
            "version": 1,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "items": entries[:100],
        },
    )


def load_index() -> list[dict]:
    items = _load("index_cache.json").get("items")
    return items if isinstance(items, list) else []


def remember_note(note_id: str, token: str, source: str = "") -> None:
    if not note_id or not token:
        return
    data = _load("note_context.json")
    notes = data.get("notes")
    notes = notes if isinstance(notes, dict) else {}
    notes[str(note_id)] = {
        "xsec_token": str(token),
        "xsec_source": str(source or "pc_feed"),
    }
    data["version"] = 1
    data["notes"] = notes
    _save("note_context.json", data)


def cached_note(note_id: str) -> dict | None:
    notes = _load("note_context.json").get("notes")
    if not isinstance(notes, dict):
        return None
    value = notes.get(str(note_id))
    return value if isinstance(value, dict) else None


def _url(note_id: str, token: str, source: str) -> str:
    if not token:
        return note_id
    query = f"?xsec_token={token}"
    if source:
        query += f"&xsec_source={source}"
    return f"https://www.xiaohongshu.com/explore/{note_id}{query}"


def resolve_note_ref(value: str) -> str:
    """Resolve a short index, bare note id, or URL into a usable reference."""
    text = str(value).strip()
    if text.startswith(("http://", "https://")):
        parsed = urlparse(text)
        note_id = parsed.path.rstrip("/").split("/")[-1]
        query = parse_qs(parsed.query)
        remember_note(
            note_id,
            query.get("xsec_token", [""])[0],
            query.get("xsec_source", [""])[0],
        )
        return text

    if text.isdigit() and len(text) <= 3:
        index = load_index()
        position = int(text)
        if 1 <= position <= len(index):
            entry = index[position - 1]
            return _url(
                str(entry.get("id") or ""),
                str(entry.get("xsec_token") or ""),
                str(entry.get("xsec_source") or ""),
            )

    cached = cached_note(text)
    if cached:
        return _url(
            text,
            str(cached.get("xsec_token") or ""),
            str(cached.get("xsec_source") or ""),
        )
    return text


def note_id_from_ref(value: str) -> str:
    resolved = resolve_note_ref(value)
    if resolved.startswith(("http://", "https://")):
        return urlparse(resolved).path.rstrip("/").split("/")[-1]
    return resolved
