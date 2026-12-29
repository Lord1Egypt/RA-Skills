#!/usr/bin/env python3
"""ng_digital_twin.py — 烘焙底图型期刊全量逐页数字孪生与完全复刻 (v2.16)

面向 v2.15 定义的第三型「烘焙底图型」（整页位图承载视觉设计 + 可见矢量文本层），
把 v2.13 完全复刻契约与 v2.14 覆盖式替换工程落地到全量逐页（不受 12 页采样约束）。

三个闭环动作：
  scan      全量逐页建模 → twin_manifest.json + twin_map.md（页面地图/型态序列/4K 资产需求）
  replicate 1:1 矢量底版 + 覆盖式文字槽替换（精确中位色 + WCAG 择优 + CJK 返回值检查）
  verify    槽位外零偏差验收（复用 exact_replication.verify，matrix=2.0/pad_px=3）

用法:
  python3 ng_digital_twin.py --scan <magazine.pdf> --out <dir>
  python3 ng_digital_twin.py --replicate <magazine.pdf> --pack <slots.json> --out <dir>
  python3 ng_digital_twin.py --replicate <magazine.pdf> --demo-pages 1,10,47 --out <dir>

pack 格式 (slots.json):
  {"1": [{"bbox": [x0,y0,x1,y1], "text": "新内容", "size": 9.0}], ...}
  bbox 为 1-based 页码下的点坐标；size 省略时沿用原槽位字号。
"""
import argparse, json, math, statistics, sys
from collections import Counter
from pathlib import Path

import numpy as np

try:
    import pymupdf as fitz  # PyMuPDF >= 1.24
except ImportError:
    try:
        import fitz
    except ImportError:
        print("FAIL: 需要 PyMuPDF (pip install pymupdf)", file=sys.stderr)
        sys.exit(2)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from journal_4k_check import clean_font, hx  # noqa: E402
from reverse_engineer_dna import (  # noqa: E402
    classify, build_card, family_of, scan_pages, text_visible_probe,
)
from exact_replication import replicate_1to1, render_array, verify  # noqa: E402

# --------------------------------------------------------------------------
# WCAG 对比度择优（v2.14 铁律 2）
# --------------------------------------------------------------------------
def rel_lum(rgb):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])

def contrast(a, b):
    x, y = sorted([rel_lum(a), rel_lum(b)], reverse=True)
    return (x + 0.05) / (y + 0.05)

def page_median_color(page, rect, matrix=1.0):
    """精确中位色：1x 渲染→bbox 内逐通道中位→0-1 float 三元组。"""
    pm = page.get_pixmap(matrix=fitz.Matrix(matrix, matrix), alpha=False)
    arr = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width, 3)
    sc = pm.width / page.rect.width
    x0 = max(0, min(pm.width - 1, int(rect.x0 * sc)))
    y0 = max(0, min(pm.height - 1, int(rect.y0 * sc)))
    x1 = max(x0 + 1, min(pm.width, int(math.ceil(rect.x1 * sc))))
    y1 = max(y0 + 1, min(pm.height, int(math.ceil(rect.y1 * sc))))
    crop = arr[y0:y1, x0:x1].reshape(-1, 3)
    med = np.median(crop, axis=0)
    return tuple(float(v / 255.0) for v in med), tuple(int(v) for v in med)

def best_text_color(med_rgb):
    """WCAG 相对亮度择优：黑墨或白墨，不用二值阈值。"""
    black, white = (0, 0, 0), (255, 255, 255)
    return ((0.0, 0.0, 0.0), 0) if contrast(med_rgb, black) >= contrast(med_rgb, white) else ((1.0, 1.0, 1.0), 1)

