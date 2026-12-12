# -*- coding: utf-8 -*-
"""Simplify PPT 共享工具：Claude 配色、形状遍历、颜色/字体/效果处理。"""
import re
from pptx.util import Emu
from pptx.oxml.ns import qn
from pptx.enum.shapes import MSO_SHAPE_TYPE

# ---------------------------------------------------------------- Claude 配色
# 来源：Anthropic 官网设计系统（anthropic.com，2026-05 抓取）
PALETTE = {
    "canvas":      "FAF9F5",  # 象牙白，主背景
    "paper":       "F0EEE6",  # 米纸色，次级背景
    "paper_deep":  "E8E6DC",  # 深米色，分隔/卡片
    "warm":        "E3DACC",  # 暖沙色
    "manilla":     "EBDBBC",  # 马尼拉纸
    "kraft":       "D4A27F",  # 牛皮纸
    "ink":         "141413",  # 墨黑，主文字/深色背景
    "ink_soft":    "3D3D3A",  # 软墨
    "muted":       "5E5D59",  # 灰墨，次要文字
    "secondary":   "B0AEA5",  # 浅灰墨
    "tertiary":    "87867F",  # 更浅灰墨
    "hairline":    "D1CFC5",  # 发丝线，分隔线/边框
    "clay":        "D97757",  # 陶土橘，唯一强调色（深底上用）
    "clay_deep":   "C6613F",  # 深陶土（浅底上用，对比度更高）
    "coral":       "EBCECE",  # 珊瑚粉（浅强调底）
    "fig":         "C46686",  # 无花果紫红（备用）
    "cactus":      "BCD1CA",  # 仙人掌灰绿（备用）
    "olive":       "788C5D",  # 橄榄绿（备用）
    "sky":         "6A9BCC",  # 灰蓝（备用）
    "heather":     "CBCADB",  # 石楠灰紫（备用）
}

FONT_SCHEMES = {
    # scheme: (标题衬线, 正文无衬线, 等宽)
    "cn-serif": ("Source Han Serif SC", "Source Han Sans SC", "Consolas"),
    "cn-safe":  ("SimSun", "Microsoft YaHei", "Consolas"),
    "en-serif": ("Georgia", "Calibri", "Consolas"),
    "en-safe":  ("Times New Roman", "Arial", "Consolas"),
}

ROUND_GEOMS = {
    "roundRect", "round1Rect", "round2SameRect", "round2DiagRect",
    "snipRoundRect", "snip1Rect", "snip2SameRect", "snip2DiagRect",
}

EMOJI_RE = re.compile(
    "["
    "\U0001F000-\U0001FAFF"   # 表情/图案/旗帜/交通/补充符号
    "\u2600-\u27BF"          # 杂项符号 + 装饰符号（☀✅✨❤⚡…）
    "\u2B00-\u2BFF"          # 杂项箭头与星形（⭐⬛…）
    "\uFE0F\u200D"           # 变体选择符 / 零宽连接
    "\u203C\u2049"           # ‼ ⁉
    "]+",
    re.UNICODE,
)
EMOJI_BULLET = set("✅✔✓➤►▸●◦▪☑🔹🔸👉")

BUZZWORDS = [
    "赋能", "闭环", "抓手", "颗粒度", "底层逻辑", "心智", "组合拳", "护城河",
    "生态化反", "一站式", "全方位", "无缝", "革命性", "颠覆性", "综上所述",
    "总而言之", "让我们一起", "解锁", "开启", "之旅", "新篇章", "助力",
    "unleash", "unlock", "elevate", "seamless", "robust", "leverage",
    "synergy", "delve", "game-changer", "revolutionary", "cutting-edge",
    "empower", "holistic", "streamline",
]


# ---------------------------------------------------------------- 基础工具
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(rgb):
    return "%02X%02X%02X" % tuple(int(c) for c in rgb)


def lum(rgb):
    r, g, b = rgb
    return 0.299 * r + 0.587 * g + 0.114 * b


def sat(rgb):
    return max(rgb) - min(rgb)


def mix(c1, c2, t):
    """t=0 → c1, t=1 → c2"""
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def iter_shapes(shapes):
    """深度优先遍历（进入组合），产出叶子形状与组合本身。"""
    for sh in shapes:
        yield sh
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(sh.shapes)


def has_text(sh):
    try:
        return sh.has_text_frame and sh.text_frame.text.strip() != ""
    except Exception:
        return False


def is_fullbleed(sh, sw, sh_h):
    try:
        return (sh.left is not None and sh.top is not None
                and sh.width and sh.height
                and sh.left <= 0.02 * sw and sh.top <= 0.02 * sh_h
                and sh.width >= 0.96 * sw and sh.height >= 0.96 * sh_h)
    except Exception:
        return False


