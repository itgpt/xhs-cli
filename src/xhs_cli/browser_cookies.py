from __future__ import annotations

from .errors import UsageError

BROWSERS = (
    "chrome",
    "chromium",
    "edge",
    "brave",
    "firefox",
    "safari",
    "opera",
    "vivaldi",
)


def read_browser_cookie(source: str | None = None) -> str:
    """Extract a complete XHS Cookie header from an installed browser."""
    try:
        import browser_cookie3
    except ImportError as exc:
        raise UsageError(
            "浏览器 Cookie 提取需要 browser-cookie3，请先安装该依赖"
        ) from exc

    names = [source] if source and source != "auto" else list(BROWSERS)
    for name in names:
        loader = getattr(browser_cookie3, name, None)
        if loader is None:
            continue
        try:
            jar = loader(domain_name="xiaohongshu.com")
        except Exception:  # noqa: BLE001
            continue
        values = {
            cookie.name: cookie.value
            for cookie in jar
            if cookie.name and cookie.value
        }
        if values.get("a1") and values.get("web_session"):
            return "; ".join(f"{key}={value}" for key, value in values.items())
    raise UsageError(
        "未从浏览器找到有效的小红书 Cookie，请确认已在浏览器登录"
    )
