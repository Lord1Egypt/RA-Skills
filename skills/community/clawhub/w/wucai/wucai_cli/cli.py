#!/usr/bin/env python3
"""WuCai CLI — command-line interface for the WuCai (五彩) API."""

import argparse
import json
import os
import sys

try:
    from importlib.metadata import version
    __version__ = version("wucai-cli")
except Exception:
    __version__ = "dev"

try:
    from .api import call_wucai, fetch_content
except ImportError:  # 直接以脚本方式运行 (python3 wucai_cli/cli.py)
    from api import call_wucai, fetch_content


def format_output(data, fmt):
    if fmt == "pretty":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif fmt == "text":
        _print_text(data)
    else:
        print(json.dumps(data, ensure_ascii=False))
    if isinstance(data, dict) and data.get("code") != 1:
        sys.exit(1)


def _print_text(data):
    code = data.get("code")
    msg = data.get("message", "")
    if code != 1:
        print(f"Error (code={code}): {msg}")
        return
    inner = data.get("data", {})
    # Try common list keys in priority order
    items = inner.get("items") or inner.get("highlights") or inner.get("articles") or inner.get("entries")
    if isinstance(items, list):
        for item in items:
            _print_item(item)
    elif isinstance(inner, list):
        for item in inner:
            _print_item(item)
    elif isinstance(inner, dict):
        _print_item(inner)


def _print_item(item):
    parts = []
    for key in ("page_title", "content", "annotation", "note", "h_id", "note_idx"):
        val = item.get(key)
        if val:
            label = key.replace("_", " ").title()
            parts.append(f"{label}: {val}")
    print(" | ".join(parts))


def add_shared(parser):
    parser.add_argument("-o", "--output", choices=["json", "pretty", "text"], default="pretty", help="Output format (default: pretty)")


def add_range(parser):
    parser.add_argument("--range", default="today", help="Time range: today/yesterday/week/24h/48h/7d/YYYY-MM-DD/start:end")


def add_page(parser):
    parser.add_argument("--page-size", type=int, default=12, help="Page size (default: 12)")
    parser.add_argument("--cursor", default="", help="Cursor for pagination")


def cmd_list_highlights(args):
    result = call_wucai("list_highlights", {"range": args.range, "cursor": args.cursor, "page_size": args.page_size, "type": args.type})
    format_output(result, args.output)


def cmd_list_articles(args):
    result = call_wucai("list_articles", {
        "range": args.range, "status": args.status,
        "cursor": args.cursor, "page_size": args.page_size,
        "with_highlights": args.with_highlights,
    })
    format_output(result, args.output)


def cmd_list_diary(args):
    result = call_wucai("list_diary", {
        "range": args.range, "status": args.status,
        "cursor": args.cursor, "page_size": args.page_size,
        "with_highlights": args.with_highlights,
    })
    format_output(result, args.output)


def cmd_search_highlights(args):
    result = call_wucai("search_highlights", {"query": args.query, "cursor": args.cursor, "page_size": args.page_size})
    format_output(result, args.output)


def cmd_search_articles(args):
    result = call_wucai("search_articles", {"query": args.query, "cursor": args.cursor, "page_size": args.page_size})
    format_output(result, args.output)


def cmd_get_article(args):
    params = {}
    if args.url:
        params["url"] = args.url
    elif args.note_idx:
        params["note_idx"] = args.note_idx
    result = call_wucai("get_article_details", params)
    format_output(result, args.output)


def cmd_get_article_content(args):
    params = {}
    if args.url:
        params["url"] = args.url
    elif args.note_idx:
        params["note_idx"] = args.note_idx
    result = call_wucai("get_article_content", params)
    if args.fetch and result.get("code") == 1:
        inner = result.get("data") or {}
        if inner.get("parser_status") == "done" and inner.get("content_url"):
            fetched = fetch_content(inner["content_url"])
            if fetched.get("code") == 1:
                content = fetched["data"]["content"]
                if args.output == "text":
                    print(content)
                    return
                inner["content"] = content
            else:
                result = fetched
    format_output(result, args.output)


