"""Freesound adapter — CC0 sound effects, no API key, no browser.

The search page embeds one `.bw-player` div per result with everything needed:

    data-sound-id / data-username / data-mp3 / data-title / data-duration

Previews (`-lq.mp3`, ~128 kbps) download without login, while the original WAV
requires an account.  Search is restricted to CC0 first; if that yields nothing
we retry unfiltered and read each sound page for its license.
"""

from __future__ import annotations

import html as html_mod
import re
import time
import urllib.parse

from .base import SourceError, http_text, result

NAME = "freesound"
TYPES = ("music",)
DESCRIPTION = "Freesound 音效（CC0 优先，无需 Key；预览 mp3，原创 WAV 需登录）"
KEY_ENV = ""

_SEARCH = "https://freesound.org/search/?q={q}"
_CC0_FILTER = '&f=license%3A%22Creative+Commons+0%22'
_CARD_RE = re.compile(r'<div\s+class="bw-player"[^>]*>')
_ATTR_RE = re.compile(r'data-([a-z0-9-]+)="([^"]*)"')
_CC_RE = re.compile(r"creativecommons\.org/(publicdomain/zero|licenses/[a-z-]+)/?([0-9.]*)")


def available() -> bool:
    return True


def _cc_name(path: str, version: str) -> str:
    if path == "publicdomain/zero":
        return "CC0 1.0（公有领域，可商用）"
    code = path.split("/", 1)[-1].upper()
    mapping = {"BY": "CC BY", "BY-SA": "CC BY-SA", "BY-NC": "CC BY-NC（禁止商用）",
               "BY-ND": "CC BY-ND（禁止演绎）", "BY-NC-SA": "CC BY-NC-SA（禁止商用）"}
    base = mapping.get(code, f"CC {code}")
    return f"{base} {version}".strip()


def _license_from_page(page_url: str) -> str:
    """Read the license off a sound page; never guess silently."""
    try:
        page = http_text(page_url, timeout=20, retries=0)
    except SourceError:
        return "unknown（未能读取许可，需核实）"
    match = _CC_RE.search(page)
    if not match:
        return "unknown（Freesound 未标注 CC 许可，需核实）"
    return _cc_name(match.group(1), match.group(2))


def _cards(page: str) -> list[dict]:
    out: list[dict] = []
    for tag in _CARD_RE.findall(page):
        attrs = dict(_ATTR_RE.findall(tag))
        if not attrs.get("mp3") or not attrs.get("sound-id"):
            continue
        out.append(attrs)
    return out


def _fetch(url: str, keyword: str, limit: int, license_text: str | None) -> list[dict]:
    page = http_text(url, timeout=30, retries=0)
    results: list[dict] = []
    for attrs in _cards(page)[:limit]:
        sid = attrs["sound-id"]
        username = attrs.get("username", "")
        page_url = (f"https://freesound.org/people/{urllib.parse.quote(username)}"
                    f"/sounds/{sid}/") if username else ""
        license_value = license_text
        if license_value is None:
            license_value = _license_from_page(page_url) if page_url else "unknown（需核实）"
            time.sleep(0.2)
        results.append(result(
            source=NAME,
            asset_type="music",
            url=attrs["mp3"],
            title=html_mod.unescape(attrs.get("title", "")),
            page=page_url,
            author=username,
            license=license_value,
            ext=".mp3",
        ))
    return results


def search(keyword: str, limit: int, asset_type: str) -> list[dict]:
    if asset_type != "music":
        return []
    query = urllib.parse.quote(keyword)
    url = _SEARCH.format(q=query)
    hits = _fetch(url + _CC0_FILTER, keyword, limit, "CC0 1.0（公有领域，可商用）")
    if hits:
        return hits
    # Broader pass: license is read per sound page, so NC/ND results are
    # labelled instead of silently looking commercial-safe.
    return _fetch(url, keyword, limit, None)


__all__ = ["NAME", "TYPES", "DESCRIPTION", "KEY_ENV",
           "available", "search", "SourceError"]