def get_prst(sh):
    try:
        g = sh._element.spPr.find(qn("a:prstGeom"))
        return g.get("prst") if g is not None else None
    except Exception:
        return None


def set_rect_geom(sh):
    """圆角/切角 → 直角矩形。"""
    g = sh._element.spPr.find(qn("a:prstGeom"))
    if g is not None:
        g.set("prst", "rect")
        av = g.find(qn("a:avLst"))
        if av is not None:
            for child in list(av):
                av.remove(child)


def remove_effects(sh):
    """删除阴影/发光/映像/柔边/3D。返回是否有改动。"""
    changed = False
    try:
        spPr = sh._element.spPr
    except Exception:
        return False
    for tag in ("a:effectLst", "a:effectDag", "a:scene3d", "a:sp3d"):
        el = spPr.find(qn(tag))
        if el is not None:
            spPr.remove(el)
            changed = True
    style = sh._element.find(qn("p:style"))
    if style is not None:
        ref = style.find(qn("a:effectRef"))
        if ref is not None and ref.get("idx", "0") != "0":
            ref.set("idx", "0")
            changed = True
    return changed


def fill_rgb(sh):
    """取形状纯色填充 RGB；非纯色返回 None。"""
    try:
        f = sh.fill
        if f.type is not None and str(f.type) == "SOLID (1)":
            return tuple(f.fore_color.rgb)
    except Exception:
        pass
    return None


def fill_kind(sh):
    try:
        t = sh.fill.type
        return str(t).split(" ")[0] if t is not None else "NONE"
    except Exception:
        return "NONE"


def line_rgb(sh):
    try:
        f = sh.line.fill
        if f.type is not None and str(f.type) == "SOLID (1)":
            return tuple(sh.line.color.rgb)
    except Exception:
        pass
    return None


def run_rgb(run):
    try:
        c = run.font.color
        if c and c.type is not None and str(c.type).startswith("RGB"):
            return tuple(c.rgb)
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- 颜色映射
def map_text_color(rgb, dark_bg, large=False):
    """任意文字色 → Claude 配色（保证与背景的对比度）。
    large=True（标题级 ≥28pt）：彩色也归墨色——标题不抢强调色，
    陶土只留给小面积强调（Anthropic 官网：slate on cream, no chromatic）。"""
    P = PALETTE
    neutral = P["canvas"] if dark_bg else P["ink"]
    if rgb is None:
        return neutral
    s, l = sat(rgb), lum(rgb)
    if dark_bg:
        if s > 30:
            return neutral if large else P["clay"]
        if l < 110:
            return P["canvas"]      # 深底深字 → 救回
        if l < 185:
            return P["secondary"]
        return P["canvas"]
    else:
        if s > 30:
            return neutral if large else P["clay_deep"]
        if l > 200:
            return P["ink"]         # 浅底白字 → 救回
        if l > 140:
            return P["muted"]
        return P["ink"]


def map_fill_color(rgb, dark_bg):
    """保留下来的形状填充 → Claude 中性/浅强调色。"""
    P = PALETTE
    if rgb is None:
        return P["ink_soft"] if dark_bg else P["paper"]
    s, l = sat(rgb), lum(rgb)
    clay = hex_rgb(P["clay"])
    if dark_bg:
        base = hex_rgb(P["ink"])
        if s > 30:
            return rgb_hex(mix(base, clay, 0.22))
        if l > 180:
            return P["ink_soft"]
        return P["ink_soft"]
    else:
        base = hex_rgb(P["canvas"])
        if s > 30:
            return rgb_hex(mix(base, clay, 0.16))   # 陶土浅晕
        if l < 90:
            return P["ink"]
        if l < 170:
            return P["paper_deep"]
        return P["paper"]


def map_line_color(rgb, dark_bg):
    return PALETTE["muted"] if dark_bg else PALETTE["hairline"]


# ---------------------------------------------------------------- 字体
def set_run_font(run, name):
    run.font.name = name  # latin
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", name)
        for attr in ("panose", "pitchFamily", "charset"):
            if attr in el.attrib:
                del el.attrib[attr]


def run_font_names(run):
    names = set()
    try:
        if run.font.name:
            names.add(run.font.name)
    except Exception:
        pass
    rPr = run._r.find(qn("a:rPr"))
    if rPr is not None:
        for tag in ("a:latin", "a:ea", "a:cs"):
            el = rPr.find(qn(tag))
            if el is not None and el.get("typeface"):
                names.add(el.get("typeface"))
    return names


def is_mono_name(name):
    n = name.lower()
    return any(k in n for k in ("mono", "consolas", "courier", "menlo", "code"))


