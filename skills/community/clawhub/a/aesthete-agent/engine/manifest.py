#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/manifest.py — 成品页 manifest(0.63)。

每个视觉世界的一份成品页,抽成可复算的 JSON:世界/色彩/字体/版式/组件/
内容/素材/动效。三道自检:

1. registry 一致:manifest 的 palette 必须含世界的 bg/ink/accent,
   layout / components 必须是世界声明的子集;
2. 素材落地:manifest 里每张图必须在 docs/demo 下真实存在;
3. 渲染复现:builder 重新渲染的 HTML sha256 必须等于成品页 sha256。

用法:
  python engine/manifest.py --write   # 重写 engine/manifests/*.json
  python engine/manifest.py --check   # 只校验,不写文件
"""
import argparse
import hashlib
import importlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine.worlds import WORLDS  # noqa: E402
from engine import assets as assets_mod  # noqa: E402

SCHEMA = "aesthete.manifest/1"
OUT_DIR = os.path.join(HERE, "manifests")

# world -> (builder module, demo 文件) —— 手写骨架页(0.63 前)
PAGES = {
    "nocturne": ("nocturne_page", "docs/demo/nocturne-hokusai.html"),
    "herbarium": ("herbarium_page", "docs/demo/herbarium.html"),
    "grid": ("grid_page", "docs/demo/grid-arch.html"),
    "weave": ("textile_page", "docs/demo/weave-textile.html"),
    "museum": ("museum_page", "docs/demo/museum-hokusai.html"),
    "desk": ("evidence_desk", "docs/demo/evidence-desk.html"),
}

# world -> (内容模型, demo 文件) —— 渲染器页(0.69)
DOCS = {
    "cinematic": ("engine/examples/worlds/cinematic.json", "docs/demo/w-cinematic.html"),
    "product": ("engine/examples/worlds/product.json", "docs/demo/w-product.html"),
    "longform": ("engine/examples/worlds/longform.json", "docs/demo/w-longform.html"),
    "brandbook": ("engine/examples/worlds/brandbook.json", "docs/demo/w-brandbook.html"),
    "docs": ("engine/examples/worlds/docs.json", "docs/demo/w-docs.html"),
    "event": ("engine/examples/worlds/event.json", "docs/demo/w-event.html"),
}

TAG = re.compile(r"<[^>]+>")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _norm_hex(v):
    v = v.strip()
    if not v.startswith("#"):
        v = "#" + v
    return v.upper()


def _text(s):
    s = TAG.sub("", s)
    s = s.replace("&amp;", "&").replace("&nbsp;", " ").replace("&mdash;", "—")
    return re.sub(r"\s+", " ", s).strip()


def _attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), tag)
    return m.group(1) if m else ""


def render(key):
    """渲染该世界的成品页:builder 页或内容模型页,返回 HTML 字符串。"""
    if key in PAGES:
        mod = importlib.import_module(PAGES[key][0])
        return mod.build(None)
    if key in DOCS:
        from engine import render as render_mod
        with open(os.path.join(ROOT, DOCS[key][0]), encoding="utf-8") as f:
            return render_mod.render(json.load(f))
    raise KeyError(key)


def _asset_credit(src):
    """assets/<dir>/<file> → (署名行, 许可);没有 meta 时返回空。"""
    parts = src.split("/")
    if len(parts) < 3 or parts[0] != "assets":
        return "", ""
    meta = os.path.join(ROOT, "docs", "demo", "assets", parts[1], "meta.json")
    if not os.path.exists(meta):
        return "", ""
    for m in assets_mod.load_meta(meta):
        if m.get("file") == parts[-1]:
            a = assets_mod.palette_from_meta(m)
            return assets_mod.credit_line(a), a.license
    return "", ""


def _extract(html, key):
    world = WORLDS[key]
    meta = re.search(r'<meta name="aesthete-palette" content="([^"]+)"', html)
    roles = [_norm_hex(x) for x in meta.group(1).split(",")] if meta else []

    title = _text(re.search(r"<title>(.*?)</title>", html, re.S).group(1)) \
        if re.search(r"<title>(.*?)</title>", html, re.S) else ""
    h1m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    h1 = _text(h1m.group(1)) if h1m else ""

    sections = []
    for m in re.finditer(r"<section([^>]*)>", html):
        sid = _attr(m.group(1), "id")
        if not sid:
            continue
        rest = html[m.end():]
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", rest, re.S)
        sections.append({"id": sid, "h2": _text(h2.group(1)) if h2 else "", "kind": "section"})
    # 仪表盘世界用 div.panel[id] 做可定位区块(标签页),等同章节
    for m in re.finditer(r'<div class="panel" id="([^"]+)"[^>]*>', html):
        rest = html[m.end():]
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", rest, re.S)
        sections.append({"id": m.group(1), "h2": _text(h2.group(1)) if h2 else "", "kind": "panel"})

    imgs = []
    for tag in re.findall(r"<img\b[^>]*>", html):
        src = _attr(tag, "src")
        if not src:
            continue
        imgs.append({
            "src": src,
            "alt": _attr(tag, "alt"),
            "width": _attr(tag, "width"),
            "height": _attr(tag, "height"),
            "exists": os.path.exists(os.path.join(ROOT, "docs", "demo", src)),
            "credit": _asset_credit(src)[0],
            "license": _asset_credit(src)[1],
        })

    footer = re.search(r"<footer[^>]*>(.*?)</footer>", html, re.S)
    credit = _text(footer.group(1)) if footer else ""

    fonts = {
        "serif": "Songti SC" in html or "Noto Serif CJK" in html,
        "sans": "PingFang SC" in html or "Noto Sans CJK" in html,
        "mono": "SF Mono" in html or "Consolas" in html,
        "swiss": "Helvetica Neue" in html,
    }
    body = _text(re.sub(r"<style.*?</style>", " ", html, flags=re.S))

    return {
        "schema": SCHEMA,
        "world": key,
        "name": world.name,
        "status": world.status,
        "source": (PAGES.get(key) or DOCS[key])[1],
        "sha256": _sha(html),
        "palette": {
            "bg": _norm_hex(world.palette["bg"]),
            "ink": _norm_hex(world.palette["ink"]),
            "accent": _norm_hex(world.palette["accent"]),
            "roles": roles,
        },
        "arch": world.arch,
        "type_voice": world.type_voice,
        "type": dict(fonts, dark="color-scheme:dark" in html),
        "layout": list(world.layout),
        "components": list(world.components),
        "motion": world.motion,
        "density": world.density,
        "hero": world.hero,
        "content": {
            "title": title,
            "h1": h1,
            "sections": sections,
            "chars": len(body),
            "figures": html.count("<figure"),
            "tables": html.count("<table"),
            "images": len(imgs),
            "svgs": html.count("<svg"),
            "forms": html.count("<form"),
            "inputs": html.count("<input"),
            "lightbox": "data-img=" in html,
        },
        "assets": imgs,
        "credit": credit,
    }


def build(key):
    """从 builder 渲染并抽 manifest(内存),不校验。"""
    return _extract(render(key), key)


def check(verbose=False):
    """12 世界 manifest 全量校验,返回错误列表。"""
    errs = []
    for key, (_, rel) in {**PAGES, **DOCS}.items():
        world = WORLDS[key]
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            errs.append(f"{key}: 成品页缺失 {rel}")
            continue
        with open(path, encoding="utf-8") as f:
            html_file = f.read()
        html_build = render(key)
        if _sha(html_file) != _sha(html_build):
            errs.append(f"{key}: 渲染与成品页不一致(需重渲染 {rel})")
            continue
        m = _extract(html_build, key)

        if not m["content"]["h1"]:
            errs.append(f"{key}: 无 h1")
        if not m["content"]["sections"]:
            errs.append(f"{key}: 无带 id 的 section")
        if len(m["palette"]["roles"]) < 3:
            errs.append(f"{key}: 调色板角色不足 3")
        for role in ("bg", "ink", "accent"):
            if _norm_hex(world.palette[role]) not in m["palette"]["roles"]:
                errs.append(f"{key}: palette 缺世界 {role} {world.palette[role]}")
        if not set(m["layout"]) <= set(world.layout):
            errs.append(f"{key}: layout 超出注册表")
        if not set(m["components"]) <= set(world.components):
            errs.append(f"{key}: components 超出注册表")
        for a in m["assets"]:
            if not a["exists"]:
                errs.append(f"{key}: 素材缺失 {a['src']}")
            if a.get("license") and not assets_mod.license_ok(a["license"]):
                errs.append(f"{key}: 素材许可不合规 {a['src']} ({a['license']})")
        if world.hero in ("image", "plate") and m["content"]["images"] < 3:
            errs.append(f"{key}: 主视觉世界图片不足 3")
        if verbose:
            print(f"  {key:9s} {m['sha256'][:12]}  {len(m['assets']):2d} img  "
                  f"{len(m['content']['sections'])} sec  {m['content']['chars']} chars")
    if verbose:
        print(f"manifests: {len(PAGES) + len(DOCS)} worlds, {len(errs)} error(s)")
    return errs


def write_all():
    os.makedirs(OUT_DIR, exist_ok=True)
    written = []
    for key in {**PAGES, **DOCS}:
        m = build(key)
        path = os.path.join(OUT_DIR, key + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
            f.write("\n")
        written.append(path)
    return written


def load(key):
    with open(os.path.join(OUT_DIR, key + ".json"), encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.write:
        for p in write_all():
            print("wrote", os.path.relpath(p, ROOT))
    errs = check(verbose=not a.json)
    if a.json:
        print(json.dumps({"ok": not errs, "errors": errs}, ensure_ascii=False))
    if errs:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
