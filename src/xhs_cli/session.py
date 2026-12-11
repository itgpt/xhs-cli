from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Optional

from .errors import SessionError


@dataclass
class PlatformCredential:
    cookies: str
    saved_at: str


@dataclass
class SessionData:
    cookies: str
    version: int = 1
    saved_at: str = ""
    login_source: str = ""
    user_id: str = ""
    cookie_source_url: str = ""
    host_cookies: dict = field(default_factory=dict)
    host_cookie_state: dict = field(default_factory=dict)
    local_storage: dict = field(default_factory=dict)
    session_storage: dict = field(default_factory=dict)
    pgy: Optional[PlatformCredential] = None
    qianfan: Optional[PlatformCredential] = None

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "saved_at": self.saved_at,
            "login_source": self.login_source,
            "cookies": self.cookies,
            "user_id": self.user_id,
            "cookie_source_url": self.cookie_source_url,
            "host_cookies": dict(self.host_cookies),
            "host_cookie_state": dict(self.host_cookie_state),
            "local_storage": dict(self.local_storage),
            "session_storage": dict(self.session_storage),
            "pgy": _credential_to_dict(self.pgy),
            "qianfan": _credential_to_dict(self.qianfan),
        }

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "SessionData":
        if not isinstance(raw, Mapping):
            raise SessionError("会话文件格式无效")
        cookies = raw.get("cookies")
        if not isinstance(cookies, str):
            raise SessionError("会话文件格式无效")
        try:
            return cls(
                cookies=cookies,
                version=int(raw.get("version", 1)),
                saved_at=str(raw.get("saved_at", "")),
                login_source=str(raw.get("login_source", "")),
                user_id=str(raw.get("user_id", "")),
                cookie_source_url=str(raw.get("cookie_source_url", "")),
                host_cookies=dict(raw.get("host_cookies") or {}),
                host_cookie_state=dict(raw.get("host_cookie_state") or {}),
                local_storage=dict(raw.get("local_storage") or {}),
                session_storage=dict(raw.get("session_storage") or {}),
                pgy=_credential_from_dict(raw.get("pgy")),
                qianfan=_credential_from_dict(raw.get("qianfan")),
            )
        except (TypeError, ValueError) as exc:
            raise SessionError("会话文件格式无效") from exc


def _credential_to_dict(credential: Optional[PlatformCredential]) -> Optional[dict]:
    if credential is None:
        return None
    return {"cookies": credential.cookies, "saved_at": credential.saved_at}


def _credential_from_dict(value: Any) -> Optional[PlatformCredential]:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ValueError("platform credential must be an object")
    cookies = value.get("cookies")
    if not isinstance(cookies, str):
        raise ValueError("platform credential cookies must be a string")
    return PlatformCredential(
        cookies=cookies,
        saved_at=str(value.get("saved_at", "")),
    )


def default_session_path() -> Path:
    explicit = os.getenv("XHS_SESSION_FILE")
    if explicit:
        return Path(explicit).expanduser()
    config_dir = os.getenv("XHS_CONFIG_DIR")
    if config_dir:
        return Path(config_dir).expanduser() / "session.json"
    if os.name == "nt":
        appdata = os.getenv("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "xhs" / "session.json"
    xdg = os.getenv("XDG_CONFIG_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "xhs" / "session.json"


class SessionStore:
    def __init__(self, path: Path | None = None):
        self.path = Path(path).expanduser() if path else default_session_path()

    def load(self) -> Optional[SessionData]:
        if not self.path.exists():
            return None
        if os.name != "nt":
            try:
                mode = self.path.stat().st_mode & 0o777
            except OSError as exc:
                raise SessionError(f"无法读取会话文件: {self.path}") from exc
            if mode & 0o077:
                raise SessionError(
                    f"会话文件权限过宽 ({oct(mode)}): {self.path}，"
                    f"请执行 chmod 600 {self.path}"
                )
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return SessionData.from_dict(raw)
        except SessionError as exc:
            raise SessionError(f"会话文件格式无效: {self.path}") from exc
        except PermissionError as exc:
            raise SessionError(
                f"无法读取会话文件（权限不足）: {self.path}"
            ) from exc
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise SessionError(f"会话文件格式无效: {self.path}") from exc

    def save(self, session: SessionData) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp_path = self.path.with_suffix(".tmp")
        try:
            tmp_path.write_text(
                json.dumps(session.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, self.path)
            os.chmod(self.path, 0o600)
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

    def clear_main(self) -> Optional[SessionData]:
        session = self.load()
        if session is None:
            return None
        session.cookies = ""
        session.user_id = ""
        session.login_source = ""
        session.host_cookies = {}
        session.host_cookie_state = {}
        session.local_storage = {}
        session.session_storage = {}
        if session.pgy is None and session.qianfan is None:
            self.delete_all()
            return None
        self.save(session)
        return session

    def clear_platform(self, name: str) -> Optional[SessionData]:
        if name not in ("pgy", "qianfan"):
            raise ValueError("name must be 'pgy' or 'qianfan'")
        session = self.load()
        if session is None:
            return None
        setattr(session, name, None)
        if not session.cookies and session.pgy is None and session.qianfan is None:
            self.delete_all()
            return None
        self.save(session)
        return session

    def delete_all(self) -> None:
        self.path.unlink(missing_ok=True)