def is_title_shape(sh, slide):
    try:
        if sh.is_placeholder and sh.placeholder_format is not None:
            t = str(sh.placeholder_format.type)
            if "TITLE" in t:
                return True
    except Exception:
        pass
    return False


def shape_max_pt(sh):
    mx = 0
    if has_text(sh):
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size is not None:
                    mx = max(mx, r.font.size.pt)
    return mx


def update_theme_fonts(prs, title_font, body_font):
    """把主题 major/minor 字体（含中文 Hans）一并改掉，继承文字也跟随。"""
    from lxml import etree
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    changed = 0
    for master in prs.slide_masters:
        try:
            part = master.part.part_related_by(RT.THEME)
            root = etree.fromstring(part.blob)
            for scheme_tag, face in (("majorFont", title_font), ("minorFont", body_font)):
                scheme = root.find(".//a:fontScheme/a:%s" % scheme_tag, ns)
                if scheme is None:
                    continue
                for tag in ("latin", "ea", "cs"):
                    el = scheme.find("a:%s" % tag, ns)
                    if el is None:
                        el = etree.SubElement(scheme, qn("a:%s" % tag))
                    el.set("typeface", face)
                hans = scheme.find("a:font[@script='Hans']", ns)
                if hans is None:
                    hans = etree.SubElement(scheme, qn("a:font"))
                    hans.set("script", "Hans")
                hans.set("typeface", face)
                changed += 1
            part._blob = etree.tostring(root, xml_declaration=True,
                                        encoding="UTF-8", standalone=True)
        except Exception:
            continue
    return changed


def update_theme_colors(prs):
    """主题色 → Claude 配色：图表/表格/SmartArt 等引用主题色的对象一并跟随。"""
    from lxml import etree
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    mapping = {
        "dk1": PALETTE["ink"], "lt1": PALETTE["canvas"],
        "dk2": PALETTE["ink_soft"], "lt2": PALETTE["paper"],
        "accent1": PALETTE["clay"], "accent2": PALETTE["olive"],
        "accent3": PALETTE["sky"], "accent4": PALETTE["fig"],
        "accent5": PALETTE["cactus"], "accent6": PALETTE["kraft"],
        "hlink": PALETTE["clay_deep"], "folHlink": PALETTE["muted"],
    }
    changed = 0
    for master in prs.slide_masters:
        try:
            part = master.part.part_related_by(RT.THEME)
            root = etree.fromstring(part.blob)
            scheme = root.find(".//a:clrScheme", ns)
            if scheme is None:
                continue
            for tag, hexv in mapping.items():
                el = scheme.find("a:%s" % tag, ns)
                if el is None:
                    continue
                for child in list(el):
                    el.remove(child)
                srgb = etree.SubElement(el, qn("a:srgbClr"))
                srgb.set("val", hexv)
                changed += 1
            part._blob = etree.tostring(root, xml_declaration=True,
                                        encoding="UTF-8", standalone=True)
        except Exception:
            continue
    return changed


# ---------------------------------------------------------------- 背景
def set_solid_bg(slide, hex_color):
    from pptx.dml.color import RGBColor
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor(*hex_rgb(hex_color))


def add_bg_picture(slide, sw, sh_h, img_path):
    """整页背景图，置于最底层。"""
    pic = slide.shapes.add_picture(img_path, 0, 0, width=sw, height=sh_h)
    spTree = slide.shapes._spTree
    spTree.remove(pic._element)
    spTree.insert(2, pic._element)  # nvGrpSpPr、grpSpPr 之后 = 最底层
    return pic


def remove_shape(sh):
    sh._element.getparent().remove(sh._element)


def original_dark_bg(slide, sw, sh_h):
    """判断原始页面是否深色底（用于 mixed 背景与颜色映射）。"""
    try:
        f = slide.background.fill
        if f.type is not None and str(f.type) == "SOLID (1)":
            return lum(tuple(f.fore_color.rgb)) < 100
    except Exception:
        pass
    shapes = list(slide.shapes)
    for sh in shapes[:3]:  # 底层的全幅面板
        if is_fullbleed(sh, sw, sh_h):
            c = fill_rgb(sh)
            if c is not None:
                return lum(c) < 100
    # 多数文字为白色 → 推断深底
    whites = total = 0
    for sh in iter_shapes(slide.shapes):
        if has_text(sh):
            for p in sh.text_frame.paragraphs:
                for r in p.runs:
                    c = run_rgb(r)
                    if c is not None:
                        total += 1
                        whites += lum(c) > 200
    return total > 0 and whites / total > 0.6


def parse_slide_selector(spec, n):
    """'1,3,5-7' → {0,2,4,5,6}；None → 全部。"""
    if not spec:
        return set(range(n))
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a) - 1, int(b)))
        else:
            out.add(int(part) - 1)
    return {i for i in out if 0 <= i < n}
