from __future__ import annotations

import os
import random
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
from loguru import logger

from apis.xhs_creator_apis import XHS_Creator_Apis
from apis.xhs_live import XHSLiveAPI
from apis.xhs_pc_apis import XHS_Apis
from xhs_utils.data_util import download_note, handle_note_info
from xhs_utils.xhs_auth import XHSUnifiedAuth
from xhs_utils.xhs_pc import XHSPcAuth

from .errors import ApiError, AuthError
from .output import Printer
from .session import SessionData, SessionStore

T = TypeVar("T")


@dataclass
class DownloadResult:
    url: str
    path: Optional[Path] = None
    error: Optional[str] = None


def unwrap_data(data: Any) -> Any:
    """Return ``res_json['data']`` when present, otherwise the input."""
    if isinstance(data, dict):
        payload = data.get("data")
        if isinstance(payload, (dict, list)):
            return payload
    return data


def raise_for_download_errors(results: list[DownloadResult]) -> None:
    failures = [result for result in results if result.error]
    if not failures:
        return
    detail = "; ".join(f"{result.url}: {result.error}" for result in failures)
    raise ApiError(f"{len(failures)} 个下载失败: {detail}")


@dataclass
class CliContext:
    printer: Printer
    client: "XHSClient"


class XHSClient:
    def __init__(
        self,
        store: SessionStore,
        proxies: dict | None = None,
        delay: float = 0.0,
    ):
        self.store = store
        self.proxies = proxies
        self.delay = max(0.0, float(delay or 0.0))
        self._auth: Optional[XHSUnifiedAuth] = None
        self._pc: Optional[XHS_Apis] = None
        self._creator: Optional[XHS_Creator_Apis] = None
        self._live: Optional[XHSLiveAPI] = None

    @property
    def auth(self) -> XHSUnifiedAuth:
        if self._auth is None:
            self._auth = self._load_auth()
        return self._auth

    def _load_auth(self) -> XHSUnifiedAuth:
        session = self.store.load()
        if session is not None and session.saved_at:
            try:
                saved = datetime.fromisoformat(session.saved_at)
                if saved.tzinfo is None:
                    saved = saved.replace(tzinfo=timezone.utc)
                if (datetime.now(timezone.utc) - saved).days >= 7:
                    logger.warning(
                        "会话已保存超过 7 天，若请求失败请重新运行: xhs login"
                    )
            except ValueError:
                pass
        if session is not None and session.cookies:
            try:
                pc = XHSPcAuth.from_cookie(
                    session.cookies,
                    bootstrap=not bool(session.user_id),
                    user_id=session.user_id,
                    proxies=self.proxies,
                    host_cookies=session.host_cookies,
                    host_cookie_state=session.host_cookie_state,
                    cookie_source_url=session.cookie_source_url,
                    local_storage=session.local_storage,
                    session_storage=session.session_storage,
                )
            except (ValueError, RuntimeError) as exc:
                raise AuthError("会话已失效，请重新运行: xhs login") from exc
        else:
            load_dotenv()
            cookie = os.getenv("COOKIES")
            if not cookie:
                raise AuthError("未登录，请先运行: xhs login")
            try:
                pc = XHSPcAuth.from_cookie(cookie, proxies=self.proxies)
            except (ValueError, RuntimeError) as exc:
                raise AuthError("Cookie 登录失败，请检查 COOKIES 或运行: xhs login") from exc

        auth = XHSUnifiedAuth(pc_auth=pc)
        auth._creator_proxies = self.proxies
        return auth

    @property
    def pc(self) -> XHS_Apis:
        if self._pc is None:
            try:
                api = XHS_Apis(self.auth.pc)
                if not self.auth.pc.user_id:
                    api.bootstrap()
                self._pc = api
            except RuntimeError as exc:
                raise AuthError("PC 登录态无效，请重新运行: xhs login") from exc
        return self._pc

    @property
    def creator(self) -> XHS_Creator_Apis:
        if self._creator is None:
            try:
                self._creator = XHS_Creator_Apis(self.auth.creator).bootstrap()
            except RuntimeError as exc:
                raise AuthError("Creator 登录态无效，请重新运行: xhs login") from exc
        return self._creator

    @property
    def live(self) -> XHSLiveAPI:
        if self._live is None:
            self._live = XHSLiveAPI(self.auth.pc)
        return self._live

    def call(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        if self.delay > 0:
            time.sleep(
                max(0.0, random.gauss(self.delay, self.delay * 0.2))
            )
        result = fn(*args, **kwargs)
        if (
            isinstance(result, tuple)
            and len(result) == 3
            and isinstance(result[0], bool)
        ):
            success, message, data = result
            if not success:
                text = str(message or "")
                if any(
                    marker in text.lower()
                    for marker in ("登录", "login", "未登录", "session")
                ):
                    raise AuthError("会话已失效，请重新运行: xhs login")
                raise ApiError(text or "API 调用失败")
            return data
        if isinstance(result, dict):
            if result.get("success") is False:
                raise ApiError(
                    str(
                        result.get("msg")
                        or result.get("message")
                        or "API 调用失败"
                    )
                )
            code = result.get("code")
            if code not in (None, 0, 200) and "data" not in result:
                raise ApiError(
                    str(
                        result.get("msg")
                        or result.get("message")
                        or f"API 错误码: {code}"
                    )
                )
        return result

    @staticmethod
    def inner(data: Any) -> Any:
        return unwrap_data(data)

    @staticmethod
    def normalize_note_url(value: str) -> str:
        text = str(value).strip()
        if text.startswith(("http://", "https://")):
            return text
        return f"https://www.xiaohongshu.com/explore/{text}"

    @staticmethod
    def parse_note_url(url: str) -> tuple[str, str]:
        parsed = urlparse(url)
        note_id = parsed.path.rstrip("/").split("/")[-1]
        query = parse_qs(parsed.query)
        return note_id, query.get("xsec_token", [""])[0]

    @staticmethod
    def parse_user_url(url: str) -> tuple[str, str, str]:
        parsed = urlparse(url)
        user_id = parsed.path.rstrip("/").split("/")[-1]
        query = parse_qs(parsed.query)
        token = query.get("xsec_token", [""])[0]
        source = query.get("xsec_source", ["pc_search"])[0] or "pc_search"
        return user_id, token, source

    def paginate(
        self,
        fetch_page: Callable[[str], tuple[list[T], Optional[str]]],
        limit: Optional[int],
    ) -> list[T]:
        if limit is not None and limit <= 0:
            return []
        collected: list[T] = []
        cursor = ""
        pages = 0
        while pages < 1000:
            items, next_cursor = fetch_page(cursor)
            page_items = list(items or [])
            if limit is not None:
                remaining = limit - len(collected)
                if remaining <= 0:
                    break
                collected.extend(page_items[:remaining])
                if len(collected) >= limit:
                    break
            else:
                collected.extend(page_items)
            pages += 1
            if not next_cursor:
                break
            cursor = next_cursor
        return collected

    def download_notes(
        self,
        note_urls: list[str],
        dest: Path,
        choice: str,
    ) -> list[DownloadResult]:
        download_choice = {
            "all": "all",
            "image": "media-image",
            "video": "media-video",
        }.get(choice, "all")
        results: list[DownloadResult] = []
        for url in note_urls:
            try:
                response = self.call(self.pc.get_note_info, url)
                items = ((response or {}).get("data") or {}).get("items") or []
                if not items:
                    raise ApiError("笔记不存在或接口未返回 items")
                item = dict(items[0])
                item["url"] = url
                note_info = handle_note_info(item)
                path = Path(download_note(note_info, str(dest), download_choice))
                results.append(DownloadResult(url=url, path=path))
            except Exception as exc:  # noqa: BLE001
                results.append(DownloadResult(url=url, error=str(exc)))
        return results

    def save_login(
        self,
        auth: XHSUnifiedAuth,
        login_source: str,
    ) -> SessionData:
        pc = auth.pc
        existing = self.store.load()
        session = SessionData(
            cookies=pc.cookies,
            saved_at=datetime.now(timezone.utc).isoformat(),
            login_source=login_source,
            user_id=getattr(pc, "user_id", "") or "",
            cookie_source_url=getattr(pc, "cookie_source_url", "") or "",
            host_cookies=dict(pc.host_cookies_snapshot()),
            host_cookie_state=pc.export_host_cookie_state(),
            local_storage=dict(pc.local_storage),
            session_storage=dict(pc.session_storage),
            pgy=existing.pgy if existing else None,
            qianfan=existing.qianfan if existing else None,
        )
        self.store.save(session)
        return session

    def pgy_cookies(self) -> str:
        session = self.store.load()
        return session.pgy.cookies if session and session.pgy else ""

    def qianfan_cookies(self) -> str:
        session = self.store.load()
        return session.qianfan.cookies if session and session.qianfan else ""

    def close(self) -> None:
        if self._auth is not None:
            try:
                self._auth.close()
            except Exception:  # noqa: BLE001
                pass
