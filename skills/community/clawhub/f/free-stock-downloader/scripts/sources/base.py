"""Shared helpers for free-stock source adapters.

Every adapter exposes:

    NAME        unique id, used in filenames and provenance
    TYPES       tuple of supported asset types: "image" / "video" / "music"
    search(keyword, limit, asset_type) -> list[dict]

A result dict always carries: source / type / url / title / page / author /
license, plus optional width / height / ext.  Keep this shape stable — the
main script and provenance writer depend on it.
"""

from __future__ import annotations

import gzip
import html
import json
import os
import re
import time
import urllib.error
import urllib.request

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# Wikimedia APIs reject generic browser UAs from scripts; they want a
# descriptive one with a contact-ish token. The old hardcoded
# "TRAE skill script" string was rejected in the review environment, so the
# default now carries a contact placeholder and is overridable via FSD_UA.
BOT_UA_DEFAULT = (
    "FreeStockDownloader/1.1 "
    "(+https://github.com/topics/free-stock; contact via FSD_CONTACT) "
    "python-urllib/3"
)
BOT_UA = BOT_UA_DEFAULT  # backward-compatible module attribute


def get_ua() -> str:
    """Effective API User-Agent, resolved at call time (not import time).

    FSD_UA overrides everything; otherwise FSD_CONTACT replaces the contact
    placeholder. Reading env per call matters: a reviewer can set these
    without reloading imported modules.
    """
    override = os.environ.get("FSD_UA", "").strip()
    if override:
        return override
    contact = os.environ.get("FSD_CONTACT", "").strip()
    if contact:
        return BOT_UA_DEFAULT.replace("contact via FSD_CONTACT", contact)
    return BOT_UA_DEFAULT


def _env_retries() -> int:
    raw = os.environ.get("FSD_RETRIES", "").strip()
    try:
        return max(0, min(10, int(raw)))
    except ValueError:
        return 1


def _retry_wait(exc, attempt: int) -> float:
    """Honour Retry-After; default 5s for 429 and 10s*n for 502/503."""
    value = (exc.headers or {}).get("Retry-After", "")
    if value and str(value).isdigit():
        return min(60, int(value))
    return 5 if exc.code == 429 else 10 * (attempt + 1)


class SourceError(Exception):
    """Raised when a source cannot be queried."""


def http_get(url: str, headers: dict | None = None, timeout: int = 25,
             retries: int | None = None) -> bytes:
    """GET with transient-retry. 429/502/503 back off per Retry-After;
    400/401/403/404 fail fast (retrying them never helps these endpoints).
    `retries` defaults to env FSD_RETRIES (fallback 1)."""
    if retries is None:
        retries = _env_retries()
    hdrs = {"User-Agent": BROWSER_UA, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    last_error = "unknown error"
    for attempt in range(retries + 1):
        wait = 1.5
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code} {exc.reason}"
            if exc.code in (429, 502, 503):
                # Transient throttling: back off and retry.
                wait = _retry_wait(exc, attempt)
            elif exc.code == 403:
                raise SourceError(
                    f"HTTP 403 被拒（源可能按 UA/IP 封锁，设 FSD_UA 带联系方式再试）<- {url}"
                ) from exc
            else:
                # Other 4xx (400/401/404...) never improve on retry.
                break
        except Exception as exc:  # noqa: BLE001 - network layer, report as text
            last_error = f"{type(exc).__name__}: {exc}"
        if attempt < retries:
            time.sleep(wait)
    raise SourceError(f"{last_error} <- {url}")


def http_json(url: str, headers: dict | None = None, timeout: int = 25,
              retries: int | None = None):
    return json.loads(http_get(url, headers, timeout, retries).decode("utf-8", "replace"))


def http_text(url: str, headers: dict | None = None, timeout: int = 25,
              retries: int | None = None) -> str:
    return http_get(url, headers, timeout, retries).decode("utf-8", "replace")


_TAG_RE = re.compile(r"<[^>]+>")


def strip_html(value: str, limit: int = 120) -> str:
    """Turn a metadata HTML fragment (Commons Artist field) into plain text."""
    if not value:
        return ""
    text = html.unescape(_TAG_RE.sub(" ", value))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


def has_cjk(text: str) -> bool:
    """True when the keyword carries Chinese characters."""
    return bool(_CJK_RE.search(text or ""))


_LATIN_TOKEN_RE = re.compile(r"[0-9a-zA-Z]{3,}")
_CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")


def keyword_tokens(keyword: str) -> tuple[list[str], list[str]]:
    """Split a keyword into latin words and CJK bigrams for relevance checks.

    Chinese has no word delimiters, so bigrams ("平天", "天湖") catch titles that
    the full phrase would miss.
    """
    latin = [t.lower() for t in _LATIN_TOKEN_RE.findall(keyword or "")]
    cjk: list[str] = []
    for run in _CJK_RUN_RE.findall(keyword or ""):
        cjk.extend(run[i:i + 2] for i in range(len(run) - 1))
    return latin, cjk


def is_relevant(title: str, tokens: tuple[list[str], list[str]]) -> bool:
    """Lexical relevance test for search-index sources (Bing / 360).

    Drops results whose title contains none of the keyword words/bigrams.
    Deliberately loose — it cannot judge meaning, only obvious misses.
    """
    latin, cjk = tokens
    if not latin and not cjk:
        return True
    text = (title or "").lower()
    if latin and any(token in text for token in latin):
        return True
    if cjk and any(token in text for token in cjk):
        return True
    return False


def result(source: str, asset_type: str, url: str, title: str = "",
           page: str = "", author: str = "", license: str = "",
           width: int | None = None, height: int | None = None,
           ext: str | None = None) -> dict:
    return {
        "source": source,
        "type": asset_type,
        "url": url,
        "title": title or "",
        "page": page or "",
        "author": author or "",
        "license": license or "unknown",
        "width": width,
        "height": height,
        "ext": ext,
    }
