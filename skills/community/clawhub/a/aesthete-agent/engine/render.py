#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/render.py — 内容模型 → 页面(0.65)。

输入一份 JSON 文档(世界 + 主视觉 + sections),输出完整 HTML。
不写死任何一个成品页:世界 token、组件、顺序都来自文档。

文档结构:
{
  "world": "nocturne",
  "title": "<title>",
  "kicker": "Nocturne / 01",
  "h1": "夜与花",
  "lead": "…",
  "hero": {"image": "assets/hokusai/hero.jpg", "alt": "…",
           "meta": [["年代", "1799—1833"], ["数量", "5 件"]]},
  "sections": [
    {"id": "plates", "title": "图版", "lead": "…", "type": "plates", "items": [...]},
    {"id": "index", "title": "索引", "type": "table", "head": [...], "rows": [[...]]},
    {"id": "essay", "title": "夜读", "type": "essay", "paras": [...], "quote": "…", "side": "…"},
    {"id": "visit", "title": "夜场", "type": "form", "fields": [...]}
  ],
  "footer": "…"
}

用法:
  python engine/render.py --doc engine/examples/nocturne.json --out docs/demo/engine-nocturne.html
  python engine/render.py --check engine/examples/nocturne.json
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from engine import kit  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

SCHEMA = "aesthete.doc/1"
TYPES = {"plates", "table", "essay", "form", "kpis", "swatches", "prose",
         "columns", "code", "callout", "countdown", "logos"}


def validate(doc):
    errs = []
    if doc.get("schema", SCHEMA) != SCHEMA:
        errs.append(f"schema 必须是 {SCHEMA}")
    w = doc.get("world")
    if w not in WORLDS:
        errs.append(f"未知世界 {w!r}")
    if not doc.get("h1"):
        errs.append("缺 h1")
    if not doc.get("sections"):
        errs.append("缺 sections")
    ids = set()
    for s in doc.get("sections") or []:
        sid = s.get("id")
        if not sid:
            errs.append("section 缺 id")
        elif sid in ids:
            errs.append(f"section id 重复 {sid}")
        ids.add(sid)
        if s.get("type") not in TYPES:
            errs.append(f"section {sid}: 未知 type {s.get('type')!r}")
    return errs


def _section_html(s):
    t = s.get("type")
    if t == "plates":
        inner = kit.plates(s.get("items") or [])
    elif t == "table":
        inner = kit.table(s.get("head") or [], s.get("rows") or [], s.get("caption", ""))
    elif t == "essay":
        inner = kit.essay(s.get("paras") or [], s.get("quote", ""), s.get("side", ""))
    elif t == "form":
        inner = kit.form(s.get("fields") or [], s.get("action", "#"), s.get("submit", "提交"))
    elif t == "kpis":
        inner = kit.kpis(s.get("items") or [])
    elif t == "swatches":
        inner = kit.swatches(s.get("items") or [])
    elif t == "columns":
        inner = kit.columns(s.get("paras") or [])
    elif t == "code":
        inner = kit.codeblock(s.get("code", ""), s.get("lang", ""))
    elif t == "callout":
        inner = kit.callout(s.get("callout_title", ""), s.get("body", ""))
    elif t == "countdown":
        inner = kit.countdown(s.get("items") or [])
    elif t == "logos":
        inner = kit.logos(s.get("items") or [])
    else:  # prose
        inner = "".join(f"<p class=\"dek\">{kit.esc(p)}</p>" for p in s.get("paras") or [])
    return kit.section(s["id"], s.get("title", ""), s.get("lead", ""), inner, s.get("kicker", ""))


def render(doc):
    errs = validate(doc)
    if errs:
        raise ValueError("; ".join(errs))
    w = WORLDS[doc["world"]]
    hero = doc.get("hero") or {}
    body = [kit.hero(
        doc["h1"], doc.get("kicker", ""), doc.get("lead", ""),
        hero.get("image", ""), hero.get("alt", ""), hero.get("meta") or [],
        vertical=bool(doc.get("vertical", False)),
    )]
    body += [_section_html(s) for s in doc["sections"]]
    stick = kit.stickbar(**doc["stickbar"]) if doc.get("stickbar") else ""
    footer = kit.esc(doc.get("footer", ""))
    roles = ",".join([w.palette["bg"], w.palette["ink"], w.palette["accent"]])
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{roles}">
<meta name="aesthete-world" content="{kit.esc(w.key)}">
<title>{kit.esc(doc.get('title', doc['h1']))}</title>
<style>{kit.css(w)}</style></head>
<body>
<a class="skip" href="#main">跳到主内容</a>
<main id="main">{''.join(body)}</main>
{stick}
<footer class="wrap" style="padding-block:26px;border-top:1px solid var(--line);font:400 12px/1.7 {kit.MONO};color:var(--muted)">{footer}</footer>
{kit.DIALOG}
<script>{kit.LIGHTBOX}
{kit.MOTION_JS}</script>
</body></html>"""


def render_file(doc_path, out=None):
    with open(doc_path, encoding="utf-8") as f:
        doc = json.load(f)
    html = render(doc)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
    return html


def check_doc(doc_path):
    with open(doc_path, encoding="utf-8") as f:
        doc = json.load(f)
    errs = validate(doc)
    if not errs:
        html = render(doc)
        if "linear-gradient" in html or "box-shadow" in html:
            errs.append("输出含渐变/阴影")
        if 'min-height:44px' not in html:
            errs.append("交互目标未锁 44px")
        print(f"doc OK — sha256 {hashlib.sha256(html.encode()).hexdigest()[:16]}")
    return errs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    ap.add_argument("--out")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        errs = check_doc(a.doc)
        for e in errs:
            print("ERR", e)
        return 1 if errs else 0
    html = render_file(a.doc, a.out)
    print(f"rendered {len(html)} chars" + (f" -> {a.out}" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