# --------------------------------------------------------------------------
# 逐页数字孪生建模（全量）
# --------------------------------------------------------------------------
def build_twin(doc, min_long=3840, source=None):
    """全量逐页建模：每页输出型态/覆盖/字体/色板/边距/文字行槽/位图资产/4K 需求。"""
    ids = list(range(doc.page_count))
    scan = scan_pages(doc, ids)
    page_type, ev = classify(doc, ids, scan)
    card, meta = build_card(doc, scan, ids, page_type, Path(source or doc.name).stem)
    meta["page_type_evidence"] = ev
    # 与 journal_4k_check.J4 同源：长边>=min_long 且短边>=2160（NG 竖版 495x720pt → 384dpi）
    PW, PH = card["page_pt"]
    target_dpi = max(card["dpi"] or 150,
                     math.ceil(min_long / (max(PH, PW) / 72.0)),
                     math.ceil(2160 / (min(PH, PW) / 72.0)))

    # 烘焙型补探针（多页取 max，避免照片页误降级）
    if page_type == "baked":
        probes = [p["page"] for p in sorted(scan["per"], key=lambda x: -x["chars"])[:3]]
        pr = text_visible_probe(doc, probes)
        meta["text_visible_diff_pct"] = pr[0] if pr else None
        meta["text_visible_probe_page"] = pr[1] if pr else None
        if pr and pr[0] < 0.3:
            page_type = "image"
            meta["page_type"] = "image"

    per_map = {p["page"]: p for p in scan["per"]}
    twins = []
    slot_total = 0
    for pno in ids:
        page = doc[pno]
        W, H = page.rect.width, page.rect.height
        d = page.get_text("dict")
        lines = []
        xs0, xs1 = [], []
        for blk in d.get("blocks", []):
            if blk.get("type") == 1:
                continue
            for ln in blk.get("lines", []):
                spans = [s for s in ln.get("spans", []) if s.get("text", "").strip()]
                if not spans:
                    continue
                x0 = min(s["bbox"][0] for s in spans)
                y0 = min(s["bbox"][1] for s in spans)
                x1 = max(s["bbox"][2] for s in spans)
                y1 = max(s["bbox"][3] for s in spans)
                xs0.append(x0); xs1.append(x1)
                lines.append(dict(
                    bbox=[round(v, 1) for v in (x0, y0, x1, y1)],
                    text="".join(s["text"] for s in spans),
                    n_chars=sum(len(s["text"].strip()) for s in spans),
                    fonts=list(dict.fromkeys(family_of(clean_font(s["font"])) for s in spans)),
                    sizes=sorted({round(s["size"], 1) for s in spans}),
                    colors=list(dict.fromkeys(hx(s.get("color")) for s in spans)),
                ))
        slot_total += len(lines)
        imgs = []
        for im in page.get_images(full=True):
            for r in page.get_image_rects(im[0]):
                eff = im[2] / (r.width / 72.0) if (im[2] and r.width) else None
                imgs.append(dict(xref=im[0], px=[im[2], im[3]],
                                 rect=[round(v, 1) for v in (r.x0, r.y0, r.x1, r.y1)],
                                 eff_dpi=round(eff) if (eff and eff < 10000) else None))
        p = per_map[pno]
        twins.append(dict(
            page=pno + 1, pno0=pno, canvas=[round(W, 1), round(H, 1)],
            morph=p["morph"], chars=p["chars"], cov=p["cov"],
            n_imgs=p["n_imgs"], big_imgs=p["big_imgs"],
            margin_l=round(statistics.median(xs0) / W * 100, 1) if xs0 else None,
            margin_r=round((W - statistics.median(xs1)) / W * 100, 1) if xs1 else None,
            lines=lines, images=imgs,
            j4_target_dpi=target_dpi,
            superres_factor=round(target_dpi / max(card["dpi"] or 150, 1), 2),
        ))
    return dict(source=str(source or ""), profile_key=Path(source or doc.name).stem.upper(),
                page_type=page_type, card=card, meta=meta, target_dpi=target_dpi,
                n_pages=doc.page_count, n_text_slots=slot_total, twins=twins)

