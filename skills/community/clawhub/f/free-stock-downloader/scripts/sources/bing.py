"""Bing 图片 adapter — last-resort image fallback via the async HTML endpoint.

Bing returns per-result JSON fragments with `murl` (media url), `purl` (page)
and `t` (title).  No license data exists here, so mark it unknown.
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse

from .base import SourceError, http_text, result

NAME = "bing"
TYPES = ("image",)
DESCRIPTION = "Bing 图片搜索（兜底，无授权信息，商用前须核实版权）"

_M_RE = re.compile(r'm="(\{.*?\})"', re.S)
# "[1800+] Wallpapers..." style titles are aggregator junk, not usable assets.
_JUNK_TITLE_RE = re.compile(r"^\s*\[\s*\d+\+?\s*\]")


def available() -> bool:
    return True


def _parse_one(blob: str) -> dict | None:
    try:
        meta = json.loads(html.unescape(blob))
    except json.JSONDecodeError:
        return None
    murl = meta.get("murl") or ""
    if not murl.startswith("http"):
        return None
    return {
        "url": murl,
        "page": meta.get("purl") or "",
        "title": html.unescape(meta.get("t") or ""),
    }


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type != "image":
        return []
    count = min(35, max(10, limit * 4))
    url = (f"https://www.bing.com/images/async?q={urllib.parse.quote(keyword)}"
           f"&first=0&count={count}&adlt=off")
    page = http_text(url)
    out: list[dict] = []
    seen: set[str] = set()
    for blob in _M_RE.findall(page):
        parsed = _parse_one(blob)
        if not parsed or parsed["url"] in seen:
            continue
        if _JUNK_TITLE_RE.match(parsed["title"]):
            continue
        seen.add(parsed["url"])
        out.append(result(
            source=NAME,
            asset_type="image",
            url=parsed["url"],
            title=parsed["title"],
            page=parsed["page"],
            license="unknown（搜索引擎索引，请核实版权）",
        ))
        if len(out) >= limit:
            break
    return out


__all__ = ["NAME", "TYPES", "DESCRIPTION", "available", "search", "SourceError"]
