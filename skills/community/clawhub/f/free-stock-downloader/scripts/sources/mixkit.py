"""Mixkit adapter — free stock music, direct MP3 on assets.mixkit.co.

The genre index pages expose `data-audio-player-preview-url-value` for the MP3
and `item-grid-card__title` for the track name; both lists appear in the same
order, so pairing by position is reliable enough for filenames.
"""

from __future__ import annotations

import re
import urllib.parse

from .base import SourceError, http_text, result

NAME = "mixkit"
TYPES = ("music",)
DESCRIPTION = "Mixkit 免费配乐（Mixkit License，可商用，无需署名）"

_GENRES = {
    "healing": "acoustic", "治愈": "acoustic", "放松": "acoustic", "平静": "acoustic",
    "acoustic": "acoustic", "吉他": "acoustic", "guitar": "acoustic", "民谣": "folk-pop",
    "folk": "folk-pop", "folk-pop": "folk-pop",
    "pop": "pop", "流行": "pop", "happy": "pop", "欢快": "pop", "开心": "pop", "upbeat": "pop",
    "jazz": "jazz", "爵士": "jazz",
    "ambient": "ambient", "氛围": "ambient", "环境": "ambient", "chill": "ambient",
    "calm": "ambient", "peaceful": "ambient", "relax": "ambient", "sad": "ambient",
    "cinematic": "cinematic", "影视": "cinematic", "纪录片": "cinematic",
    "lofi": "lofi", "lo-fi": "lofi",
    "romantic": "romantic", "浪漫": "romantic", "love": "romantic",
    "electronic": "electronic", "energetic": "electronic", "动感": "electronic", "活力": "electronic",
    "corporate": "corporate", "商务": "corporate",
    "rock": "rock", "摇滚": "rock",
    "hip-hop": "hip-hop", "hiphop": "hip-hop", "说唱": "hip-hop",
    "classical": "classical", "古典": "classical", "中国风": "world", "古风": "world",
    "world": "world", "holiday": "holiday", "节日": "holiday",
}

_GENRES_AVAILABLE = {
    "acoustic", "folk-pop", "pop", "jazz", "ambient", "cinematic", "lofi", "romantic",
    "electronic", "corporate", "rock", "hip-hop", "classical", "world", "holiday",
}

_MP3_RE = re.compile(r'data-audio-player-preview-url-value="(https://[^"]+\.mp3)"')
_TITLE_RE = re.compile(r'item-grid-card__title[^>]*>\s*([^<]{1,90}?)\s*<')


_DEFAULT_GENRE = "acoustic"
_TOKEN_RE = re.compile(r"[0-9a-zA-Z]{3,}")


def _genre_for(keyword: str) -> str:
    lowered = keyword.lower()
    for cn_or_en, genre in _GENRES.items():
        if cn_or_en in lowered:
            return genre if genre in _GENRES_AVAILABLE else _DEFAULT_GENRE
    # Old behaviour defaulted to acoustic; never return "no results" just
    # because the genre phrase is unknown.
    return _DEFAULT_GENRE


def _tokens(keyword: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(keyword)]


def available() -> bool:
    return True


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type != "music":
        return []
    genre = _genre_for(keyword)

    page_url = f"https://mixkit.co/free-stock-music/{genre}/"
    page = http_text(page_url)
    mp3s = _MP3_RE.findall(page)
    titles = _TITLE_RE.findall(page)

    out: list[dict] = []
    seen: set[str] = set()
    for index, mp3 in enumerate(mp3s):
        if mp3 in seen:
            continue
        seen.add(mp3)
        title = titles[index] if index < len(titles) else ""
        out.append(result(
            source=NAME,
            asset_type="music",
            url=mp3,
            title=title,
            page=page_url,
            author="Mixkit",
            license="Mixkit License (免费商用，无需署名)",
        ))

    # A genre page is a browse list, not a search result: keep only tracks
    # whose title matches a latin keyword token, but never empty the result.
    tokens = _tokens(keyword)
    if tokens:
        matched = [item for item in out
                   if any(t in item["title"].lower() for t in tokens)]
        if matched:
            out = matched
    return out[:limit]


__all__ = ["NAME", "TYPES", "DESCRIPTION", "available", "search", "SourceError"]
