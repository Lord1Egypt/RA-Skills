"""Wikimedia Commons adapter — license metadata comes back per file.

Two quirks handled here:

* Originals on `upload.wikimedia.org` hit a per-IP 429 under modest use, so
  images use the `1920px` thumbnail (served from `thumb.wikimedia.org`).
* Audio/video have no thumbnail; their `derivatives` (mp3 / 240p-720p webm) are
  cached transcodes that are *not* rate limited, so we download those instead
  of the multi-MB original.

Adapters may expose `resolve(item)`: it converts a page URL into a direct media
URL plus metadata. Commons implements it so a File page can be fed in directly.
"""

from __future__ import annotations

import os
import urllib.parse

from .base import SourceError, get_ua, has_cjk, http_json, result, strip_html

NAME = "commons"
TYPES = ("image", "video", "music")
DESCRIPTION = "Wikimedia Commons：CC0 / CC BY / CC BY-SA / 公有领域，许可与作者随文件返回"

_API = "https://commons.wikimedia.org/w/api.php"


def _api_urls() -> list[str]:
    """API endpoints to try, in order. An optional mirror is configured with
    FSD_COMMONS_MIRROR (a full api.php URL) for networks that block the
    Wikimedia host; no third-party domain is hardcoded."""
    urls = [_API]
    mirror = (os.environ.get("FSD_COMMONS_MIRROR") or "").strip()
    if mirror and mirror not in urls:
        urls.append(mirror.rstrip("/"))
    return urls


def _ua() -> str:
    return get_ua()


def _hint() -> str:
    return ("Commons 被拒：设置 FSD_UA 为带联系方式的标识，"
            "或在受限网络下设置 FSD_COMMONS_MIRROR 备用 API")
_FILETYPE = {"image": "bitmap", "video": "video", "music": "audio"}
_MIME_PREFIX = {"image": ("image/",), "video": ("video/",), "music": ("audio/", "application/ogg")}
_VIDEO_PREFERENCE = ("720p", "480p", "360p", "240p")
_THUMB_EXTS = (".jpg", ".jpeg", ".png", ".webp")
_PROPS = {
    "image": "&prop=imageinfo&iiprop=url%7Csize%7Cmime%7Cextmetadata&iiurlwidth=1920",
    "video": "&prop=videoinfo&viprop=url%7Csize%7Cmime%7Cextmetadata%7Cderivatives",
    "music": "&prop=videoinfo&viprop=url%7Csize%7Cmime%7Cextmetadata%7Cderivatives",
}


def _thumb_url(original: str) -> str | None:
    """Build a 1920px thumbnail URL from an original if the API returned none.

    thumb.wikimedia.org is not hit by the originals rate limit, while
    `.../commons/9/9d/Foo.jpg` → `.../commons/thumb/9/9d/Foo.jpg/1920px-Foo.jpg`.
    """
    path = urllib.parse.urlparse(original).path
    # API 返回的 URL 文件名通常已 percent-encoded（括号=%28/%29、空格=%20）。
    # 必须先解码一次再统一编码，否则会拼出 %2528/%2520 双重编码 → 缩略图 404。
    name = urllib.parse.unquote(path.rsplit("/", 1)[-1])
    if not name.lower().endswith(_THUMB_EXTS) or "/commons/" not in path:
        return None
    head, tail = path.split("/commons/", 1)
    directory, _, _ = tail.rpartition("/")
    # directory 段（如 9/9d）沿用原样，不再二次编码。
    quoted = urllib.parse.quote(name)
    return (f"https://thumb.wikimedia.org{head}/commons/thumb/{directory}/"
            f"{quoted}/1920px-{quoted}")


def _pick_derivative(derivatives: list[dict], asset_type: str) -> dict | None:
    if not derivatives:
        return None
    if asset_type == "music":
        for item in derivatives:
            key = f"{item.get('transcodekey', '')} {item.get('type', '')}".lower()
            if "mp3" in key or "ogg" in key:
                return item
        return derivatives[0]
    for wanted in _VIDEO_PREFERENCE:
        for item in derivatives:
            if wanted in str(item.get("transcodekey", "")).lower():
                return item
    return derivatives[-1]


