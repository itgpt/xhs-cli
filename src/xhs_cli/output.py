from __future__ import annotations

import json
import sys
import unicodedata
from typing import Any, Callable

import yaml


def _char_width(char: str) -> int:
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def display_width(text: str) -> int:
    return sum(_char_width(char) for char in str(text))


def truncate(text: str, max_width: int) -> str:
    text = str(text)
    if display_width(text) <= max_width:
        return text
    if max_width <= 0:
        return ""
    limit = max_width - 1
    kept: list[str] = []
    width = 0
    for char in text:
        char_width = _char_width(char)
        if width + char_width > limit:
            break
        kept.append(char)
        width += char_width
    return "".join(kept) + "…"


def render_table(headers: list[str], rows: list[list[str]]) -> str:
    columns = len(headers)
    normalized_rows = [
        [str(row[index]) if index < len(row) else "" for index in range(columns)]
        for row in rows
    ]
    widths = [display_width(header) for header in headers]
    for row in normalized_rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], display_width(cell))

    def render_row(cells: list[str]) -> str:
        padded = [
            cell + " " * (widths[index] - display_width(cell))
            for index, cell in enumerate(cells)
        ]
        return "  ".join(padded)

    lines = [render_row([str(header) for header in headers])]
    lines.extend(render_row(row) for row in normalized_rows)
    return "\n".join(lines)


class Printer:
    def __init__(
        self,
        mode: str = "human",
        quiet: bool = False,
        verbose: int = 0,
        envelope: bool = False,
    ):
        self.mode = mode
        self.quiet = quiet
        self.verbose = verbose
        self.envelope = envelope

    def _wrap(self, data: Any) -> Any:
        if not self.envelope:
            return data
        return {"ok": True, "schema_version": "1", "data": data}

    def _dump(self, data: Any) -> str:
        if self.mode == "yaml":
            return yaml.safe_dump(
                data,
                allow_unicode=True,
                sort_keys=False,
                default_flow_style=False,
            ).rstrip("\n")
        return json.dumps(data, ensure_ascii=False, indent=2)

    def output(self, data: Any, human: Callable[[Any], None]) -> None:
        if self.mode == "human":
            human(data)
        else:
            print(self._dump(self._wrap(data)))

    def info(self, text: str) -> None:
        if self.mode == "human":
            print(text)

    def stream(self, record: Any) -> None:
        if self.mode == "human":
            return
        if self.mode == "yaml":
            print(
                yaml.safe_dump(
                    record,
                    allow_unicode=True,
                    sort_keys=False,
                    default_flow_style=True,
                ).strip()
            )
            return
        print(json.dumps(record, ensure_ascii=False, separators=(",", ":")))

    def error(self, message: str, code: str = "api_error") -> None:
        if self.mode == "human":
            print(f"错误: {message}", file=sys.stderr)
            return
        if self.envelope:
            payload = {
                "ok": False,
                "schema_version": "1",
                "error": {"code": code, "message": message},
            }
        else:
            payload = {"success": False, "error": message}
        print(self._dump(payload), file=sys.stderr)
