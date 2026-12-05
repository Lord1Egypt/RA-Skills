#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# stage_deck_lib.py — v6.3 舞台版式函数库（G400 12页实测验证过的版式泛化）
# 模式A: 左7.5in方形安全区 + 右22.5in抠像绿幕; 画布30×7.5in (4:1)
# 度量纪律: Avenir Next Condensed 数字0.457em/字; CJK 1em; 巨数带高22%-35%; 内容重心30%-70%
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

CN, CND = "PingFang SC", "Avenir Next Condensed"

SCHEMES = {
    "g400-silver": dict(bg="07080B", accent="C9CED6", text="F5F2EC", muted="8A93A6", line="3A3F48"),
    "stage-evolution": dict(bg="030E1B", accent="DB9E66", text="F5F2EC", muted="8A93A6", line="3A3F48"),
}

class StageDeck:
    def __init__(self, scheme="stage-evolution", mode="extend"):
        # mode: "extend"=右侧舞台背景延伸(默认, 对照原版观感) | "chroma"=右22.5in抠像绿幕
        c = SCHEMES[scheme]
        self.mode = mode
        self.BG = RGBColor.from_string(c["bg"])
        self.ACCENT = RGBColor.from_string(c["accent"])
        self.WHITE = RGBColor.from_string(c["text"])
        self.GRAY = RGBColor.from_string(c["muted"])
        self.LINE = RGBColor.from_string(c["line"])
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(30), Inches(7.5)

    # ---------- 底层 ----------
    def new_slide(self):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        bg = s.shapes.add_shape(1, 0, 0, self.prs.slide_width, self.prs.slide_height)
        bg.fill.solid(); bg.fill.fore_color.rgb = self.BG
        bg.line.fill.background(); bg.shadow.inherit = False
        if self.mode == "chroma":
            gr = s.shapes.add_shape(1, Inches(7.5), 0, Inches(22.5), self.prs.slide_height)
            gr.fill.solid(); gr.fill.fore_color.rgb = RGBColor(0x00, 0xFF, 0x00)
            gr.line.fill.background(); gr.shadow.inherit = False
        # extend 模式: 全出血BG即舞台延伸, 右侧不再叠加任何矩形
        return s

    def tb(self, s, x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT,
           font=CN, spacing=None, wrap=True):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame; tf.word_wrap = wrap
        p = tf.paragraphs[0]; p.alignment = align
        r = p.add_run(); r.text = text
        f = r.font
        f.name = font; f.size = Pt(size); f.bold = bold; f.color.rgb = color
        if spacing:
            r.font._rPr.set('spc', str(spacing))
        return box

    def eyebrow(self, s, text, y=1.15):
        self.tb(s, 0.9, y, 5.7, 0.45, text, 13, self.ACCENT, bold=True, spacing=300)

    def _smart_text_color(self, img, box=(0.0, 0.45, 0.30, 0.95)):
        # v6.6: 模拟原版镂空字——取文字落点区(左下)背景亮度, 亮底用深字/暗底用亮字
        import os
        from PIL import Image
        try:
            im = Image.open(img).convert('RGB'); w, h = im.size
            x0, y0, x1, y1 = box
            reg = im.crop((int(w*x0), int(h*y0), int(w*x1), int(h*y1)))
            lum = sum(reg.resize((1,1)).getpixel((0,0))) / 3
            if lum > 150:
                return RGBColor(0x12, 0x14, 0x18)  # 亮底→深字
            elif lum > 90:
                return RGBColor(0xF5, 0xF2, 0xEC)  # 中底→亮字(带对比)
            return RGBColor(0xFF, 0xFF, 0xFF)       # 暗底→白字
        except Exception:
            return self.WHITE

    # ---------- 页型 1: 封面(照片+金句 / 纯文字) ----------
    def cover(self, slogan, eyebrow_t, foot="", img=None, bias=0.22):
        s = self.new_slide()
        if img:
            self._photo_fill(s, img, bias)
            full = getattr(self, '_last_fullbleed', False)
            self._bottom_band(s, h=1.85, w=8 if full else None)
            fg = self.WHITE if full else self._smart_text_color(img)  # 全幅页有深色底带→亮字; 方图无底带→智能色
            self.tb(s, 0.9, 5.80, 5.7, 0.4, eyebrow_t, 13, self.ACCENT, bold=True, spacing=300)
            self.tb(s, 0.3, 6.20, 6.9, 0.85, slogan, 30, fg, bold=True,
                    align=PP_ALIGN.CENTER, wrap=False)
            if foot:
                self.tb(s, 0.9, 7.05, 5.7, 0.35, foot, 9.5, self.GRAY, align=PP_ALIGN.CENTER)
        else:
            self.tb(s, 0.3, 2.6, 6.9, 0.5, eyebrow_t, 14, self.ACCENT, bold=True,
                    align=PP_ALIGN.CENTER, spacing=400)
            self.tb(s, 0.3, 3.25, 6.9, 1.0, slogan, 40, self.WHITE, bold=True,
                    align=PP_ALIGN.CENTER, wrap=False)
            if foot:
                self.tb(s, 0.9, 6.9, 5.7, 0.4, foot, 10, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 2: 目录/转场(序号+词条) ----------
    def toc(self, eyebrow_t, items, y0=2.30, step=0.78, foot=""):
        s = self.new_slide()
        self.eyebrow(s, eyebrow_t)
        for i, (no, name) in enumerate(items):
            y = y0 + i * step
            self.tb(s, 0.9, y, 0.85, 0.55, no, 26, self.ACCENT, bold=True, font=CND)
            self.tb(s, 1.85, y + 0.05, 4.6, 0.55, name, 23, self.WHITE, bold=True)
        if foot:
            self.tb(s, 0.9, 6.55, 5.7, 0.4, foot, 10.5, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 3: 照片叙事(照片+底部文字带) ----------
    def photo(self, img, eyebrow_t, line, foot="", bias=0.22, line_pt=None):
        s = self.new_slide()
        self._photo_fill(s, img, bias)
        full = getattr(self, '_last_fullbleed', False)
        self._bottom_band(s, w=8 if full else None)
        fg = self.WHITE if full else self._smart_text_color(img)
        # v6.6: line_pt=None时按字数自适应(短句大字), 贴合原版字号阶梯
        if line_pt is None:
            n = len(line)
            line_pt = 30 if n <= 10 else (24 if n <= 16 else 19)
        self.tb(s, 0.9, 5.85, 5.7, 0.4, eyebrow_t, 13, self.ACCENT, bold=True, spacing=300)
        self.tb(s, 0.3, 6.25, 6.9, 0.6, line, line_pt, fg, bold=True,
                align=PP_ALIGN.CENTER, wrap=False)
        if foot:
            self.tb(s, 0.9, 6.95, 5.7, 0.4, foot, 10.5, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 4: 数据锚点(巨数+单位+描述+脚注) ----------
    def anchor(self, eyebrow_t, num, unit, desc, foot="", num_pt=190, unit_pt=56):
        s = self.new_slide()
        self.eyebrow(s, eyebrow_t)
        box = s.shapes.add_textbox(Inches(0.3), Inches(2.30), Inches(6.9), Inches(2.55))
        tf = box.text_frame; tf.word_wrap = False
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r1 = p.add_run(); r1.text = num
        r1.font.name = CND; r1.font.size = Pt(num_pt); r1.font.bold = True
        r1.font.color.rgb = self.ACCENT
        r2 = p.add_run(); r2.text = unit
        r2.font.name = CN; r2.font.size = Pt(unit_pt); r2.font.bold = True
        r2.font.color.rgb = self.ACCENT
        self.tb(s, 0.9, 5.05, 5.7, 0.55, desc, 18, self.WHITE, align=PP_ALIGN.CENTER)
        if foot:
            self.tb(s, 0.9, 6.55, 5.7, 0.6, foot, 10.5, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 5: 金句(居中大字+细线) ----------
    def quote(self, text, eyebrow_t="", foot="", size=40):
        s = self.new_slide()
        if eyebrow_t:
            self.tb(s, 0.3, 2.05, 6.9, 0.45, eyebrow_t, 20, self.ACCENT, bold=True,
                    align=PP_ALIGN.CENTER, font=CND, spacing=600)
            ln = s.shapes.add_shape(1, Inches(3.15), Inches(2.80), Inches(1.2), Inches(0.028))
            ln.fill.solid(); ln.fill.fore_color.rgb = self.ACCENT
            ln.line.fill.background(); ln.shadow.inherit = False
            self.tb(s, 0.3, 3.30, 6.9, 0.9, text, size, self.WHITE, bold=True,
                    align=PP_ALIGN.CENTER, wrap=False)
        else:
            self.tb(s, 0.3, 3.0, 6.9, 1.0, text, size, self.WHITE, bold=True,
                    align=PP_ALIGN.CENTER, wrap=False)
        if foot:
            self.tb(s, 0.3, 6.90, 6.9, 0.4, foot, 10, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 6: 要点清单(左名右值) ----------
    def points(self, eyebrow_t, rows, foot="", name_pt=18, value_pt=24, y0=2.35, step=0.80):
        s = self.new_slide()
        self.eyebrow(s, eyebrow_t)
        for i, row in enumerate(rows):
            y = y0 + i * step
            if isinstance(row, (tuple, list)):
                nm, val = row[0], row[1]
                self.tb(s, 0.9, y, 4.0, 0.5, nm, name_pt, self.WHITE, wrap=False)
                self._price_run(s, 4.95, y - 0.03, 1.95, val, value_pt)
            else:
                self.tb(s, 0.9, y, 5.7, 0.5, row, name_pt + 2, self.WHITE, wrap=False)
        if foot:
            self.tb(s, 0.9, 6.55, 5.7, 0.5, foot, 10.5, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 页型 7: 色卡墙 ----------
    def swatches(self, eyebrow_t, paints, foot=""):
        s = self.new_slide()
        self.tb(s, 0.9, 0.55, 5.7, 0.45, eyebrow_t, 13, self.ACCENT, bold=True, spacing=300)
        cw = 7.5 / max(len(paints), 1)
        for i, item in enumerate(paints):
            nm, code, hx = item[0], item[1], item[2]
            bar = s.shapes.add_shape(1, Inches(i * cw), Inches(1.25), Inches(cw), Inches(4.50))
            bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor.from_string(hx)
            bar.line.color.rgb = self.LINE; bar.line.width = Pt(0.75); bar.shadow.inherit = False
            self.tb(s, i * cw, 5.90, cw, 0.35, nm, 10.5, self.WHITE, align=PP_ALIGN.CENTER, wrap=False)
            if code:
                self.tb(s, i * cw, 6.28, cw, 0.3, code, 9, self.GRAY, align=PP_ALIGN.CENTER, wrap=False)
        if foot:
            self.tb(s, 0.9, 7.00, 5.7, 0.35, foot, 9.5, self.GRAY, align=PP_ALIGN.CENTER)
        return s

    # ---------- 内部工具 ----------
    def _price_run(self, s, x, y, w, val, pt):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.55))
        tf = box.text_frame; tf.word_wrap = False
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT
        r1 = p.add_run(); r1.text = "¥"
        r1.font.name = CN; r1.font.size = Pt(int(pt * 0.55)); r1.font.bold = True
        r1.font.color.rgb = self.ACCENT
        r2 = p.add_run(); r2.text = val
        r2.font.name = CND; r2.font.size = Pt(pt); r2.font.bold = True
        r2.font.color.rgb = self.ACCENT

    def _photo_fill(self, s, img, bias):
        # v6.5: 全幅图(≈4:1)直接铺满整幅30in=原版观感; 方图走左侧安全区+右侧模糊延伸(extend)/chroma绿幕
        import os
        from PIL import Image
        im = Image.open(img).convert('RGB'); w, h = im.size
        ar = w / h
        if ar >= 3.2:  # 全幅背景图(原版2400×600=4.0): 直接铺满整幅, 无压暗=最贴近原版
            self._last_fullbleed = True
            put = img if img.lower().endswith(('.png', '.jpg', '.jpeg')) else os.path.splitext(img)[0] + ".full.png"
            if put == os.path.splitext(img)[0] + ".full.png":
                im.save(put)
            s.shapes.add_picture(put, Inches(0), Inches(0), Inches(30), Inches(7.5))
            return
        self._last_fullbleed = False
        base = os.path.splitext(img)[0] + ".sq.png"
        if not os.path.exists(base):
            side = min(w, h)
            if h > w:
                y0 = int((h - side) * bias); box = (0, y0, side, y0 + side)
            else:
                x0 = (w - side) // 2; box = (x0, 0, x0 + side, side)
            im.crop(box).save(base)
        s.shapes.add_picture(base, Inches(0), Inches(0), Inches(7.5), Inches(7.5))
        if self.mode == "extend":  # 右侧: 同图3:1中心条放大+模糊+压暗(v6.5调亮: blur45→28, 亮度0.55→0.82)
            ext_path = os.path.splitext(base)[0] + ".ext.png"
            if not os.path.exists(ext_path):
                from PIL import ImageFilter, ImageEnhance
                im2 = Image.open(base)
                w2, h2 = im2.size
                ch = h2 // 3
                ext = im2.crop((0, (h2 - ch) // 2, w2, (h2 - ch) // 2 + ch))
                ext = ext.resize((2250, 750), Image.LANCZOS)
                ext = ext.filter(ImageFilter.GaussianBlur(28))
                ext = ImageEnhance.Brightness(ext).enhance(0.82)
                ext.save(ext_path)
            s.shapes.add_picture(ext_path, Inches(7.5), Inches(0), Inches(22.5), Inches(7.5))

    def _bottom_band(self, s, h=1.85, w=None):
        # v6.5: 默认仅覆盖左侧8in安全区(文字可读性), 不遮挡右侧画面延伸; w=None时兼容旧全宽
        width = Inches(w) if w else self.prs.slide_width
        band = s.shapes.add_shape(1, 0, Inches(7.5 - h), width, Inches(h))
        band.fill.solid(); band.fill.fore_color.rgb = self.BG
        band.line.fill.background(); band.shadow.inherit = False

    def save(self, path):
        self.prs.save(path)
        return path
