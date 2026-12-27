#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF 矢量文字证据定位卡：把 cad_pdf_vec 输出的真实坐标重绘成 SVG 定位图。

不做 PDF 位图渲染（本机无 pymupdf/pdftoppm），因此不冒充"原图截图"；
而是把 pdf_inspector 提取的每个文字框按其 (page,x,y,width,height) 画成矩形，
命中候选高亮描边并编号，供人工快速定位"这个候选在页面哪块、周围写了什么"。

输入是 cad_pdf_vec 的 JSON（schema cad-file-reader/pdf-vector-text-coords/v1）；
可选 --candidates 指定要高亮的文本或关键字。final_quantity=false，纯定位辅助。
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

SCHEMA = "cad-file-reader/evidence-card/v1"
BOUNDARY = ("基于 pdf_inspector 提取的 PDF 矢量文字坐标重绘，非原图截图；"
            "只用于候选定位，不输出工程量。final_quantity=false。")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _highlights(cands_path: str | None) -> list[dict]:
    """候选高亮：支持 {"markers":["文本片段"...]} 或候选契约的 candidates[*].text。"""
    if not cands_path:
        return []
    data = _load(Path(cands_path))
    out: list[dict] = []
    raw = data.get("markers") if isinstance(data, dict) else None
    if raw is None and isinstance(data, dict):
        raw = [c.get("text") for c in data.get("candidates", []) if isinstance(c, dict)]
    for i, m in enumerate(raw or [], 1):
        if m:
            out.append({"id": f"H{i}", "text": str(m)})
    return out


def _match(text: str, hls: list[dict]) -> dict | None:
    for h in hls:
        needle = h["text"]
        if needle and (needle in text or text in needle):
            return h
    return None


def _page_svg(items: list[dict], hls: list[dict], scale: float = 2.0) -> str:
    """按真实坐标重绘一页文字框；y 以 PDF 原点换算到 SVG（左上角原点）。"""
    if not items:
        return ""
    xs = [float(it.get("x", 0)) for it in items]
    ys = [float(it.get("y", 0)) for it in items]
    xe = [float(it.get("x", 0)) + float(it.get("width", 0)) for it in items]
    ye = [float(it.get("y", 0)) + float(it.get("height", 0)) for it in items]
    min_x, min_y = min(xs), min(ys)
    max_x, max_y = max(xe), max(ye)
    pad = 12.0
    w = (max_x - min_x) + 2 * pad
    h = (max_y - min_y) + 2 * pad
    W, H = round(w * scale), round(h * scale)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {round(w,1)} {round(h,1)}" '
        f'width="{W}" height="{H}" role="img" aria-label="矢量文字定位图">',
        f'<rect x="0" y="0" width="{round(w,1)}" height="{round(h,1)}" fill="#ffffff"/>',
    ]
    hit_idx = 0
    for it in items:
        x = float(it.get("x", 0)) - min_x + pad
        y = float(it.get("y", 0)) - min_y + pad
        tw = max(float(it.get("width", 0)), 2.0)
        th = max(float(it.get("height", 0)), 4.0)
        txt = str(it.get("text", ""))
        h = _match(txt, hls)
        if h:
            hit_idx += 1
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{tw:.1f}" height="{th:.1f}" '
                f'fill="#ffe9e9" stroke="#d32f2f" stroke-width="0.6"/>'
                f'<text x="{x:.1f}" y="{y-1:.1f}" font-size="{max(th*0.8,3):.1f}" '
                f'fill="#b71c1c" font-weight="bold">{hit_idx}:{html.escape(txt[:40])}</text>'
            )
        else:
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{tw:.1f}" height="{th:.1f}" '
                f'fill="none" stroke="#bdbdbd" stroke-width="0.25"/>'
                f'<text x="{x:.1f}" y="{y+th*0.8:.1f}" font-size="{max(th*0.7,2.6):.1f}" '
                f'fill="#424242">{html.escape(txt[:40])}</text>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def build(vec: dict, hls: list[dict], out_dir: Path) -> dict:
    items = vec.get("items") or []
    by_page: dict[int, list[dict]] = defaultdict(list)
    for it in items:
        by_page[int(it.get("page", 1))].append(it)

    out_dir.mkdir(parents=True, exist_ok=True)
    pages_meta = []
    for page in sorted(by_page):
        svg = _page_svg(by_page[page], hls)
        p = out_dir / f"page-{page:03d}.svg"
        p.write_text(svg, encoding="utf-8")
        hit_texts = [str(it.get("text", "")) for it in by_page[page] if _match(str(it.get("text", "")), hls)]
        pages_meta.append({"page": page, "svg": str(p), "texts": len(by_page[page]),
                           "hits": hit_texts})

    md = ["# PDF 矢量文字证据定位卡", "", BOUNDARY, "",
          f"源：{vec.get('source_file','')}；页数：{len(by_page)}；文字框：{len(items)}；高亮项：{len(hls)}。", ""]
    for pm in pages_meta:
        md += [f"## 第 {pm['page']} 页", "", f"定位图：`{pm['svg']}`（文字框 {pm['texts']}）"]
        if pm["hits"]:
            md += ["", "高亮命中："] + [f"- {t}" for t in pm["hits"]]
        md.append("")
    (out_dir / "index.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    return {
        "schema": SCHEMA,
        "boundary": BOUNDARY,
        "final_quantity": False,
        "source_file": vec.get("source_file", ""),
        "summary": {"pages": len(by_page), "text_items": len(items),
                    "highlights": len(hls), "svg_files": [p["svg"] for p in pages_meta]},
        "pages": pages_meta,
        "index_md": str(out_dir / "index.md"),
    }


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    ap = argparse.ArgumentParser(description="PDF 矢量文字证据定位卡（SVG 重绘，非截图）")
    ap.add_argument("--vec-json", required=True, help="cad_pdf_vec 输出的坐标 JSON")
    ap.add_argument("--candidates", help="要高亮的候选 JSON（markers 或 candidates[*].text）")
    ap.add_argument("--out-dir", required=True, help="输出目录")
    ap.add_argument("--json", action="store_true", help="额外打印结果 JSON")
    args = ap.parse_args()

    vec = _load(Path(args.vec_json))
    hls = _highlights(args.candidates)
    payload = build(vec, hls, Path(args.out_dir))
    if args.json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        print(f"已生成证据定位卡：{payload['index_md']}（{payload['summary']['pages']} 页）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
