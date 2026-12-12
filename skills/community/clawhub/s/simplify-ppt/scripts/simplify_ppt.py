# -*- coding: utf-8 -*-
"""Simplify PPT 主脚本：一键去除 AI 生成 PPT 的“AI 味”。

三条硬规则：
  1. 背景 → Claude 配色纯色 或 水墨风图片（assets/）
  2. 每页字体 ≤ 3 种（默认归一为：衬线标题 + 无衬线正文 + 等宽代码）
  3. 文字能不用框就不用框；必须用框时一律直角，绝不用圆角

用法示例:
  python3 simplify_ppt.py deck.pptx -o clean.pptx
  python3 simplify_ppt.py deck.pptx -o clean.pptx --bg solid --boxes square
  python3 simplify_ppt.py deck.pptx -o clean.pptx --font-scheme cn-safe --slides 1-5
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn

from common import (EMOJI_BULLET, EMOJI_RE, FONT_SCHEMES, PALETTE, ROUND_GEOMS,
                    add_bg_picture, fill_kind, fill_rgb, get_prst, has_text,
                    hex_rgb, is_fullbleed, is_mono_name, is_title_shape,
                    iter_shapes, line_rgb, lum, map_fill_color,
                    map_line_color, map_text_color, original_dark_bg,
                    parse_slide_selector, remove_effects, remove_shape,
                    run_font_names, run_rgb, set_rect_geom, set_run_font,
                    set_solid_bg, shape_max_pt, update_theme_colors,
                    update_theme_fonts)

SKILL_DIR = Path(__file__).resolve().parent.parent


def iter_text_frames(sh):
    if has_text(sh) or (getattr(sh, "has_text_frame", False) and sh.has_text_frame):
        yield sh.text_frame
    if getattr(sh, "has_table", False) and sh.has_table:
        for row in sh.table.rows:
            for cell in row.cells:
                yield cell.text_frame


def scheme_val(run):
    rPr = run._r.find(qn("a:rPr"))
    if rPr is None:
        return None
    sf = rPr.find(qn("a:solidFill"))
    if sf is None:
        return None
    sc = sf.find(qn("a:schemeClr"))
    return sc.get("val") if sc is not None else None


def gradient_first_rgb(sh):
    try:
        stops = sh.fill.gradient_stops
        if len(stops):
            return tuple(stops[0].color.rgb)
    except Exception:
        pass
    return None


def tidy(text):
    text = re.sub(r" {2,}", " ", text)
    return text


def main():
    ap = argparse.ArgumentParser(description="去除 PPT 的 AI 味")
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--bg", choices=["mixed", "solid", "ink-light", "ink-dark", "keep"],
                    default="mixed", help="mixed=封面/节页水墨+内容页纯色+原深色页深水墨")
    ap.add_argument("--solid-hex", default=PALETTE["canvas"], help="纯色背景色值")
    ap.add_argument("--ink-light", default=str(SKILL_DIR / "assets/bg-ink-light.png"))
    ap.add_argument("--ink-dark", default=str(SKILL_DIR / "assets/bg-ink-dark.png"))
    ap.add_argument("--boxes", choices=["strip", "square", "keep"], default="strip",
                    help="strip=文字去框去底；square=保留框但直角+Claude浅色；keep=仅圆角改直角")
    ap.add_argument("--fonts", choices=["normalize", "cap", "keep"], default="normalize",
                    help="normalize=衬线标题+无衬线正文；cap=仅超限时替换多余字体")
    ap.add_argument("--font-scheme", choices=list(FONT_SCHEMES), default="cn-serif")
    ap.add_argument("--title-font", default=None)
    ap.add_argument("--body-font", default=None)
    ap.add_argument("--mono-font", default=None)
    ap.add_argument("--max-fonts", type=int, default=3)
    ap.add_argument("--keep-decor", action="store_true", help="保留无文字装饰形状")
    ap.add_argument("--keep-emoji", action="store_true")
    ap.add_argument("--keep-colors", action="store_true")
    ap.add_argument("--slides", default=None, help="页码选择，如 1,3,5-7")
    ap.add_argument("--report", default=None, help="输出 JSON 改动报告")
    args = ap.parse_args()

    title_font = args.title_font or FONT_SCHEMES[args.font_scheme][0]
    body_font = args.body_font or FONT_SCHEMES[args.font_scheme][1]
    mono_font = args.mono_font or FONT_SCHEMES[args.font_scheme][2]

    if args.bg in ("mixed", "ink-light") and not Path(args.ink_light).exists():
        sys.exit("缺少水墨背景素材: %s（可运行 make_backgrounds.py 生成）" % args.ink_light)
    if args.bg in ("mixed", "ink-dark") and not Path(args.ink_dark).exists():
        sys.exit("缺少水墨背景素材: %s（可运行 make_backgrounds.py 生成）" % args.ink_dark)

    prs = Presentation(args.input)
    sw, sh_h = prs.slide_width, prs.slide_height
    selected = parse_slide_selector(args.slides, len(prs.slides))
    report = []

    for idx, slide in enumerate(prs.slides):
        if idx not in selected:
            continue
        rep = {"slide": idx + 1, "bg": None, "shapes_removed": 0, "boxes_stripped": 0,
               "rounded_fixed": 0, "gradients_fixed": 0, "effects_removed": 0,
               "runs_recolored": 0, "runs_refonted": 0, "emoji_removed": 0}
        orig_dark = original_dark_bg(slide, sw, sh_h)

        # ---------- 1. 背景 ----------
        layout_name = (slide.slide_layout.name or "").lower()
        is_cover = idx == 0 or any(k in layout_name for k in
                                   ("title", "section", "标题", "节", "封面"))
        if args.bg == "keep":
            mode = "keep"
        elif args.bg == "mixed":
            mode = "ink-dark" if orig_dark else ("ink-light" if is_cover else "solid")
        else:
            mode = args.bg
        final_dark = (mode == "ink-dark") or (mode == "keep" and orig_dark) \
            or (mode == "solid" and lum(hex_rgb(args.solid_hex)) < 100)

        if mode != "keep":
            for sh in list(slide.shapes):
                if is_fullbleed(sh, sw, sh_h) and not has_text(sh) and \
                        sh.shape_type in (MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.AUTO_SHAPE):
                    remove_shape(sh)
                    rep["shapes_removed"] += 1
            if mode == "solid":
                set_solid_bg(slide, args.solid_hex)
            else:
                set_solid_bg(slide, PALETTE["ink"] if mode == "ink-dark" else PALETTE["canvas"])
                add_bg_picture(slide, sw, sh_h,
                               args.ink_dark if mode == "ink-dark" else args.ink_light)
        rep["bg"] = mode

        # ---------- 2. 形状：去特效 / 框 / 圆角 / 渐变 / 装饰 ----------
        for sh in list(iter_shapes(slide.shapes)):
            st = sh.shape_type
            if st == MSO_SHAPE_TYPE.GROUP:
                continue
            if remove_effects(sh):
                rep["effects_removed"] += 1

            prst = get_prst(sh)
            if prst in ROUND_GEOMS:
                set_rect_geom(sh)
                rep["rounded_fixed"] += 1

            is_boxish = st in (MSO_SHAPE_TYPE.AUTO_SHAPE, MSO_SHAPE_TYPE.TEXT_BOX,
                               MSO_SHAPE_TYPE.PLACEHOLDER)
            # 无文字装饰形状（不含连接符/图片/表格/图表/占位符）
            if (not args.keep_decor and is_boxish and not has_text(sh)
                    and st != MSO_SHAPE_TYPE.PLACEHOLDER):
                remove_shape(sh)
                rep["shapes_removed"] += 1
                continue

            fk = fill_kind(sh)
            if has_text(sh) and is_boxish:
                if args.boxes == "strip":
                    sh.fill.background()
                    sh.line.fill.background()
                    try:  # 框没了，文字从区域顶端开始排，不再垂直居中悬浮
                        sh.text_frame.vertical_anchor = MSO_ANCHOR.TOP
                    except Exception:
                        pass
                    rep["boxes_stripped"] += 1
                elif args.boxes == "square":
                    if fk == "GRADIENT":
                        base = gradient_first_rgb(sh)
                        sh.fill.solid()
                        sh.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(base, final_dark)))
                        rep["gradients_fixed"] += 1
                    elif fk == "SOLID":
                        sh.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(fill_rgb(sh), final_dark)))
                    elif fk in ("PICTURE", "PATTERNED"):
                        sh.fill.solid()
                        sh.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(None, final_dark)))
                        rep["gradients_fixed"] += 1
                    if line_rgb(sh) is not None:
                        sh.line.color.rgb = RGBColor(*hex_rgb(map_line_color(None, final_dark)))
                else:  # keep：仅保证直角，渐变仍压平
                    if fk == "GRADIENT":
                        base = gradient_first_rgb(sh)
                        sh.fill.solid()
                        sh.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(base, final_dark)))
                        rep["gradients_fixed"] += 1
            elif fk == "GRADIENT":  # 保留下来的非文字形状
                base = gradient_first_rgb(sh)
                sh.fill.solid()
                sh.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(base, final_dark)))
                rep["gradients_fixed"] += 1

            # 表格单元格底色
            if getattr(sh, "has_table", False) and sh.has_table and not args.keep_colors:
                for row in sh.table.rows:
                    for cell in row.cells:
                        try:
                            t = cell.fill.type
                            if t is not None and str(t) == "SOLID (1)":
                                cell.fill.fore_color.rgb = RGBColor(*hex_rgb(
                                    map_fill_color(tuple(cell.fill.fore_color.rgb), final_dark)))
                            elif t is not None and str(t) == "GRADIENT (3)":
                                cell.fill.solid()
                                cell.fill.fore_color.rgb = RGBColor(*hex_rgb(map_fill_color(None, final_dark)))
                        except Exception:
                            pass

        # ---------- 3. 文字颜色 ----------
        if not args.keep_colors:
            for sh in iter_shapes(slide.shapes):
                for tf in iter_text_frames(sh):
                    for p in tf.paragraphs:
                        for r in p.runs:
                            rgb = run_rgb(r)
                            sv = scheme_val(r)
                            large = is_title_shape(sh, slide) or (r.font.size is not None and r.font.size.pt >= 28)
                            if rgb is not None:
                                new = map_text_color(rgb, final_dark, large)
                            elif sv is not None:
                                if sv.startswith("accent"):
                                    neutral = PALETTE["canvas"] if final_dark else PALETTE["ink"]
                                    new = neutral if large else (PALETTE["clay"] if final_dark else PALETTE["clay_deep"])
                                elif sv in ("lt1", "lt2", "bg1", "bg2"):
                                    new = PALETTE["ink"] if not final_dark else PALETTE["canvas"]
                                else:
                                    new = PALETTE["canvas"] if final_dark else PALETTE["ink"]
                            else:
                                continue
                            r.font.color.rgb = RGBColor(*hex_rgb(new))
                            rep["runs_recolored"] += 1
                # 连接符/保留形状的线条
                if sh.shape_type == MSO_SHAPE_TYPE.LINE or (
                        line_rgb(sh) is not None and not has_text(sh)):
                    try:
                        sh.line.color.rgb = RGBColor(*hex_rgb(map_line_color(None, final_dark)))
                    except Exception:
                        pass

        # ---------- 4. 字体 ----------
        if args.fonts == "normalize":
            for sh in iter_shapes(slide.shapes):
                titleish = is_title_shape(sh, slide) or shape_max_pt(sh) >= 28
                for tf in iter_text_frames(sh):
                    for p in tf.paragraphs:
                        for r in p.runs:
                            names = run_font_names(r)
                            if any(is_mono_name(n) for n in names):
                                face = mono_font
                            elif titleish:
                                face = title_font
                            else:
                                face = body_font
                            set_run_font(r, face)
                            rep["runs_refonted"] += 1
        elif args.fonts == "cap":
            freq = Counter()
            for sh in iter_shapes(slide.shapes):
                for tf in iter_text_frames(sh):
                    for p in tf.paragraphs:
                        for r in p.runs:
                            for n in run_font_names(r):
                                freq[n] += 1
            if len(freq) > args.max_fonts:
                keep = {n for n, _ in freq.most_common(args.max_fonts)}
                fallback = freq.most_common(1)[0][0]
                for sh in iter_shapes(slide.shapes):
                    for tf in iter_text_frames(sh):
                        for p in tf.paragraphs:
                            for r in p.runs:
                                names = run_font_names(r)
                                if names and not names <= keep:
                                    set_run_font(r, fallback)
                                    rep["runs_refonted"] += 1

        # ---------- 5. emoji 与符号项目符 ----------
        if not args.keep_emoji:
            for sh in iter_shapes(slide.shapes):
                for tf in iter_text_frames(sh):
                    for p in tf.paragraphs:
                        pPr = p._p.find(qn("a:pPr"))
                        if pPr is not None:
                            bu = pPr.find(qn("a:buChar"))
                            if bu is not None:
                                ch = bu.get("char", "")
                                if ch in EMOJI_BULLET or EMOJI_RE.fullmatch(ch or " "):
                                    bu.set("char", "•")
                        for r in p.runs:
                            old = r.text
                            new = EMOJI_RE.sub("", old)
                            if new != old:
                                if old == old.strip():
                                    new = new.strip()
                                r.text = tidy(new)
                                rep["emoji_removed"] += len(EMOJI_RE.findall(old))
        report.append(rep)

    # ---------- 6. 主题（全局） ----------
    theme_colors = update_theme_colors(prs)
    theme_fonts = 0
    if args.fonts == "normalize":
        theme_fonts = update_theme_fonts(prs, title_font, body_font)

    prs.save(args.output)
    summary = {"input": args.input, "output": args.output,
               "theme_color_slots": theme_colors, "theme_font_slots": theme_fonts,
               "slides": report}
    if args.report:
        Path(args.report).write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
    print("已保存: %s" % args.output)
    for r in report:
        print("  第%d页 bg=%s 去框%d 圆角改直角%d 删形状%d 去渐变%d 去特效%d 改色%d 改字体%d 去emoji%d"
              % (r["slide"], r["bg"], r["boxes_stripped"], r["rounded_fixed"],
                 r["shapes_removed"], r["gradients_fixed"], r["effects_removed"],
                 r["runs_recolored"], r["runs_refonted"], r["emoji_removed"]))


if __name__ == "__main__":
    main()
