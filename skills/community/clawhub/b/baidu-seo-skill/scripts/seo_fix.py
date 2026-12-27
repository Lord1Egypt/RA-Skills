#!/usr/bin/env python3
"""给 HTML 补齐收录必需的 head 标签（title / description / dateUpdate / canonical /
viewport / robots / lang / JSON-LD），只插入缺失项，默认先备份再落盘。

为什么需要它：`check` 只告诉你「缺什么」，普通人并不知道 meta 该怎么写、插在哪。
这个脚本把「诊断 → 修复」之间的手工活干掉，跑完再 `check` 一次即可清零。

用法：
    # 预览（不写文件）
    python scripts/seo_fix.py app/index.html --url https://your.site/app.html \
        --title "房贷计算器" --description "在线计算月供" --dry-run

    # 落盘（自动生成 index.html.bak）
    python scripts/seo_fix.py app/index.html --url https://your.site/app.html \
        --title "房贷计算器" --description "在线计算月供"

    # 只要 viewport/lang，不要 JSON-LD
    python scripts/seo_fix.py app/index.html --url https://your.site/app.html --no-jsonld

退出码：0 已处理（含「无需修改」）；1 无法处理；2 参数错误。
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import html as htmllib
import json
import re
import shutil
import sys
from pathlib import Path

JSONLD_TYPES = {
    "webapplication": "WebApplication",
    "softwareapplication": "SoftwareApplication",
    "webpage": "WebPage",
}


def read_html(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    for enc in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8"


def attr(value: str) -> str:
    return htmllib.escape(value, quote=True)


def build_tags(args: argparse.Namespace, src: str) -> tuple[list[str], list[str]]:
    """返回 (要插入的 head 标签, 需要人工确认的提示)。"""
    tags: list[str] = []
    notes: list[str] = []
    low = src.lower()

    # 1. charset + viewport
    if not re.search(r"<meta[^>]+charset", low):
        tags.append('<meta charset="utf-8">')
    if "name=\"viewport\"" not in low and "name='viewport'" not in low:
        tags.append('<meta name="viewport" content="width=device-width, initial-scale=1">')

    # 2. title
    has_title = bool(re.search(r"<title[^>]*>\s*\S", low))
    if args.title:
        if has_title and not args.force:
            notes.append("已存在非空 <title>，未覆盖（要覆盖加 --force）")
        elif has_title and args.force:
            tags.append(f"__REPLACE_TITLE__{args.title}")
        else:
            tags.append(f"<title>{htmllib.escape(args.title)}</title>")
    elif not has_title:
        notes.append("缺少 <title>：请用 --title 提供一句页面主旨（≤32 个汉字）")

    # 3. description
    if "name=\"description\"" not in low and "name='description'" not in low:
        if args.description:
            tags.append(f'<meta name="description" content="{attr(args.description)}">')
        else:
            notes.append("缺少 description：请用 --description 提供一句话简介（≤200 字）")

    # 4. dateUpdate
    if "name=\"dateupdate\"" not in low and "name='dateupdate'" not in low:
        tags.append(f'<meta name="dateUpdate" content="{args.date}">')

    # 5. robots
    if "name=\"robots\"" not in low and "name='robots'" not in low and not args.no_robots:
        tags.append('<meta name="robots" content="index,follow">')

    # 6. canonical
    if "rel=\"canonical\"" not in low and "rel='canonical'" not in low:
        if args.url:
            tags.append(f'<link rel="canonical" href="{attr(args.url)}">')
        else:
            notes.append("缺少 canonical：提供 --url 可自动补全")

    # 7. JSON-LD
    if not args.no_jsonld and "application/ld+json" not in low:
        if args.url and args.title:
            data = {
                "@context": "https://schema.org",
                "@type": JSONLD_TYPES[args.jsonld],
                "name": args.title,
                "url": args.url,
            }
            if args.description:
                data["description"] = args.description
            data["dateModified"] = args.date
            payload = json.dumps(data, ensure_ascii=False, indent=2)
            tags.append(f'<script type="application/ld+json">\n{payload}\n</script>')
        else:
            notes.append("缺少 JSON-LD：同时提供 --url 与 --title 可自动生成")

    # 8. lang
    m = re.search(r"<html\b([^>]*)>", src, re.I | re.S)
    if m and "lang=" not in m.group(1).lower():
        tags.append(f"__LANG__{args.lang}")

    return tags, notes


def apply_tags(src: str, tags: list[str]) -> str:
    lang = None
    replace_title = None
    head_tags: list[str] = []
    for t in tags:
        if t.startswith("__LANG__"):
            lang = t[len("__LANG__"):]
        elif t.startswith("__REPLACE_TITLE__"):
            replace_title = t[len("__REPLACE_TITLE__"):]
        else:
            head_tags.append(t)

    out = src

    if lang:
        out = re.sub(
            r"<html([^>]*)>",
            lambda m: f'<html{m.group(1)} lang="{attr(lang)}">',
            out,
            count=1,
            flags=re.I,
        )

    if replace_title is not None:
        out = re.sub(
            r"<title[^>]*>.*?</title>",
            f"<title>{htmllib.escape(replace_title)}</title>",
            out,
            count=1,
            flags=re.I | re.S,
        )

    if head_tags:
        block = "\n".join("  " + t.replace("\n", "\n  ") for t in head_tags) + "\n"
        if re.search(r"</head>", out, re.I):
            out = re.sub(r"</head>", lambda m: block + m.group(0), out, count=1, flags=re.I)
        elif re.search(r"<head[^>]*>", out, re.I):
            out = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + "\n" + block, out, count=1, flags=re.I)
        elif re.search(r"</html>", out, re.I):
            out = re.sub(
                r"</html>",
                lambda m: f"<head>\n{block}</head>\n" + m.group(0),
                out,
                count=1,
                flags=re.I,
            )
        else:
            out = f"<head>\n{block}</head>\n" + out

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="给 HTML 补齐收录必需的 head 标签")
    ap.add_argument("html", help="HTML 文件路径")
    ap.add_argument("--url", help="页面规范 URL（canonical 与 JSON-LD 用）")
    ap.add_argument("--title", help="title 文案（≤32 个汉字）")
    ap.add_argument("--description", help="description 文案（≤200 字）")
    ap.add_argument("--date", default=dt.date.today().isoformat(), help="dateUpdate，默认今天")
    ap.add_argument("--lang", default="zh-CN", help="html lang，默认 zh-CN")
    ap.add_argument(
        "--jsonld",
        default="webapplication",
        choices=sorted(JSONLD_TYPES),
        help="JSON-LD 类型，默认 webapplication",
    )
    ap.add_argument("--no-jsonld", action="store_true", help="不生成 JSON-LD")
    ap.add_argument("--no-robots", action="store_true", help="不补 robots meta")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的 title")
    ap.add_argument("--dry-run", action="store_true", help="只预览，不写文件")
    args = ap.parse_args()

    path = Path(args.html)
    if not path.is_file():
        print(f"✗ 文件不存在：{path}", file=sys.stderr)
        return 2

    src, enc = read_html(path)
    tags, notes = build_tags(args, src)

    for n in notes:
        print(f"! {n}", file=sys.stderr)

    if not tags:
        print("✓ 无需修改（目标标签都已存在）")
        for n in notes:
            print(f"  待人工处理：{n}")
        return 0

    fixed = apply_tags(src, tags)

    diff = list(
        difflib.unified_diff(
            src.splitlines(),
            fixed.splitlines(),
            fromfile=f"{path}（原始）",
            tofile=f"{path}（补齐后）",
            lineterm="",
            n=2,
        )
    )
    print("将要做的改动：\n")
    print("\n".join(diff))
    print()

    if args.dry_run:
        print("（--dry-run：没有写入任何文件）")
        return 0

    backup = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup)
    path.write_bytes(fixed.encode(enc if enc != "utf-8-sig" else "utf-8"))
    print(f"✓ 已写入 {path}")
    print(f"  备份： {backup}（确认没问题后可删）")
    print("\n下一步：<CLI> check --file " + str(path) + " --json    # 期望 P0/P1 为 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
