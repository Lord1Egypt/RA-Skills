#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""打印前体检：只读分析 PDF，不改写任何文件。

用途：考研/小学试卷、讲义、资料的"打印优化"第一步——先知道这份东西怎么打最省纸、
怎么打不糊、答案在哪、缩到 A4 会不会看不清。改写（A4 统一、抽答案页、两页拼一张）
交给 pdf 技能做，本脚本只出参数单，不缝不拆不压。

用法：
    python print_prep.py check "卷子.pdf"
    python print_prep.py check "D:\\资料\\" --per-sheet 2 --duplex --json

零第三方依赖；纯标准库解析 PDF 结构。
"""
import argparse
import glob
import json
import math
import os
import re
import sys

PT2MM = 25.4 / 72.0
A4_LONG = 297.0

# 常见纸型（短边, 长边），单位 mm
PAPERS = (
    ("A4", 210.0, 297.0),
    ("A3", 297.0, 420.0),
    ("A2", 420.0, 594.0),
    ("B4", 250.0, 353.0),
    ("8K", 270.0, 390.0),
    ("16K", 195.0, 270.0),
    ("Letter", 215.9, 279.4),
)

ANS_WORDS = ("参考答案", "答案与解析", "答案", "解析", "评分标准", "参考解答")


def _pages(b):
    hits = len(re.findall(rb"/Type\s*/Page[^s]", b))
    counts = [int(x) for x in re.findall(rb"/Count\s+(\d+)", b)]
    if hits:
        return hits, "high"
    if counts:
        return max(counts), "medium"
    return 0, "low"


def _mediabox(b):
    m = re.search(rb"/MediaBox\s*\[\s*([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s*\]", b)
    if not m:
        return None
    x0, y0, x1, y1 = (float(v) for v in m.groups())
    return (round(abs(x1 - x0) * PT2MM, 1), round(abs(y1 - y0) * PT2MM, 1))


def _paper(size):
    """按最接近的纸型命名（扫描件常带 5–12mm 边距，容差放宽），返回 (纸型名, 相对 A4 的缩放百分比)"""
    if not size:
        return "未知", None
    short, long_ = min(size), max(size)
    best, best_d = "非标准", 1e9
    for n, s, l in PAPERS:
        d = abs(short - s) + abs(long_ - l)
        if d < best_d:
            best, best_d = n, d
    if best_d > 25:
        best = "非标准"
    if best == "A4":
        return "A4", 100
    pct = int(round(A4_LONG / long_ * 100))
    return best, pct


def _text_layer(b):
    return b.count(b"/Font") > 0 or b.count(b"/ToUnicode") > 0


def _answer_hint(b, path):
    """文件名最可靠；有文字层再在文件尾找关键词。"""
    name = os.path.basename(path).lower()
    for kw in ("答案", "解析", "answer", "key"):
        if kw in name:
            return "本文件就是答案解析（按文件名判断）"
    if not _text_layer(b):
        return None
    if any(kw.encode("utf-8") in b[-200000:] for kw in ANS_WORDS):
        return "末段疑似含答案解析（未逐页定位）"
    return "未发现明显的答案段落"


# ---------- 水印：先认类型，再决定能不能安全下手 ----------

TEXT_OPS = re.compile(rb"\(([^()\\]{2,40})\)\s*Tj")


def _streams(b):
    """把 FlateDecode 流解出来，供水印检测用。解不开就跳过。"""
    import zlib
    out = []
    # (?<!end) 很关键：否则 "endstream\n" 里的 "stream\n" 会被当成流开始
    for m in re.finditer(rb"(?<!end)stream\r?\n", b):
        start = m.end()
        end = b.find(b"endstream", start)
        if end < 0 or end - start > 8_000_000:
            continue
        raw = b[start:end]
        try:
            out.append(zlib.decompress(raw))
        except Exception:
            try:
                out.append(zlib.decompressobj().decompress(raw))
            except Exception:
                continue
    return out


def scan_watermark(path):
    """检测跨页反复出现的文字串（典型文字水印）。"""
    b = open(path, "rb").read()
    streams = _streams(b)
    counts, where = {}, {}
    for idx, s in enumerate(streams):
        for m in TEXT_OPS.finditer(s):
            t = m.group(1).decode("utf-8", "ignore").strip()
            if not t or t.isdigit():
                continue
            counts[t] = counts.get(t, 0) + 1
            where.setdefault(t, set()).add(idx)
    pages = _pages(b)[0] or 1
    hits = [(t, c, len(where[t])) for t, c in counts.items()
            if c >= max(2, pages) or (pages > 1 and len(where[t]) >= 2)]
    hits.sort(key=lambda x: -x[1])
    return {
        "file": os.path.basename(path),
        "text_streams": len(streams),
        "suspects": [{"text": t[:30], "repeat": c, "across_streams": n} for t, c, n in hits[:8]],
        "verdict": ("发现跨页重复文字，疑似文字型水印" if hits else
                    "未发现重复文字水印（可能是图片水印、或本来就没有）"),
    }


def strip_footer(path, mm=10, out=None):
    """裁掉底边——页脚水印最常见的位置。

    只改 MediaBox 的上界数字，并保持字符数完全一致：不移动任何字节，xref 不会失效。
    正文不动；裁多少由用户给，默认 10mm。只处理底边，斜纹压正文的不碰。
    """
    b = open(path, "rb").read()
    cut = mm * 72.0 / 25.4
    box_re = re.compile(rb"/MediaBox\s*\[\s*([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s+([\d\.\-]+)\s*\]")
    state = {"patched": 0, "failed": 0}

    def fix(m):
        y1s = m.group(4)
        y1 = float(y1s)
        dec = len(y1s.split(b".")[1]) if b"." in y1s else 0
        new = y1 - cut
        cand = ("%.*f" % (dec, new)).encode()
        if len(cand) != len(y1s) or new <= 60:
            state["failed"] += 1
            return m.group(0)
        state["patched"] += 1
        head = m.group(0)[:m.start(4) - m.start(0)]
        tail = m.group(0)[m.end(4) - m.start(0):]
        return head + cand + tail

    out_b = box_re.sub(fix, b)
    if state["patched"] == 0:
        return {"ok": False, "reason": "找不到可改的 MediaBox（可能压进对象流了），这份处理不了"}
    target = out or os.path.splitext(path)[0] + "_clean.pdf"
    open(target, "wb").write(out_b)
    rot = len(re.findall(rb"/Rotate\s*(?:90|270|-\s*90)", b))
    warn = "只裁了底边；斜纹压正文的图片水印没动，请打开确认没裁到题目"
    if rot:
        warn += "；注意这份有 %d 处旋转页，裁掉的可能是侧边而不是底边，务必打开看一眼" % rot
    return {"ok": True, "out": target, "mm": mm, "boxes_patched": state["patched"],
            "boxes_skipped": state["failed"], "rotated_pages": rot,
            "note": warn}


def check(path, per_sheet=1, duplex=False):
    b = open(path, "rb").read()
    pages, conf = _pages(b)
    size = _mediabox(b)
    paper, scale = _paper(size)
    text = _text_layer(b)
    per_sheet = max(1, min(4, int(per_sheet)))

    sheets = math.ceil(pages / per_sheet) if pages else 0
    papers = math.ceil(sheets / 2) if (duplex and sheets) else sheets

    notes = []
    if conf != "high":
        notes.append("页数按页树估算（PDF 结构被压缩），打印前用阅读器核对一次")
    label = paper if paper != "非标准" else "原页面(%.0f×%.0fmm)" % (min(size), max(size)) if size else "原页面"
    if paper != "A4" and scale:
        if scale >= 90:
            notes.append("原页面比 A4 略长，缩到 A4 约 %d%%，字号会略小" % scale)
        elif 60 <= scale < 90:
            notes.append("原页面是 %s，缩到 A4 只有 %d%%——小题容易看不清，建议直接按原尺寸打" % (label, scale))
        else:
            notes.append("原页面是 %s，缩到 A4 只剩 %d%%，别硬塞；按原尺寸打或双拼" % (label, scale))
    if not text:
        notes.append("纯图（扫描件）：放大易糊，按 100% 打，不要缩放")
        if per_sheet > 1:
            notes.append("扫描件又拼页会糊上加小，扫描件只建议每张 1 页")
    elif per_sheet > 1:
        notes.append("%d 页拼 1 张纸后字会变小，小学低年级慎用" % per_sheet)

    return {
        "file": os.path.basename(path),
        "path": os.path.abspath(path),
        "pages": pages or None,
        "pages_confidence": conf,
        "page_size_mm": size,
        "paper": paper,
        "a4_scale_pct": scale,
        "text_layer": text,
        "print_advice": {
            "per_sheet": per_sheet,
            "duplex": duplex,
            "sheets": sheets or None,
            "papers_estimate": papers or None,
            "scale": ("100%（扫描件，不要缩放）" if not text else "100%（文字版，缩放不糊）"),
        },
        "answer_hint": _answer_hint(b, path),
        "notes": notes,
    }


def render(r):
    pa = r["print_advice"]
    size = "%.1f × %.1f mm" % r["page_size_mm"] if r["page_size_mm"] else "未知"
    if pa["sheets"]:
        纸张 = "%d 页纸面" % pa["sheets"] + ("→ 双面约 %d 张纸" % pa["papers_estimate"] if pa["duplex"] else "（单面）")
    else:
        纸张 = "未识别"
    lines = [
        "文件：%s" % r["file"],
        "页数：%s（依据：%s）" % (r["pages"] or "未识别", r["pages_confidence"]),
        "页面：%s（%s）" % (size, r["paper"]),
        "类型：%s" % ("文字版（可搜索、缩放不糊）" if r["text_layer"] else "扫描版（纯图，放大易糊）"),
        "用纸：每张 %d 页｜%s" % (pa["per_sheet"], 纸张),
        "缩放：%s" % pa["scale"],
        "答案：%s" % (r["answer_hint"] or "扫描件，看不出答案在哪，需目视"),
    ]
    for n in r["notes"]:
        lines.append("注意：%s" % n)
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="打印前体检（只读）")
    ap.add_argument("target", help="PDF 文件或目录")
    ap.add_argument("--per-sheet", type=int, default=1, help="每张纸放几页：1/2/4")
    ap.add_argument("--duplex", action="store_true", help="按双面估算用纸")
    ap.add_argument("--watermark", action="store_true", help="只检测疑似水印，不动文件")
    ap.add_argument("--strip-footer", type=float, default=0, metavar="MM",
                    help="裁掉底边多少毫米（页脚水印用），输出 *_clean.pdf")
    ap.add_argument("--out", default="", help="--strip-footer 的输出路径")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if os.path.isdir(a.target):
        files = sorted(glob.glob(os.path.join(a.target, "*.pdf")))
    else:
        files = [a.target]
    if not files:
        print("没找到 PDF。", file=sys.stderr)
        return 2

    if a.strip_footer:
        res = [strip_footer(f, a.strip_footer, a.out if len(files) == 1 else None) for f in files]
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            for r in res:
                if r.get("ok"):
                    print("已裁底边 %smm：%s\n  改动 %d 处页面框，%d 处跳过\n  输出：%s\n  %s" % (
                        r["mm"], os.path.basename(r["out"]), r["boxes_patched"],
                        r["boxes_skipped"], r["out"], r["note"]))
                else:
                    print("处理不了：%s" % r["reason"])
        return 0

    if a.watermark:
        res = [scan_watermark(f) for f in files]
        if a.json:
            print(json.dumps(res if len(res) > 1 else res[0], ensure_ascii=False, indent=1))
        else:
            for r in res:
                print("文件：%s\n结论：%s" % (r["file"], r["verdict"]))
                for s in r["suspects"]:
                    print("  疑似：%s（出现 %d 次，跨 %d 个内容流）" % (s["text"], s["repeat"], s["across_streams"]))
        return 0

    out = [check(f, a.per_sheet, a.duplex) for f in files]
    if a.json:
        print(json.dumps(out if len(out) > 1 else out[0], ensure_ascii=False, indent=1))
    else:
        for i, r in enumerate(out):
            if i:
                print("-" * 46)
            print(render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
