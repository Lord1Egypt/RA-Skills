#!/usr/bin/env python3
"""Assemble the designed record fragment into one self-contained HTML file.

  build_html.py record-work/record.fragment.html \
      --assets record-work/assets/manifest.json --out record.html

The fragment has the three blocks references/design.md asks for:
  <record-meta>{"title": …, "summary": …, "eventDate": …, "lang": "zh-Hant-TW", "genre": …}</record-meta>
  <record-style> … CSS that tunes the base stylesheet … </record-style>
  <article class="record-page" data-mood="…"> … </article>

What this script does:
  - embeds assets/record-base.css (layout, components, the four moods) and the record's own style
  - replaces {{asset:photo-01}} with the image itself (data URI); unknown ids are removed and listed
  - gives every <h2> an id and, with 5 or more chapters, adds a table of contents
  - removes anything that would load from the network or run from elsewhere (script src, iframe,
    remote CSS url()), adds a Content-Security-Policy so the file stays offline, and a favicon
  - --no-fonts drops the Google Fonts link; the page then uses the reader's system fonts

Only the Python 3 standard library is required.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_CSS = HERE.parent / "assets" / "record-base.css"
FONT_STYLESHEET = ("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700"
                   "&family=Noto+Serif+TC:wght@500;700&family=Inter:wght@400;500;600&family=Noto+Sans+TC:wght@400;500;600&display=swap")
CSP_FONTS = ("default-src 'none'; img-src data: blob:; media-src data: blob:; style-src 'unsafe-inline' https://fonts.googleapis.com; "
             "font-src data: https://fonts.gstatic.com; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'")
CSP_OFFLINE = ("default-src 'none'; img-src data: blob:; media-src data: blob:; style-src 'unsafe-inline'; font-src data:; "
               "script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'")
ASSET = re.compile(r"\{\{asset:([A-Za-z0-9_-]{1,40})\}\}")
TOC_MIN_CHAPTERS = 5
TOC_SCRIPT = ('<script>(function(){var n=document.querySelector(".ink-toc");if(!n)return;var d=n.querySelector("details");'
              'if(matchMedia("(max-width:1279px)").matches)d.removeAttribute("open");var a=[].slice.call(n.querySelectorAll("a"));'
              'if(!("IntersectionObserver"in window))return;var io=new IntersectionObserver(function(es){es.forEach(function(x){'
              'if(x.isIntersecting)a.forEach(function(l){l.setAttribute("aria-current",l.getAttribute("href")==="#"+x.target.id?"true":"false")})})},'
              '{rootMargin:"-15% 0px -75% 0px"});a.forEach(function(l){var t=document.getElementById(l.getAttribute("href").slice(1));'
              'if(t)io.observe(t)})})();</script>')


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def block(src: str, tag: str) -> str | None:
    m = re.search(rf"<{tag}\b[^>]*>([\s\S]*?)</{tag}>", src, re.I)
    return m.group(1).strip() if m else None


def parse_fragment(src: str) -> tuple[dict, str, str]:
    meta_raw = block(src, "record-meta")
    meta: dict = {}
    if meta_raw:
        try:
            meta = json.loads(re.sub(r"^```(?:json)?|```$", "", meta_raw.strip()).strip())
        except json.JSONDecodeError as e:
            print(f"提醒：<record-meta> 不是合法 JSON（{e}），標題改從 h1 取。", file=sys.stderr)
    style = block(src, "record-style") or ""
    src = re.sub(r"<(record-style|record-meta|style)\b[\s\S]*?</\1>", "", src, flags=re.I)
    m = re.search(r"<article\b[\s\S]*</article>", src, re.I)
    if not m:
        m2 = re.search(r"<article\b[\s\S]*$", src, re.I)
        if not m2:
            sys.exit("錯誤：找不到 <article class=\"record-page\">。")
        print("提醒：<article> 沒有結尾，內容可能寫到一半就斷了。先補上 </article> 組裝，請檢查結尾。", file=sys.stderr)
        article = m2.group(0) + "\n</article>"
    else:
        article = m.group(0)
    if 'class="record-page' not in article and "class='record-page" not in article:
        article = re.sub(r"<article\b", '<article class="record-page"', article, count=1)
    return meta, style, article


# ───────────────────────── safety: keep the file offline ─────────────────────────


def remote_css(css: str) -> tuple[int, str]:
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        url = m.group(2).strip()
        if url.startswith("data:") or url.startswith("#"):
            return m.group(0)
        count += 1
        return "none"

    css2 = re.sub(r"url\(\s*(['\"]?)(.*?)\1\s*\)", repl, css, flags=re.I)
    return count, re.sub(r"@import[^;]*;", "", css2, flags=re.I)


def clean_css(css: str, removed: list[str]) -> str:
    n, out = remote_css(css)
    if n or re.search(r"@import", css, re.I):
        removed.append(f"樣式裡 {n or 1} 個外部資源（url()／@import）")
    return out.replace("</style", "<\\/style")


def clean_article(article: str, removed: list[str]) -> str:
    def drop(pattern: str, label: str, text: str) -> str:
        found = re.findall(pattern, text, flags=re.I)
        if found:
            removed.append(f"{len(found)} 個 {label}")
        return re.sub(pattern, "", text, flags=re.I)

    a = article
    a = drop(r"<script\b[^>]*\bsrc\s*=[^>]*>[\s\S]*?</script>", "外部 script", a)
    a = drop(r"<(iframe|object|embed|frame|portal|applet)\b[\s\S]*?(?:</\1>|/>|>)", "內嵌外部頁面（iframe 等）", a)
    a = drop(r"<(link|meta|base)\b[^>]*>", "link／meta／base 標籤", a)
    # remote images: only data: and {{asset:…}} may stay
    def img(m: re.Match) -> str:
        src = re.search(r"\bsrc\s*=\s*(['\"])(.*?)\1", m.group(0), re.I)
        if src and not (src.group(2).startswith("data:image/") or ASSET.fullmatch(src.group(2))):
            removed.append(f"外部圖片 {src.group(2)[:60]}")
            return ""
        return m.group(0)

    a = re.sub(r"<img\b[^>]*>", img, a, flags=re.I)
    a = re.sub(r"\son[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", a, flags=re.I)
    a = re.sub(r"(href\s*=\s*['\"])\s*javascript:[^'\"]*", r"\1#", a, flags=re.I)
    # inline style="" with remote url()
    a = re.sub(r"\bstyle\s*=\s*\"([^\"]*)\"", lambda m: f'style="{remote_css(m.group(1))[1]}"', a)
    # external links open in a new tab without referrer
    a = re.sub(r"<a\b(?=[^>]*\bhref\s*=\s*['\"]https?:)(?![^>]*\brel=)", '<a rel="noopener noreferrer" target="_blank"', a, flags=re.I)
    return a


# ───────────────────────── assets ─────────────────────────


def load_assets(manifest: Path | None) -> dict[str, str]:
    if not manifest:
        return {}
    data = json.loads(manifest.read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for a in data.get("assets", []):
        f = a.get("file")
        if not f:
            continue
        path = manifest.parent / f
        if not path.is_file():
            print(f"提醒：manifest 裡的 {f} 不存在，略過。", file=sys.stderr)
            continue
        mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
        out[a["id"]] = f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"
    return out


def inline_assets(article: str, assets: dict[str, str], missing: list[str]) -> str:
    def tag(m: re.Match) -> str:
        ids = ASSET.findall(m.group(0))
        if all(i in assets for i in ids):
            return ASSET.sub(lambda x: assets[x.group(1)], m.group(0))
        missing.extend(i for i in ids if i not in assets)
        return ""

    a = re.sub(r"<img\b[^>]*\{\{asset:[A-Za-z0-9_-]{1,40}\}\}[^>]*>", tag, article)
    a = ASSET.sub(lambda m: assets.get(m.group(1)) or (missing.append(m.group(1)) or ""), a)
    # figures left empty after removing an unknown image
    return re.sub(r"<figure\b[^>]*>\s*(?:<figcaption\b[\s\S]*?</figcaption>\s*)?</figure>", "", a, flags=re.I)


# ───────────────────────── chapters and TOC ─────────────────────────


def slug_ids(article: str) -> str:
    used = set(re.findall(r"\bid=\"([^\"]+)\"", article))
    n = 0

    def add(m: re.Match) -> str:
        nonlocal n
        if re.search(r"\bid\s*=", m.group(1)):
            return m.group(0)
        n += 1
        while f"ch-{n}" in used:
            n += 1
        used.add(f"ch-{n}")
        return f'<h2{m.group(1)} id="ch-{n}">'

    return re.sub(r"<h2\b([^>]*)>", add, article, flags=re.I)


def build_toc(article: str) -> str:
    items = []
    for m in re.finditer(r"<h2\b[^>]*\bid=\"([^\"]{1,80})\"[^>]*>([\s\S]*?)</h2>", article):
        text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))).strip()
        if not text:
            continue
        before = article[max(0, m.start() - 300):m.start()]
        kicker = re.search(r"<p\b[^>]*\bclass=\"ink-kicker\"[^>]*>\s*<span\b[^>]*\bclass=\"ts\"[^>]*>\s*(\d{1,2}:\d{2}(?::\d{2})?)[^<]*</span>[\s\S]{0,80}?</p>\s*$", before)
        after = article[m.end():m.end() + 600]
        ts = kicker.group(1) if kicker else (re.search(r"<span class=\"ts\">\s*(\d{1,2}:\d{2}(?::\d{2})?)", after) or [None, None])[1]
        items.append((m.group(1), text, ts))
    if len(items) < TOC_MIN_CHAPTERS:
        return ""
    lis = "".join(f'<li><a href="#{esc(i)}">' + (f'<span class="ts">{esc(t)}</span>' if t else "") + f"<span>{esc(x)}</span></a></li>" for i, x, t in items)
    return f'<nav class="ink-toc no-print" aria-label="章節"><details open><summary>章節（{len(items)}）</summary><ol>{lis}</ol></details></nav>'


def insert_toc(article: str, toc: str) -> str:
    if not toc:
        return article
    h1 = re.search(r"</h1>", article)
    if not h1:
        return re.sub(r"(<article\b[^>]*>)", lambda m: m.group(1) + toc, article, count=1)
    at = h1.end()
    nxt = re.match(r"\s*<p\b[^>]*class=\"[^\"]*\b(?:meta|lede)\b[^\"]*\"[^>]*>[\s\S]*?</p>", article[at:])
    if nxt:
        at += nxt.end()
    return article[:at] + toc + article[at:]


# ───────────────────────── page ─────────────────────────


def favicon(accent: str | None) -> str:
    a = accent if accent and re.fullmatch(r"#[0-9a-fA-F]{3,8}", accent) else "#D94B2B"
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#FAF7F2"/>'
           '<circle cx="32" cy="32" r="22" fill="#171614"/><circle cx="32" cy="18.5" r="5" fill="#FAF7F2"/>'
           '<circle cx="43.7" cy="38.8" r="5" fill="#FAF7F2"/><circle cx="20.3" cy="38.8" r="5" fill="#FAF7F2"/>'
           f'<circle cx="32" cy="32" r="5.5" fill="{a}"/></svg>')
    return "data:image/svg+xml," + urllib.parse.quote(svg)


def main() -> None:
    ap = argparse.ArgumentParser(description="把設計好的紀錄片段組成單一、可離線開啟的 HTML 檔。")
    ap.add_argument("fragment", help="record.fragment.html（含 <record-meta>、<record-style>、<article>）")
    ap.add_argument("--assets", help="prepare_assets.py 產生的 manifest.json")
    ap.add_argument("--out", default="record.html")
    ap.add_argument("--no-fonts", action="store_true", help="不載入 Google Fonts，完全離線")
    ap.add_argument("--no-toc", action="store_true", help="不要自動目錄")
    ap.add_argument("--colophon", help="頁尾小字，例如「由某某整理」；不給就不加")
    args = ap.parse_args()

    meta, style, article = parse_fragment(Path(args.fragment).read_text(encoding="utf-8"))
    removed: list[str] = []
    missing: list[str] = []
    article = clean_article(article, removed)
    article = inline_assets(article, load_assets(Path(args.assets) if args.assets else None), missing)
    article = slug_ids(article)
    toc = "" if args.no_toc else build_toc(article)
    article = insert_toc(article, toc)

    h1 = re.search(r"<h1\b[^>]*>([\s\S]*?)</h1>", article)
    title = str(meta.get("title") or (html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else "紀錄"))
    summary = str(meta.get("summary") or "")[:300]
    lang = str(meta.get("lang") or "zh-Hant-TW")
    accent = (re.search(r"--vermilion\s*:\s*(#[0-9a-fA-F]{3,8})", style) or [None, None])[1]
    base = BASE_CSS.read_text(encoding="utf-8") if BASE_CSS.is_file() else ""
    if not base:
        print(f"提醒：找不到 {BASE_CSS}，版面會沒有基本樣式。", file=sys.stderr)

    head = [
        "<!doctype html>",
        f'<html lang="{esc(lang)}">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f'<meta http-equiv="Content-Security-Policy" content="{CSP_OFFLINE if args.no_fonts else CSP_FONTS}">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(summary)}">' if summary else "",
        '<meta name="theme-color" content="#FAF7F2" media="(prefers-color-scheme: light)">',
        '<meta name="theme-color" content="#151412" media="(prefers-color-scheme: dark)">',
        f'<meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(summary)}">' if summary else "",
        f'<meta property="article:published_time" content="{esc(str(meta["eventDate"]))}">' if meta.get("eventDate") else "",
        f'<link rel="icon" type="image/svg+xml" href="{esc(favicon(accent))}">',
        "" if args.no_fonts else f'<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link rel="stylesheet" href="{esc(FONT_STYLESHEET)}">',
        f"<style>{base}</style>",
        f"<style>{clean_css(style, removed)}</style>" if style else "",
        "</head>",
        "<body>",
        article,
        f'<footer class="ink-colophon">{esc(args.colophon)}</footer>' if args.colophon else "",
        TOC_SCRIPT if toc else "",
        "</body>",
        "</html>",
    ]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(x for x in head if x) + "\n", encoding="utf-8")

    chapters = len(re.findall(r"<h2\b", article))
    print(f"完成：{out}（{out.stat().st_size / 1024:.0f} KB，{chapters} 章" + ("，有目錄" if toc else "") + "）", file=sys.stderr)
    if missing:
        print(f"拿掉了 manifest 裡沒有的圖片：{', '.join(sorted(set(missing)))}", file=sys.stderr)
    if removed:
        print("為了讓檔案能離線開啟，拿掉了：" + "；".join(removed), file=sys.stderr)


if __name__ == "__main__":
    main()