def cmd_append_diary(args):
    result = call_wucai("append_diary", {"content": args.content})
    format_output(result, args.output)


def cmd_set_status(args):
    result = call_wucai("set_article_status", {"note_idx": args.note_idx, "status": args.status})
    format_output(result, args.output)


def cmd_trash(args):
    result = call_wucai("trash_article", {"note_idx": args.note_idx})
    format_output(result, args.output)


def cmd_update_note(args):
    result = call_wucai("update_article_note", {"note_idx": args.note_idx, "note": args.note})
    format_output(result, args.output)


def main():
    parser = argparse.ArgumentParser(
        prog="wucai",
        description="WuCai (五彩) CLI — highlight, clipping, and diary tool",
    )
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command")

    # list-highlights
    p = sub.add_parser("list-highlights", help="List latest highlights")
    add_range(p)
    add_page(p)
    p.add_argument("--type", type=int, default=0, choices=[0, 1, 3], help="Filter type: 0=all (default), 1=article, 3=daily")
    add_shared(p)
    p.set_defaults(func=cmd_list_highlights)

    # list-articles
    p = sub.add_parser("list-articles", help="List articles")
    add_range(p)
    p.add_argument("--status", default="inbox", choices=["inbox", "later", "archive"], help="Article status")
    add_page(p)
    p.add_argument("--with-highlights", action="store_true", help="Include highlights inline")
    add_shared(p)
    p.set_defaults(func=cmd_list_articles)

    # list-diary
    p = sub.add_parser("list-diary", help="List diary entries")
    add_range(p)
    p.add_argument("--status", default="all", help="Diary status filter")
    add_page(p)
    p.add_argument("--with-highlights", action="store_true", help="Include diary body inline")
    add_shared(p)
    p.set_defaults(func=cmd_list_diary)

    # search-highlights
    p = sub.add_parser("search-highlights", help="Search highlight content")
    p.add_argument("--query", required=True, help="Search query")
    add_page(p)
    add_shared(p)
    p.set_defaults(func=cmd_search_highlights)

    # search-articles
    p = sub.add_parser("search-articles", help="Search article titles/notes")
    p.add_argument("--query", required=True, help="Search query")
    add_page(p)
    add_shared(p)
    p.set_defaults(func=cmd_search_articles)

    # get-article
    p = sub.add_parser("get-article", help="Get article details")
    p.add_argument("--url", help="Article URL")
    p.add_argument("--note-idx", help="Article note_idx ID")
    add_shared(p)
    p.set_defaults(func=cmd_get_article)

    # get-article-content
    p = sub.add_parser("get-article-content", help="Get article Markdown content (only for clipped articles)")
    p.add_argument("--url", help="Article URL")
    p.add_argument("--note-idx", help="Article note_idx ID")
    p.add_argument("--fetch", action="store_true", help="Fetch and include Markdown content when ready")
    add_shared(p)
    p.set_defaults(func=cmd_get_article_content)

    # append-diary
    p = sub.add_parser("append-diary", help="Append to today's diary")
    p.add_argument("--content", required=True, help="Diary content")
    add_shared(p)
    p.set_defaults(func=cmd_append_diary)

    # set-status
    p = sub.add_parser("set-status", help="Change article status")
    p.add_argument("--note-idx", required=True, help="Article note_idx ID")
    p.add_argument("--status", required=True, choices=["inbox", "later", "archive"], help="New status")
    add_shared(p)
    p.set_defaults(func=cmd_set_status)

    # trash
    p = sub.add_parser("trash", help="Move article to trash")
    p.add_argument("--note-idx", required=True, help="Article note_idx ID")
    add_shared(p)
    p.set_defaults(func=cmd_trash)

    # update-note
    p = sub.add_parser("update-note", help="Update article note/reflection")
    p.add_argument("--note-idx", required=True, help="Article note_idx ID")
    p.add_argument("--note", required=True, help="Note content")
    add_shared(p)
    p.set_defaults(func=cmd_update_note)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