def _page_to_result(title: str, info: dict, asset_type: str) -> dict | None:
    """Turn one API imageinfo/videoinfo block into a normalized result dict."""
    mime = info.get("mime", "")
    if not mime.startswith(_MIME_PREFIX[asset_type]) or not title:
        return None
    file_url, width, height, ext = info.get("url"), info.get("width"), info.get("height"), None
    if asset_type == "image":
        thumb = info.get("thumburl") or ""
        file_url = thumb if "/thumb/" in thumb else (_thumb_url(file_url or "") or file_url)
    else:
        derivative = _pick_derivative(info.get("derivatives") or [], asset_type)
        if derivative:
            file_url = derivative.get("src") or file_url
            width = derivative.get("width") or width
            height = derivative.get("height") or height
            suffix = urllib.parse.urlparse(file_url or "").path.rsplit(".", 1)[-1]
            ext = "." + suffix.lower() if suffix else None
    if not file_url:
        return None
    meta = info.get("extmetadata", {})
    author = meta.get("Artist", {}).get("value", "") or meta.get("Credit", {}).get("value", "")
    return result(
        source=NAME,
        asset_type=asset_type,
        url=file_url,
        title=title.replace("File:", "").rsplit(".", 1)[0],
        page="https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
        author=strip_html(author),
        license=(meta.get("LicenseShortName", {}).get("value") or "see file page"),
        width=width,
        height=height,
        ext=ext,
    )


def _api_json(query_string: str) -> dict:
    """GET a Commons API query, falling back to FSD_COMMONS_MIRROR if set.
    On total failure raise a SourceError carrying an actionable hint."""
    last: Exception | None = None
    for base in _api_urls():
        try:
            return http_json(f"{base}?{query_string}", headers={"User-Agent": _ua()})
        except SourceError as exc:
            last = exc
    raise SourceError(f"{_hint()}；{last}")


def _query(search_text: str, limit: int, asset_type: str) -> list[dict]:
    search = f"{search_text} filetype:{_FILETYPE[asset_type]}"
    query_string = (
        "action=query&format=json&generator=search"
        f"&gsrsearch={urllib.parse.quote(search)}&gsrnamespace=6"
        f"&gsrlimit={min(50, max(limit * 3, 10))}{_PROPS[asset_type]}"
    )
    data = _api_json(query_string)
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return []

    out: list[dict] = []
    for page in sorted(pages.values(), key=lambda p: p.get("index", 999)):
        info = (page.get("imageinfo") or page.get("videoinfo") or [{}])[0]
        entry = _page_to_result(page.get("title", ""), info, asset_type)
        if entry:
            out.append(entry)
        if len(out) >= limit:
            break
    return out


def _title_from_page(page_url: str) -> str:
    """`.../wiki/File%3AFoo.jpg` → `File:Foo.jpg`."""
    path = urllib.parse.urlparse(page_url or "").path
    if "/wiki/" not in path:
        return ""
    return urllib.parse.unquote(path.split("/wiki/", 1)[1])


def resolve(item: dict) -> dict | None:
    """Resolve a Commons File page into a direct media URL (thumbnail/derivative).

    Returns the fields to merge into the candidate, or None when the page has
    no usable media. Implements the optional adapter `resolve()` hook.
    """
    title = item.get("resolve_title") or _title_from_page(item.get("page", ""))
    if not title:
        return None
    if not title.lower().startswith("file:"):
        title = "File:" + title
    asset_type = item.get("type", "image")
    if asset_type not in TYPES:
        return None
    query_string = (f"action=query&format=json&titles={urllib.parse.quote(title)}"
                    f"{_PROPS[asset_type]}")
    data = _api_json(query_string)
    pages = (data.get("query") or {}).get("pages") or {}
    if not pages:
        return None
    page = next(iter(pages.values()))
    info = (page.get("imageinfo") or page.get("videoinfo") or [{}])[0]
    entry = _page_to_result(page.get("title", title), info, asset_type)
    if not entry:
        return None
    entry["needs_resolve"] = False
    return entry


def available() -> bool:
    return True


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type not in TYPES:
        return []
    hits = _query(keyword, min(limit, 50), asset_type)
    if hits:
        return hits
    # "池州平天湖 风景" is too specific for Commons search; retry on the
    # longest CJK token ("池州平天湖") before giving up.
    tokens = [t for t in keyword.split() if t]
    if has_cjk(keyword) and len(tokens) > 1:
        return _query(max(tokens, key=len), limit, asset_type)
    return hits


__all__ = ["NAME", "TYPES", "DESCRIPTION", "available", "search", "resolve", "SourceError"]
