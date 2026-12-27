"""Pexels adapter — official API only (the search page is Cloudflare-blocked)."""

from __future__ import annotations

import os
import urllib.parse

from .base import SourceError, http_json, result

NAME = "pexels"
TYPES = ("image", "video")
DESCRIPTION = "Pexels 官方 API（需 PEXELS_API_KEY，免费注册）"
KEY_ENV = "PEXELS_API_KEY"


def _key() -> str:
    return os.environ.get(KEY_ENV, "").strip()


def available() -> bool:
    return bool(_key())


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type not in TYPES or not available():
        return []
    key = _key()
    q = urllib.parse.quote(keyword)
    if asset_type == "image":
        url = f"https://api.pexels.com/v1/search?query={q}&per_page={limit}&page=1"
        kind, bucket = "photos", "image"
    else:
        url = f"https://api.pexels.com/v1/search/videos?query={q}&per_page={limit}&page=1"
        kind, bucket = "videos", "video"

    data = http_json(url, headers={"Authorization": key})
    out: list[dict] = []
    for item in data.get(kind, []):
        if bucket == "image":
            src = item.get("src", {})
            file_url = src.get("original") or src.get("large2x") or src.get("large")
            page = item.get("url", "")
        else:
            files = item.get("video_files", [])
            best = max(files, key=lambda v: v.get("width", 0)) if files else {}
            file_url = best.get("link", "")
            page = item.get("url", "")
        if not file_url:
            continue
        user = item.get("user") or {}
        out.append(result(
            source=NAME,
            asset_type=bucket,
            url=file_url,
            title=(item.get("alt") or "").strip(),
            page=page,
            author=user.get("name", ""),
            license="Pexels License (免费商用，无需署名)",
            width=item.get("width"),
            height=item.get("height"),
        ))
        if len(out) >= limit:
            break
    return out


__all__ = ["NAME", "TYPES", "DESCRIPTION", "KEY_ENV", "available", "search", "SourceError"]
