#!/usr/bin/env python3
"""OpenDeer 公开 RSS 2.0 订阅源只读检索工具（零第三方依赖）。"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

# 允许访问的语种与订阅类型白名单，避免拼接出非预期域名或路径
ALLOWED_LANGS = ("en", "zh", "ja", "ru")
FEED_PATHS = {
    "picks": "/{lang}/feed.xml",
    "articles": "/{lang}/articles/feed.xml",
}
BASE_URL = "https://opendeer.net"
USER_AGENT = "OpenDeer-ClawHub-Skill/1.0 (+https://opendeer.net/en/)"
MAX_LIMIT = 50
SUMMARY_MAX_CHARS = 220

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def build_feed_url(lang: str, feed_type: str) -> str:
    """根据白名单语种与类型生成只读 RSS 地址。"""
    if lang not in ALLOWED_LANGS:
        raise ValueError(f"Unsupported language: {lang}")
    if feed_type not in FEED_PATHS:
        raise ValueError(f"Unsupported feed type: {feed_type}")
    return BASE_URL + FEED_PATHS[feed_type].format(lang=lang)


def clean_text(raw: str | None, max_chars: int = SUMMARY_MAX_CHARS) -> str:
    """移除 HTML 标签与多余空白，并按长度截断摘要。"""
    if not raw:
        return ""
    unescaped = html.unescape(raw)
    stripped = TAG_RE.sub(" ", unescaped)
    normalized = WS_RE.sub(" ", html.unescape(stripped)).strip()
    if max_chars > 0 and len(normalized) > max_chars:
        return normalized[: max_chars - 1].rstrip() + "…"
    return normalized


def fetch_feed_xml(url: str, timeout: int = 15) -> bytes:
    """拉取 OpenDeer 公开 RSS XML 内容。"""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_items(xml_bytes: bytes, query: str, limit: int) -> list[dict[str, Any]]:
    """解析 RSS <item> 节点，按关键词筛选并限制返回条数。"""
    root = ET.fromstring(xml_bytes)
    needle = query.strip().lower()
    items: list[dict[str, Any]] = []

    for node in root.findall("./channel/item"):
        title = clean_text(node.findtext("title"), max_chars=0)
        link = (node.findtext("link") or "").strip()
        pub_date = (node.findtext("pubDate") or "").strip()
        categories = [clean_text(c.text, max_chars=0) for c in node.findall("category") if c.text]
        summary = clean_text(node.findtext("description"), max_chars=SUMMARY_MAX_CHARS)

        if needle:
            haystack = " ".join([title, " ".join(categories), summary]).lower()
            if needle not in haystack:
                continue

        items.append(
            {
                "title": title,
                "url": link,
                "category": categories[0] if categories else "",
                "categories": categories,
                "published": pub_date,
                "summary": summary,
            }
        )
        if len(items) >= limit:
            break

    return items


def format_markdown(feed_url: str, lang: str, feed_type: str, query: str, items: list[dict[str, Any]]) -> str:
    """将条目格式化为简洁的 Markdown 列表。"""
    header = f"## OpenDeer {feed_type.title()} ({lang})"
    lines = [header, f"Source: {feed_url}"]
    if query:
        lines.append(f"Filter: `{query}`")
    lines.append("")

    if not items:
        lines.append("No matching entries found.")
        return "\n".join(lines)

    for idx, item in enumerate(items, start=1):
        meta_parts = [part for part in (item["category"], item["published"]) if part]
        meta = f" ({' · '.join(meta_parts)})" if meta_parts else ""
        lines.append(f"{idx}. [{item['title']}]({item['url']}){meta}")
        if item["summary"]:
            lines.append(f"   {item['summary']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch and filter public OpenDeer RSS 2.0 feeds (read-only)."
    )
    parser.add_argument(
        "--lang",
        choices=ALLOWED_LANGS,
        default="en",
        help="Feed language (default: en).",
    )
    parser.add_argument(
        "--type",
        dest="feed_type",
        choices=tuple(FEED_PATHS.keys()),
        default="picks",
        help="Feed type: picks or articles (default: picks).",
    )
    parser.add_argument(
        "--query",
        default="",
        help="Optional case-insensitive keyword filter.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help=f"Maximum items to return (1-{MAX_LIMIT}, default: 10).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output structured JSON instead of Markdown.",
    )
    args = parser.parse_args(argv)

    limit = max(1, min(MAX_LIMIT, args.limit))
    feed_url = build_feed_url(args.lang, args.feed_type)

    try:
        xml_bytes = fetch_feed_xml(feed_url)
        items = parse_items(xml_bytes, args.query, limit)
    except urllib.error.HTTPError as exc:
        print(f"Error: HTTP {exc.code} while fetching {feed_url}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Error: Network failure while fetching {feed_url}: {exc.reason}", file=sys.stderr)
        return 1
    except ET.ParseError as exc:
        print(f"Error: Invalid RSS XML from {feed_url}: {exc}", file=sys.stderr)
        return 1

    if args.json:
        payload = {
            "source": feed_url,
            "lang": args.lang,
            "type": args.feed_type,
            "query": args.query,
            "count": len(items),
            "items": items,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(feed_url, args.lang, args.feed_type, args.query, items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
