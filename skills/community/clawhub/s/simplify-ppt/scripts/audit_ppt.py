# -*- coding: utf-8 -*-
"""审计 PPT 的“AI 味”：字体数、颜色数、圆角框、渐变、阴影、emoji、套话等。

用法:
    python3 audit_ppt.py deck.pptx            # Markdown 报告
    python3 audit_ppt.py deck.pptx --json     # JSON（供程序消费）
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from common import (BUZZWORDS, EMOJI_RE, ROUND_GEOMS, fill_kind, fill_rgb,
                    has_text, is_fullbleed, iter_shapes, line_rgb, lum,
                    original_dark_bg, run_font_names, run_rgb, sat, get_prst)

_ASSET_HASHES = set()
for _p in (Path(__file__).resolve().parent.parent / "assets").glob("bg-ink-*.png"):
    _ASSET_HASHES.add(hashlib.sha1(_p.read_bytes()).hexdigest())


def is_ink_asset(sh):
    try:
        return hashlib.sha1(sh.image.blob).hexdigest() in _ASSET_HASHES
    except Exception:
        return False


def audit_slide(slide, sw, sh_h, idx):
    fonts, colors = Counter(), Counter()
    gradients = shadows = rounded = boxed_text = decor = fullbleed_pic = 0
    emojis, buzz = [], []
    centered = paragraphs = 0
    rounded_names, boxed_names = [], []
    ink_bg = False

    # 背景
    bg_kind = "NONE"
    try:
        t = slide.background.fill.type
        bg_kind = str(t).split(" ")[0] if t is not None else "NONE"
    except Exception:
        pass

    for sh in iter_shapes(slide.shapes):
        st = sh.shape_type
        # 全幅图片（图片背景）；技能自带的水墨素材视为合规
        if st == MSO_SHAPE_TYPE.PICTURE and is_fullbleed(sh, sw, sh_h):
            if is_ink_asset(sh):
                ink_bg = True
            else:
                fullbleed_pic += 1
        # 填充/线条颜色与渐变
        fk = fill_kind(sh)
        if fk == "GRADIENT":
            gradients += 1
        c = fill_rgb(sh)
        if c:
            colors["%02X%02X%02X" % c] += 1
        lc = line_rgb(sh)
        if lc:
            colors["%02X%02X%02X" % lc] += 1
        # 阴影等效果
        try:
            spPr = sh._element.spPr
            eff = spPr.find(qn("a:effectLst"))
            if eff is not None and len(eff):
                shadows += 1
        except Exception:
            pass
        # 圆角
        prst = get_prst(sh)
        if prst in ROUND_GEOMS:
            rounded += 1
            rounded_names.append(sh.name)
            if has_text(sh):
                boxed_text += 1
                boxed_names.append(sh.name)
        elif has_text(sh) and (fk == "SOLID" or lc is not None):
            boxed_text += 1
            boxed_names.append(sh.name)
        # 无文字装饰形状
        if (st == MSO_SHAPE_TYPE.AUTO_SHAPE and not has_text(sh)
                and not is_fullbleed(sh, sw, sh_h)):
            decor += 1
        # 文本
        if has_text(sh):
            for p in sh.text_frame.paragraphs:
                if p.text.strip():
                    paragraphs += 1
                    if str(p.alignment) == "CENTER (2)":
                        centered += 1
                for r in p.runs:
                    for name in run_font_names(r):
                        fonts[name] += 1
                    rc = run_rgb(r)
                    if rc:
                        colors["%02X%02X%02X" % rc] += 1
                    emojis.extend(EMOJI_RE.findall(r.text))
        # 表格
        if getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for cell in row.cells:
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            for name in run_font_names(r):
                                fonts[name] += 1
                    emojis.extend(EMOJI_RE.findall(cell.text))

    text_all = "\n".join(sh.text_frame.text for sh in iter_shapes(slide.shapes)
                         if has_text(sh))
    low = text_all.lower()
    buzz = [w for w in BUZZWORDS if w.lower() in low]

    chromatic = sum(1 for h in colors
                    if sat(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))) > 30)
    flags = []
    if len(fonts) > 3:
        flags.append("字体超过3种(%d)" % len(fonts))
    if chromatic > 3:
        flags.append("彩色超过3种(%d)" % chromatic)
    if gradients:
        flags.append("渐变x%d" % gradients)
    if rounded:
        flags.append("圆角/切角框x%d" % rounded)
    if boxed_text:
        flags.append("带框文字x%d" % boxed_text)
    if shadows:
        flags.append("阴影/特效x%d" % shadows)
    if emojis:
        flags.append("emoji x%d" % len(emojis))
    if decor:
        flags.append("无文字装饰形状x%d" % decor)
    if fullbleed_pic:
        flags.append("全幅图片背景")
    if bg_kind == "GRADIENT":
        flags.append("渐变背景")
    if buzz:
        flags.append("AI套话: " + "、".join(buzz[:6]))
    if paragraphs and centered / paragraphs > 0.6:
        flags.append("大段居中文字")

    score = (2 * (len(fonts) > 3) + 2 * (chromatic > 3) + 2 * gradients
             + 3 * rounded + 2 * boxed_text + shadows + len(emojis)
             + decor + 2 * fullbleed_pic + 2 * (bg_kind == "GRADIENT")
             + len(buzz) + 2 * (paragraphs and centered / paragraphs > 0.6))
    return {
        "slide": idx + 1,
        "fonts": dict(fonts), "font_count": len(fonts),
        "colors": dict(colors), "color_count": len(colors),
        "chromatic_count": chromatic,
        "gradients": gradients, "shadows": shadows,
        "rounded": rounded, "rounded_names": rounded_names,
        "boxed_text": boxed_text, "boxed_names": boxed_names,
        "decor": decor, "fullbleed_pic": fullbleed_pic,
        "bg_kind": bg_kind, "ink_bg": ink_bg,
        "dark_bg": original_dark_bg(slide, sw, sh_h),
        "emojis": emojis, "buzzwords": buzz,
        "centered_ratio": round(centered / paragraphs, 2) if paragraphs else 0,
        "flags": flags, "ai_score": score,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    prs = Presentation(args.input)
    sw, sh_h = prs.slide_width, prs.slide_height
    slides = [audit_slide(s, sw, sh_h, i) for i, s in enumerate(prs.slides)]
    total = sum(s["ai_score"] for s in slides)

    if args.json:
        print(json.dumps({"file": args.input, "total_ai_score": total,
                          "slides": slides}, ensure_ascii=False, indent=2))
        return

    print("# AI 味审计报告: %s" % args.input)
    print("总分 %d（越高越“AI”；0 = 干净）\n" % total)
    for s in slides:
        print("## 第 %d 页  [AI味 %d]" % (s["slide"], s["ai_score"]))
        print("- 字体 %d 种: %s" % (s["font_count"], ", ".join(s["fonts"]) or "(继承主题)"))
        print("- 颜色 %d 种（彩色 %d）%s" % (s["color_count"], s["chromatic_count"],
                                          "；水墨背景 ✓" if s["ink_bg"] else ""))
        if s["flags"]:
            print("- ⚠ " + "；".join(s["flags"]))
        else:
            print("- ✓ 未发现明显 AI 味")
        print()


if __name__ == "__main__":
    sys.exit(main())
