"""Pixabay adapter — official API for image/video, headless browser for music.

The public API covers images and videos only; audio lives behind the website
(Cloudflare).  Music therefore uses a two-step chain:

1. plain HTTP (`http_text`) — cheap, but usually gets a 403 challenge
2. headless Chromium — captures the page's `bootstrap/*.json`, which carries
   the track list (name / duration / author / href) and
   `https://cdn.pixabay.com/audio/…mp3` direct URLs

Set `FSD_DISABLE_BROWSER=1` (or pass `--no-browser`) to skip step 2.
"""

from __future__ import annotations

import os
import re
import time
import urllib.parse

from .base import BROWSER_UA, SourceError, http_json, http_text, result

NAME = "pixabay"
TYPES = ("image", "video", "music")
DESCRIPTION = ("Pixabay：图片/视频走官方 API（PIXABAY_API_KEY）；音乐无公开接口，"
               "用无头浏览器抓页面数据（--no-browser 可关闭）")
KEY_ENV = "PIXABAY_API_KEY"
UNAVAILABLE_HINT = ("音乐需要 Playwright（已用 --no-browser 关闭或未安装）；"
                    "图片/视频需要 PIXABAY_API_KEY")
UNAVAILABLE_HINTS = {
    "music": "音乐需要 Playwright（--no-browser 可关闭或未安装）",
    "image": "图片需要 PIXABAY_API_KEY（免费注册 https://pixabay.com/api/）",
    "video": "视频需要 PIXABAY_API_KEY（免费注册 https://pixabay.com/api/）",
}

_MUSIC_SEARCH = "https://pixabay.com/music/search/{q}/"
_AUDIO_MARK = "cdn.pixabay.com/audio/"
_LICENSE = "Pixabay Content License (免费商用，无需署名)"


def _key() -> str:
    return os.environ.get(KEY_ENV, "").strip()


def _browser_allowed() -> bool:
    return os.environ.get("FSD_DISABLE_BROWSER", "").lower() not in ("1", "true", "yes")


def _browser_ready() -> bool:
    if not _browser_allowed():
        return False
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        return False
    return True


def available() -> bool:
    return bool(_key()) or _browser_ready()


def available_for(asset_type: str) -> bool:
    """Music needs a browser; image/video need the API key."""
    return _browser_ready() if asset_type == "music" else bool(_key())


# ── Music: page data parsing ───────────────────────────────────────────────

def _walk_payload(data: dict) -> tuple[dict, list[dict]]:
    """Collect audio cards (by id) and the audio URL objects from page JSON."""
    cards: dict = {}
    audios: list[dict] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            if node.get("mediaType") == "audio" and isinstance(node.get("href"), str):
                cards.setdefault(node.get("id"), node)
            src = node.get("src")
            if isinstance(src, str) and _AUDIO_MARK in src:
                audios.append(node)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(data)
    return cards, audios


def _tracks_from_payload(data: dict, limit: int) -> list[dict]:
    cards, audios = _walk_payload(data)
    out: list[dict] = []
    seen: set[str] = set()
    for audio in audios:
        url = audio.get("src", "")
        if not url.startswith("https://") or url in seen:
            continue
        match = re.search(r"/music/(\d+)/waveform", str(audio.get("waveformUrl", "")))
        card = cards.get(int(match.group(1)), {}) if match else {}
        name = card.get("name") or card.get("title") or card.get("alt") or ""
        if not name:
            stem = str(audio.get("filename", "")).rsplit(".", 1)[0]
            name = re.sub(r"-\d+$", "", stem).replace("-", " ").strip()
        user = card.get("user") or {}
        page = "https://pixabay.com" + card["href"] if card.get("href") else ""
        seen.add(url)
        out.append(result(
            source=NAME,
            asset_type="music",
            url=url,
            title=name,
            page=page,
            author=user.get("username") or user.get("name") or "",
            license=_LICENSE,
            ext=".mp3",
        ))
        if len(out) >= limit:
            break
    return out