def render_map_md(twin):
    """页面地图：全量型态序列、槽位统计、4K 资产需求。"""
    ts = twin["twins"]
    morph = Counter(t["morph"] for t in ts)
    c = twin["card"]
    lines = [
        f"# NG 数字孪生 · 全量逐页页面地图 (v2.16)",
        "",
        f"- **源刊**: `{twin['source']}` · 判型 `{twin['page_type']}` · 页数 **{twin['n_pages']}（全量，零采样）**",
        f"- **画布**: {c['page_pt'][0]}×{c['page_pt'][1]}pt · 源底图 DPI {c['dpi']} · "
        f"4K 目标 DPI **{twin['target_dpi']}**（superres 系数 ×{round(twin['target_dpi']/max(c['dpi'],1), 2)}）",
        f"- **文字行槽总数**: {twin['n_text_slots']}（平均 {round(twin['n_text_slots']/max(1,len(ts)),1)} 行/页）",
        f"- **型态配额（全量）**: " + ", ".join(f"{k}={v} ({round(v/len(ts)*100,1)}%)" for k, v in morph.most_common()),
        f"- **文本层可见性探针**: {twin['meta'].get('text_visible_diff_pct')}% (页 {twin['meta'].get('text_visible_probe_page')})",
        "",
        "## 逐页序列（页码 / 型态 / 字符 / 覆盖 / 行槽 / 页边距 L-R / 底图有效DPI）",
        "",
        "| 页 | 型态 | chars | cov | 行槽 | L% | R% | 底图DPI |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for t in ts:
        dpis = [i["eff_dpi"] for i in t["images"] if i["eff_dpi"]]
        lines.append(f"| {t['page']} | {t['morph']} | {t['chars']} | {t['cov']} | "
                     f"{len(t['lines'])} | {t['margin_l']} | {t['margin_r']} | "
                     f"{int(statistics.median(dpis)) if dpis else '-'} |")
    lines += ["", "## 完全复刻契约", "",
              "- 固定设计层：整页烘焙位图底版（1:1 Form XObject）+ 画布 + 页序 + 字号/字重/基线",
              "- 可动槽位：仅 `lines` 中的文字行槽；覆盖式替换（精确中位色 + WCAG 择优 + CJK 返回值检查）",
              "- 验收：`exact_replication.verify(base, out, masks, matrix=2.0, pad_px=3)` → `verdict=PASS` 且 `worst_outside_change_ratio=0.0`",
              "- 超分前置：源底图 150DPI 低于 4K 目标，复刻前须跑 `superres.sh 4x`（150→600DPI 等效）",
              ""]
    return "\n".join(lines)

def write_manifest(twin, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    (out / "twin_manifest.json").write_text(json.dumps(twin, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "twin_map.md").write_text(render_map_md(twin), encoding="utf-8")
    return out / "twin_manifest.json", out / "twin_map.md"

# --------------------------------------------------------------------------
# 覆盖式文字槽替换（v2.14 铁律 3：容量预判先于覆盖，失败零落盘）
# --------------------------------------------------------------------------
def fit_size(text, inner, start_size, font):
    """先算 text 能否落入 inner，再动手覆盖；返回可用字号或 None。
    PyMuPDF insert_textbox 行高约 1.2×字号，空间不足时静默返回负值——
    若先画覆盖矩形再试排，会造成「覆盖已落、文字未落、mask 未登记」的槽位外漂移。"""
    # 实测 china-s 在 insert_textbox 中行高约 1.6×字号（Latin helv 约 1.2×），
    # 容量预判必须更保守，否则「覆盖已画、文字静默失败」制造槽位外漂移。
    lh = 1.7 if font == "china-s" else 1.25
    for s in (start_size, start_size * 0.85, start_size * 0.72, 6.0, 5.0, 4.0):
        if s < 3.5:
            break
        w = fitz.get_text_length(text, fontname=font, fontsize=s)
        lines = max(1, math.ceil(w / max(1.0, inner.width)))
        if s * lh * lines <= inner.height:
            return s
    return None

def replace_slots(base_pdf, out_pdf, pack, matrix=2.0, pad_px=3, verify_json=None):
    doc = fitz.open(base_pdf)
    masks = {}
    applied = 0
    skipped = 0
    for key, items in pack.items():
        pno = int(key)
        if not (1 <= pno <= doc.page_count):
            continue
        page = doc[pno - 1]
        mask_rects = []
        for it in items:
            b = it["bbox"]
            rect = fitz.Rect(b[0] - 0.6, b[1] - 0.6, b[2] + 0.6, b[3] + 0.8)
            inner = fitz.Rect(rect.x0 + 0.2, rect.y0 + 0.05, rect.x1 - 0.2, rect.y1 - 0.05)
            text = str(it["text"])
            cjk = any(ord(ch) > 127 for ch in text)
            font = "china-s" if cjk else "helv"
            size = fit_size(text, inner, float(it.get("size") or 9.0), font)
            if size is None:
                skipped += 1
                continue  # 容量不足：不覆盖、不写入，设计层零触碰
            med_f, med_rgb = page_median_color(page, rect)
            ink, _ = best_text_color(med_rgb)
            page.draw_rect(rect, color=None, fill=med_f, overlay=True)
            spare = page.insert_textbox(inner, text, fontname=font, fontsize=size,
                                        color=ink, align=0)
            if spare < 0:
                skipped += 1
                continue
            mask_rects.append(fitz.Rect(rect.x0 - 0.4, rect.y0 - 0.4, rect.x1 + 0.4, rect.y1 + 1.0))
            applied += 1
        if mask_rects:
            masks[pno] = mask_rects
    doc.save(out_pdf, garbage=3, deflate=True)
    doc.close()
    rep = verify(base_pdf, out_pdf, masks, matrix=matrix, pad_px=pad_px, out_json=verify_json)
    rep["applied_slots"] = applied
    rep["skipped_slots"] = skipped
    return rep

def demo_pack(manifest_path, pages):
    """从全量孪生模型自动构造演示内容包：选每页最长行槽替换中文验证句。"""
    m = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    by_page = {t["page"]: t for t in m["twins"]}
    pack = {}
    for p in pages:
        t = by_page.get(p)
        if not t or not t["lines"]:
            continue
        line = max(t["lines"], key=lambda x: x["n_chars"])
        # 短句适配窄图注槽；中文行高 1.2x，长句在 93pt 宽槽位会静默失败
        pack[str(p)] = [dict(bbox=line["bbox"], size=(line["sizes"][0] if line["sizes"] else 9.0),
                             text="数字孪生验证")]
    return pack

# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="烘焙底图型期刊全量数字孪生与完全复刻 (v2.16)")
    ap.add_argument("--scan", help="源刊 PDF：全量逐页建模模式")
    ap.add_argument("--replicate", help="源刊 PDF：1:1 底版 + 覆盖式替换模式")
    ap.add_argument("--pack", help="内容槽位 JSON（与 --replicate 配合）")
    ap.add_argument("--demo-pages", help="演示页码逗号分隔（如 1,10,47），自动生成 pack")
    ap.add_argument("--manifest", help="已生成的 twin_manifest.json（--demo-pages 用）")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--min-long", type=int, default=3840)
    args = ap.parse_args()

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    if args.scan:
        doc = fitz.open(args.scan)
        twin = build_twin(doc, min_long=args.min_long, source=args.scan)
        doc.close()
        j, md = write_manifest(twin, out)
        print(f"== 数字孪生全量建模 · {Path(args.scan).name}")
        print(f"  判型 {twin['page_type']} · 全量 {twin['n_pages']} 页 · 文字行槽 {twin['n_text_slots']} · "
              f"4K 目标 {twin['target_dpi']}dpi (×{round(twin['target_dpi']/max(twin['card']['dpi'],1),2)})")
        print(f"  型态 {dict(Counter(t['morph'] for t in twin['twins']))}")
        print(f"  输出 {j} + {md}")
    elif args.replicate:
        base = out / "base_1to1.pdf"
        final = out / "replicated.pdf"
        replicate_1to1(args.replicate, str(base))
        if args.pack:
            pack = json.loads(Path(args.pack).read_text(encoding="utf-8"))
        elif args.demo_pages:
            mf = args.manifest or (out / "twin_manifest.json")
            if not Path(mf).exists():
                print("FAIL: --demo-pages 需先运行 --scan 生成 twin_manifest.json", file=sys.stderr)
                sys.exit(2)
            pages = [int(x) for x in args.demo_pages.split(",") if x.strip()]
            pack = demo_pack(mf, pages)
        else:
            print("FAIL: --replicate 需给 --pack 或 --demo-pages", file=sys.stderr)
            sys.exit(2)
        (out / "slots_applied.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
        rep = replace_slots(str(base), str(final), pack, verify_json=str(out / "verify.json"))
        s = rep["summary"]
        print(f"== 完全复刻 · {Path(args.replicate).name}")
        print(f"  应用槽位 {rep['applied_slots']} · 验收 {s['verdict']} · "
              f"worst_outside={s['worst_outside_change_ratio']} · "
              f"未改动页相同={s['untouched_pages_identical']}")
    else:
        ap.error("需指定 --scan 或 --replicate")
    sys.exit(0)

if __name__ == "__main__":
    main()