def _tracks_from_html(html: str, limit: int) -> list[dict]:
    """Fallback when Cloudflare lets plain HTTP through: URLs only, no metadata."""
    out: list[dict] = []
    seen: set[str] = set()
    for url in re.findall(r"https://cdn\.pixabay\.com/audio/[^\"'\s]+\.mp3", html):
        if url in seen:
            continue
        seen.add(url)
        name = url.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        out.append(result(source=NAME, asset_type="music", url=url, title=name,
                          page="", author="", license=_LICENSE, ext=".mp3"))
        if len(out) >= limit:
            break
    return out


def _bootstrap_via_browser(page_url: str) -> dict | None:
    """Open the page headless and capture its `bootstrap/*.json` payload."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SourceError("未安装 playwright，无法抓取 Pixabay 音乐页面") from exc

    holder: dict = {}

    def grab(response) -> None:
        if "/bootstrap/" in response.url and response.url.endswith(".json"):
            try:
                holder["data"] = response.json()
            except Exception:  # noqa: BLE001 - non-JSON body, ignore
                pass

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                context = browser.new_context(
                    user_agent=BROWSER_UA, locale="en-US",
                    viewport={"width": 1440, "height": 900})
                page = context.new_page()
                page.on("response", grab)
                page.goto(page_url, wait_until="domcontentloaded", timeout=45000)
                deadline = time.time() + 20
                while "data" not in holder and time.time() < deadline:
                    page.wait_for_timeout(400)
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001
        raise SourceError(f"Pixabay 页面渲染失败: {type(exc).__name__}: {exc}") from exc
    return holder.get("data")


def _search_music(keyword: str, limit: int) -> list[dict]:
    url = _MUSIC_SEARCH.format(q=urllib.parse.quote(keyword))
    try:
        html = http_text(url, timeout=20, retries=0)
        if _AUDIO_MARK in html:
            tracks = _tracks_from_html(html, limit)
            if tracks:
                return tracks
    except SourceError:
        pass  # Cloudflare 403 is the expected outcome here

    if not _browser_ready():
        raise SourceError("Cloudflare 拦截，且无头浏览器不可用"
                          "（未安装 playwright 或已 --no-browser）")
    data = _bootstrap_via_browser(url)
    if not data:
        raise SourceError("未能从页面数据中取得曲目（页面结构可能已变）")
    return _tracks_from_payload(data, limit)


# ── Image / video: official API ────────────────────────────────────────────

def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type not in TYPES:
        return []
    if asset_type == "music":
        return _search_music(keyword, limit)
    if not available_for(asset_type):
        return []

    key = _key()
    q = urllib.parse.quote(keyword)
    if asset_type == "image":
        url = (f"https://pixabay.com/api/?key={key}&q={q}&image_type=photo"
               f"&per_page={limit}&page=1")
    else:
        url = (f"https://pixabay.com/api/videos/?key={key}&q={q}"
               f"&per_page={limit}&page=1")

    data = http_json(url)
    out: list[dict] = []
    for hit in data.get("hits", []):
        if asset_type == "image":
            file_url = hit.get("largeImageURL") or hit.get("webformatURL", "")
            width, height = hit.get("imageWidth"), hit.get("imageHeight")
        else:
            videos = hit.get("videos", {})
            pick = videos.get("large") or videos.get("medium") or videos.get("small") or {}
            file_url = pick.get("url", "")
            width, height = pick.get("width"), pick.get("height")
        if not file_url:
            continue
        out.append(result(
            source=NAME,
            asset_type=asset_type,
            url=file_url,
            title=(hit.get("tags") or "").strip(),
            page=hit.get("pageURL", ""),
            author=hit.get("user", ""),
            license=_LICENSE,
            width=width,
            height=height,
        ))
        if len(out) >= limit:
            break
    return out


__all__ = ["NAME", "TYPES", "DESCRIPTION", "KEY_ENV", "UNAVAILABLE_HINT",
           "available", "available_for", "search", "SourceError"]
