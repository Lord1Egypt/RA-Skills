# -*- coding: utf-8 -*-
"""af_palette — 配色引擎核心（v8.3.5 起）：OKLCH 色彩空间、色带生成、色盲模拟、
对比度与色差度量。纯标准库实现（不引第三方依赖），供 gen_figure / af_draw 共用。

设计原则：
  - 一切默认色板用 OKLCH 定义（感知均匀），导出 sRGB hex 时做 gamut 映射；
  - 生成的顺序/发散色带在 L* 上单调，C 随端点平滑（避免脏灰过渡）；
  - 分类色板以「白底 WCAG≥3、色相分离、色盲可辨」为闸；
  - 计算确定：同一输入同一 hex，无随机数。

命名空间：oklch / hex / contrast / delta_e / simulate 六组纯函数。
"""
import math
import sys

# ── sRGB / OKLab 基础 ────────────────────────────────────────────────
_M1 = ((0.4122214708, 0.5363325363, 0.0514459929),
       (0.2119034982, 0.6806995451, 0.1073969566),
       (0.0883024619, 0.2817188376, 0.6299787005))
_M2 = ((0.2104542553, 0.7936177850, -0.0040720468),
       (1.9779984951, -2.4285922050, 0.4505937099),
       (0.0259040371, 0.7827717662, -0.8086757660))
_M2_INV = ((1.0, 0.3963377774, 0.2158037573),
           (1.0, -0.1055613458, -0.0638541728),
           (1.0, -0.0894841775, -1.2914855480))
_M1_INV = ((4.0767416621, -3.3077115913, 0.2309699292),
           (-1.2684380046, 2.6097574011, -0.3413193965),
           (-0.0041960863, -0.7034186147, 1.7076147010))


def hex_to_rgb(h):
    """'#RRGGBB'/'#RGB' → (r,g,b) 0~1；非法抛 ValueError。"""
    s = str(h).strip()
    if not s.startswith("#"):
        raise ValueError(f"颜色须为 #RRGGBB：{h!r}")
    s = s[1:]
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"颜色须为 #RRGGBB：{h!r}")
    return tuple(int(s[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c * 255)))) for c in rgb)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _delin(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def _mat(m, v):
    return tuple(sum(m[i][j] * v[j] for j in range(3)) for i in range(3))


def hex_to_oklab(h):
    r, g, b = (_lin(c) for c in hex_to_rgb(h))
    l, m, s = _mat(_M1, (r, g, b))
    l_, m_, s_ = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return _mat(_M2, (l_, m_, s_))


def oklab_to_linear(lab):
    l_, m_, s_ = _mat(_M2_INV, lab)
    l, m, s = (x ** 3 for x in (l_, m_, s_))
    return _mat(_M1_INV, (l, m, s))


def _in_gamut(lin, eps=1e-4):
    return all(-eps <= c <= 1 + eps for c in lin)


def oklab_to_hex(lab, gamut=True):
    """OKLab → sRGB hex；gamut=True 时降 C（保持 L、h）直到落入色域。"""
    L, a, b = lab
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a))
    if gamut:
        lo, hi = 0.0, C
        for _ in range(28):
            mid = (lo + hi) / 2
            if _in_gamut(oklab_to_linear(_lch_to_lab(L, mid, h))):
                lo = mid
            else:
                hi = mid
        C = lo
    lin = oklab_to_linear(_lch_to_lab(L, C, h))
    return rgb_to_hex(tuple(_delin(max(0.0, min(1.0, c))) for c in lin))


def _lch_to_lab(L, C, h):
    r = math.radians(h)
    return (L, C * math.cos(r), C * math.sin(r))


def hex_to_oklch(h):
    L, a, b = hex_to_oklab(h)
    return (L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360.0)


def oklch_to_hex(L, C, h, gamut=True):
    return oklab_to_hex(_lch_to_lab(L, C, h), gamut=gamut)


# ── 感知度量 ─────────────────────────────────────────────────────────
def _xyz_to_lab(xyz):
    wx, wy, wz = 0.95047, 1.0, 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(xyz[0] / wx), f(xyz[1] / wy), f(xyz[2] / wz)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def hex_to_lab(h):
    r, g, b = (_lin(c) for c in hex_to_rgb(h))
    # sRGB(linear) → XYZ(D65)
    xyz = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b,
           0.2126729 * r + 0.7151522 * g + 0.0721750 * b,
           0.0193339 * r + 0.1191920 * g + 0.9503041 * b)
    return _xyz_to_lab(xyz)


def lstar(h):
    return hex_to_lab(h)[0]


def _rel_lum(h):
    r, g, b = (_lin(c) for c in hex_to_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(h1, h2):
    """WCAG 2.x 任意两色对比（对称；返回 ≥1）。"""
    l1, l2 = sorted((_rel_lum(h1), _rel_lum(h2)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def white_contrast(h):
    """WCAG 2.x 相对亮度对比（白底）。"""
    def _lin2(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (_lin2(c) for c in hex_to_rgb(h))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return 1.05 / (lum + 0.05)


def delta_e00(h1, h2):
    """CIEDE2000 色差（0~100 量级）。"""
    L1, a1, b1 = hex_to_lab(h1)
    L2, a2, b2 = hex_to_lab(h2)
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7))) if Cb else 0
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    if C1p * C2p == 0:
        dhp = 0
    elif abs(h2p - h1p) <= 180:
        dhp = h2p - h1p
    elif h2p - h1p > 180:
        dhp = h2p - h1p - 360
    else:
        dhp = h2p - h1p + 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hbp = h1p + h2p
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2
    elif h1p + h2p < 360:
        hbp = (h1p + h2p + 360) / 2
    else:
        hbp = (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30))
         + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6))
         - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dtheta = 30 * math.exp(-((hbp - 275) / 25) ** 2)
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) if Cbp else 0
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dtheta)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2
                     + Rt * (dCp / Sc) * (dHp / Sh))


# ── 色盲模拟（Machado 2009 severity-1.0 线性矩阵；含 tritan） ────────
_CVD = {
    "protan": ((0.152286, 1.052583, -0.204868),
               (0.114503, 0.786281, 0.099216),
               (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968),
               (0.280085, 0.672501, 0.047413),
               (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779),
               (-0.078411, 0.930809, 0.147602),
               (0.004733, 0.691367, 0.303900)),
}


def simulate_cvd(h, kind="deutan"):
    """返回色盲模拟后的 hex（protan/deutan/tritan）。"""
    m = _CVD[kind]
    r, g, b = (_lin(c) for c in hex_to_rgb(h))
    out = tuple(sum(m[i][j] * (r, g, b)[j] for j in range(3)) for i in range(3))
    return rgb_to_hex(tuple(_delin(max(0.0, min(1.0, c))) for c in out))


# ── 色带生成 ─────────────────────────────────────────────────────────
def ramp(anchors, n=256, space="oklch"):
    """由 OKLCH 锚点 {pos: (L,C,h)} 生成 n 级色带（线性插值，h 沿最短弧）。
    anchors 至少 2 个；pos∈[0,1]。返回 hex 列表（含两端）。"""
    if len(anchors) < 2:
        raise ValueError("ramp: 至少需要 2 个锚点")
    pts = sorted(anchors.items())
    out = []
    for i in range(n):
        p = i / (n - 1)
        # 找包夹区间
        a = pts[0]
        b = pts[-1]
        for j in range(len(pts) - 1):
            if pts[j][0] <= p <= pts[j + 1][0]:
                a, b = pts[j], pts[j + 1]
                break
        span = (b[0] - a[0]) or 1.0
        t = (p - a[0]) / span if span else 0.0
        L = a[1][0] + (b[1][0] - a[1][0]) * t
        C = a[1][1] + (b[1][1] - a[1][1]) * t
        h1, h2 = a[1][2] % 360, b[1][2] % 360
        dh = ((h2 - h1 + 540) % 360) - 180
        h = (h1 + dh * t) % 360
        out.append(oklch_to_hex(L, C, h))
    return out


# ── 分类色板校验（白底对比/色差/色盲可辨） ───────────────────────────
def categorical_probe(palette, bg="#FFFFFF", min_contrast=3.0,
                      min_delta_e=10.0, cvd=("deutan", "protan")):
    """对分类色板做白底可读性与色盲可辨性体检。返回问题列表（空=全过）。

    判据：每色对 bg 的 WCAG≥min_contrast；任意两色 ΔE00≥min_delta_e；
    deutan/protan 模拟后任意两色 ΔE00≥min_delta_e（模拟色仅用于检查，
    不替代真实色相——色盲友好仍需形状/纹理兜底）。"""
    probs = []
    hexes = [str(c).lower() for c in palette]
    for c in hexes:
        try:
            cr = white_contrast(c) if bg.upper() == "#FFFFFF" else None
        except ValueError:
            probs.append(f"非法颜色 {c}")
            continue
        if cr is not None and cr < min_contrast:
            probs.append(f"{c} 白底对比 {cr:.2f} < {min_contrast}")
    for i in range(len(hexes)):
        for j in range(i + 1, len(hexes)):
            d = delta_e00(hexes[i], hexes[j])
            if d < min_delta_e:
                probs.append(f"{hexes[i]} vs {hexes[j]} ΔE00 {d:.1f} < {min_delta_e}")
    for kind in cvd:
        sim = [simulate_cvd(c, kind) for c in hexes]
        for i in range(len(sim)):
            for j in range(i + 1, len(sim)):
                d = delta_e00(sim[i], sim[j])
                if d < min_delta_e:
                    probs.append(f"[{kind}] {hexes[i]} vs {hexes[j]} ΔE00 {d:.1f} < {min_delta_e}")
    return probs


def ramp_probe(colors, min_step_l=8.0):
    """顺序色带体检：相邻阶 L* 单调且步长≥min_step_l（n≤16 时）。"""
    ls = [lstar(c) for c in colors]
    probs = []
    inc = all(b >= a for a, b in zip(ls, ls[1:]))
    dec = all(b <= a for a, b in zip(ls, ls[1:]))
    if not (inc or dec):
        probs.append("L* 非单调")
    if len(colors) <= 16:
        steps = [abs(b - a) for a, b in zip(ls, ls[1:])]
        if steps and min(steps) < min_step_l:
            probs.append(f"相邻阶最小 ΔL* {min(steps):.1f} < {min_step_l}")
    return probs


# ── 剂量架构（v8.6.0：面积标记=同色相浅填充+深描边，线条/散点保持本色） ────
# 来源：aesthete-agent data-viz 法则（大面积低剂量、accent 稀缺）+ 顶刊语料
# 「低饱和填充+深色细描边」。T3 mock（artifacts_856）五镜验证通过后固化为引擎。
def tint_fill(hex, l_target=0.76, c_factor=0.80):
    """面积标记填充色：同色相把 L 提到 l_target 附近（已亮过目标则原样），C 微降。
    只对「大面积填充」使用——线条/散点保持系列本色，AF93 压暗不受影响（面积豁免）。"""
    L, C, H = hex_to_oklch(hex)
    if L >= l_target:
        return hex
    L2 = min(l_target, L + (l_target - L) * 0.85)
    return oklch_to_hex(L2, C * c_factor, H)


def edge_tone(hex, l_floor=0.30, c_boost=1.12):
    """同色相深描边：L 压向 l_floor（按比例），C 微提——与 tint_fill 成对使用。"""
    L, C, H = hex_to_oklch(hex)
    L2 = max(l_floor, L * 0.58)
    return oklch_to_hex(L2, min(0.14, C * c_boost + 0.008), H)


def mute_series(hex, c_factor=0.5, l_target=0.72):
    """衬托系列色（v8.7.0 剂量与主角系统）：OKLCH C 折半 + L 拉向 l_target——
    主角保本色深/饱和，衬托降存在感（aesthete data-viz 法则一：一个主角其余衬托）。
    与 tint_fill 分工：tint=面积填充浅档；mute=系列实体色（线/点/柱面）的低饱和版。
    大小写跟随输入（大写入→大写出）——AF93 披露行与主题声明的大小写契约稳定。"""
    L, C, H = hex_to_oklch(hex)
    L2 = L + (l_target - L) * 0.55 if L < l_target else L
    out = oklch_to_hex(min(0.86, L2), C * c_factor, H)
    return out.upper() if str(hex).lstrip("#").isupper() else out


def protagonist_colors(colors, names, protagonist):
    """主角系统取色（v8.7.0）：返回 (逐系列色列表, 主角索引或 None)。

    protagonist=None/无效 → 全本色兜底（stderr 提示）；"auto" → 取值和最大系列
    由调用方先解析成名称传入。语义色/显式色板路径不走本函数（调用方 skip）。"""
    out = [str(c) for c in colors]
    if protagonist is None or protagonist in ("off", "none", ""):
        return out, None
    if isinstance(protagonist, int):
        p = protagonist if 0 <= protagonist < len(names) else None
    else:
        p = next((i for i, n in enumerate(names)
                  if str(n).strip().lower() == str(protagonist).strip().lower()), None)
    if p is None:
        import sys as _sys
        print(f"[ignored] --protagonist '{protagonist}' 不在系列中——按全本色渲染",
              file=_sys.stderr)  # v8.7.0：显式意图丢失必须有信号（Judge W B3）
        return out, None
    out = [mute_series(c) if i != p else out[i] for i, c in enumerate(out)]
    return out, p


def stable_series_color(name, palette, used=()):
    """跨图主色一致性（v8.7.0 --consistent-colors）：同系列名 → 同色（sha1 稳定映射）。

    used=本图已分配色集合（调用方按系列序累计传入）：哈希槽被占时线性探测
    顺延到首个未用槽（真·碰撞解——v8.7.0 首版 seen 集写错成死代码，Judge W
    B1 实锤同图同色双系列）；全部占满则回退哈希原槽。哈希只吃 strip().lower()。"""
    import hashlib
    pal = [str(c) for c in palette]
    if not pal:
        return None
    taken = {str(c).lower() for c in (used or ())}
    key = hashlib.sha1(str(name).strip().lower().encode("utf-8")).hexdigest()
    idx0 = int(key[:8], 16) % len(pal)
    idx = idx0
    for _ in range(len(pal)):
        if pal[idx].lower() not in taken:
            return pal[idx]
        idx = (idx + 1) % len(pal)
    return pal[idx0]


def area_face(hex, theme=None):
    """面积标记的填充色决策：theme 开了 area_fill='tint' 就给浅填充，否则原色。"""
    if theme and theme.get("area_fill") == "tint":
        return tint_fill(hex)
    return hex


def area_edge(hex, theme=None):
    """面积标记的描边色决策：theme 开了 area_fill='tint' 给同色相深描边，否则原色。"""
    if theme and theme.get("area_fill") == "tint":
        return edge_tone(hex)
    return hex


# ── AF 调色板注册表（v8.3.5 起；所有默认色板在此单一来源） ────────────
# 分类色板：OKLCH 亮度阶梯构造（灰度可分）+ 色相分离（duplicate 红绿对规避）
PALETTES = {
    "atlas": ["#2c6194", "#c05b6e", "#005956", "#cea856",
              "#4d2456", "#99cedf", "#8a8a8a", "#0b1017"],
    # v8.6.0 Atelier 暖编辑部板：保 atlas L/C 几何（过闸 dp ΔE10 零问题）+ 暖色相性格；
    # 面积标记由 area_fill=tint 出浅档（见 tint_fill/edge_tone）
    "atelier": ["#2b5074", "#99624c", "#266b64", "#b9a272",
                "#3f2007", "#90c0d0", "#8e8881", "#060301"],
    # v9.0.0 主题系统 v3：aesthete 语域族——editorial(暖纸出版)/gallery(冷调画廊)/
    # product(冷暖 ledger)/deep-pine(暗底 Pine 身份)
    "editorial": ["#e6c8a8", "#2d5a8e", "#001e09", "#c38b49", "#c59ae2", "#003164", "#9a5456", "#4c82c2"],
    "gallery": ["#012f55", "#004a4b", "#6f4b17", "#406b95", "#348b8b", "#b18958", "#7facd9", "#7acfcf"],
    "product": ["#4e1c05", "#184269", "#684f12", "#1c766e", "#a56c54", "#6a96c2", "#bfa46a", "#7dcfc5"],
    "deep-pine": ["#5aabce", "#4c7989", "#000901", "#421f0e", "#97d7fd", "#d1b293", "#62947f", "#775f00"],
}

# 色带锚点 {位置: (OKLCH L, C, h)}；L 单调是硬约束（ramp_probe 锁）
CMAP_ANCHORS = {
    "af_fjord": {0.0: (0.93, 0.020, 220), 0.25: (0.75, 0.050, 215),
                 0.50: (0.58, 0.080, 212), 0.75: (0.42, 0.080, 222),
                 1.0: (0.26, 0.070, 230)},
    "af_ember": {0.0: (0.94, 0.020, 85), 0.25: (0.76, 0.060, 80),
                 0.50: (0.58, 0.110, 65), 0.75: (0.40, 0.120, 50),
                 1.0: (0.24, 0.100, 30)},
    "af_moss": {0.0: (0.94, 0.020, 120), 0.33: (0.72, 0.050, 135),
                0.66: (0.48, 0.070, 150), 1.0: (0.24, 0.070, 165)},
    "af_dusk": {0.0: (0.35, 0.090, 225), 0.25: (0.62, 0.075, 215),
                0.50: (0.965, 0.012, 90), 0.75: (0.62, 0.090, 45),
                1.0: (0.38, 0.090, 30)},
    # 有序多类回退（>8 类）：单一色相明度阶梯，灰度可分
    "af_ordinal": {0.0: (0.80, 0.060, 215), 0.5: (0.55, 0.085, 215),
                   1.0: (0.25, 0.065, 225)},
}

# ── v8.3.7 语义配色角色（跨面板一色一义） ────────────────────────────
# 角色 = 数据语义（对照/处理/疾病/获益），不是色名。色值取 atlas 族，
# 保证与分图型默认同一视觉体系；显式 roles 映射优先，--semantic on 时
# 再按名称关键词自动识别（中英双语）。
SEMANTIC_ROLES = {
    "control": "#8a8a8a",    # 对照/基线/安慰剂
    "treatment": "#2c6194",  # 处理/干预/新方案
    "disease": "#c05b6e",    # 疾病/风险/上调
    "benefit": "#005956",    # 获益/保护/下调
    "secondary": "#8a6430",  # 次级对比（深赭；线/点直接达标，避免被细元素压暗改写）
    "tertiary": "#4d2456",   # 第三/四类
    "muted": "#b3b3b3",      # 不显著/背景
}
ROLE_ALIASES = {
    "ctrl": "control", "placebo": "control", "baseline": "control",
    "对照": "control", "基线": "control", "安慰剂": "control",
    "treat": "treatment", "intervention": "treatment", "处理": "treatment",
    "治疗": "treatment", "干预": "treatment", "实验组": "treatment",
    "case": "disease", "patient": "disease", "risk": "disease",
    "疾病": "disease", "患者": "disease", "病例": "disease", "高风险": "disease",
    "protect": "benefit", "保护": "benefit", "获益": "benefit", "改善": "benefit",
    "次级": "secondary", "第三": "tertiary", "背景": "muted", "不显著": "muted",
}
ROLE_KEYWORDS = {
    "control": ("control", "placebo", "baseline", "对照", "基线", "安慰剂", "空白"),
    "treatment": ("treat", "intervention", "处理", "治疗", "干预", "实验组", "新方案"),
    "disease": ("disease", "case", "patient", "risk", "疾病", "患者", "病例", "高风险"),
    "benefit": ("benefit", "protect", "保护", "获益", "改善"),
    "secondary": ("secondary", "次级"),
}
_ROLE_NAMES = set(SEMANTIC_ROLES)


def normalize_role(role):
    """角色名归一（别名→标准角色；未知返回 None）。"""
    r = str(role or "").strip().lower()
    r = ROLE_ALIASES.get(r, r)
    return r if r in _ROLE_NAMES else None


def role_of(name, roles=None, auto=False):
    """显式 roles 映射优先；auto=True 时按名称关键词识别。返回标准角色或 None。"""
    if isinstance(roles, dict) and str(name) in roles:
        return normalize_role(roles.get(str(name)))
    if not auto:
        return None
    low = str(name).lower()
    for role, kws in ROLE_KEYWORDS.items():
        if any(k in low for k in kws):
            return role
    return None


def semantic_colors(names, base="atlas", roles=None, auto=False, role_hex=None, fallback=None):
    """与 names 等长的语义色列表；未命中角色的系列按分类板顺位取色。

    role_hex 可覆盖角色基准色（品牌 token：{control:"#..", treatment:"#.."}）。"""
    pal = list(fallback or PALETTES[base])
    tbl = dict(SEMANTIC_ROLES, **(role_hex or {}))
    out = []
    for i, n in enumerate(names):
        role = role_of(n, roles=roles, auto=auto)
        out.append(tbl.get(role) or pal[i % len(pal)])
    return out


def apply_semantic_theme(theme, data, theme_key=None, has_palette=False, auto=False):
    """按数据 roles（或 --semantic on 自动识别）替换 theme['colors']。

    仅默认主题（atlas/atelier）且未显式 --palette 时生效；返回 (theme, used, ignored)。
    used=命中角色数；ignored=声明了 roles 但主题不是 atlas 时为 True（调用方提示）。"""
    t = dict(theme)
    key = theme_key or t.get("theme_key")
    if not isinstance(data, dict):
        return t, 0, False
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else None
    if not roles and not auto:
        return t, 0, False
    _ro = t.get("role_overrides") if isinstance(t, dict) else None
    if key not in ("atlas", "atelier") or has_palette:  # v8.6.0 atelier 同权；显式 --palette 优先（文件 roles 也整体让位，v8.4.3 修复）
        if roles or auto:
            print("[ignored] 语义角色层（roles/--semantic）仅在默认主题（atlas/atelier）"
                  "且未显式 --palette 时生效", file=sys.stderr)
        return t, 0, bool(roles)
    ser = data.get("series") or data.get("datasets") or {}
    if not isinstance(ser, dict) or not ser:
        return t, 0, False
    names = list(ser.keys())
    hit = [n for n in names if role_of(n, roles=roles, auto=auto)]
    if hit:
        t["colors"] = semantic_colors(names, "atlas", roles=roles, auto=auto,
                                      role_hex=_ro, fallback=t.get("colors"))
        t["_semantic_applied"] = True  # v8.6.0：语义「一色一义」契约——面积 tint 不得稀释
        print(f"[semantic] 已按语义角色取色 {len(hit)} 个系列"
              "（对照=灰/处理=主色/疾病=玫瑰/获益=深青）", file=sys.stderr)
    return t, len(hit), False


# ── v8.5.1：色族分层板（families）────────────────────────────────────
def parse_family_spec(spec):
    """'3x3' / '3×3' / '3,3' → (n_groups, n_within)。非法规格 raise ValueError。"""
    import re as _re
    m = _re.fullmatch(r"\s*(\d+)\s*[x×,]\s*(\d+)\s*", str(spec or ""))
    if not m:
        raise ValueError(f"规格 {spec!r} 应为 组数x档数（如 3x3）")
    g, w = int(m.group(1)), int(m.group(2))
    if not (1 <= g <= 6 and 1 <= w <= 6):
        raise ValueError(f"组数 {g} 或档数 {w} 超界（组 1-6、档 1-6）")
    return g, w


def families(n_groups=3, n_within=3, base="atlas", order="dark_to_light"):
    """色族分层板：n_groups 个色族（取 atlas 基色相）× 族内 n_within 档明度阶梯。

    每族 OKLab L 0.42→0.80 等距升（CIELAB L*≈33→78；3 档 ΔL*≈22、4 档 ≈15，
    ≥12 可灰度分档）；色相取 atlas 6 锚之一（G 1-6）、色度随档位微收并做 gamut 映射。
    返回 [[hex...], ...]（族→档）。order='dark_to_light'（默认）或 'light_to_dark'。"""
    anchors = list(PALETTES[base])[:6]
    g = max(1, min(int(n_groups), 6))
    w = max(1, min(int(n_within), 6))
    lo, hi = 0.42, 0.80  # OKLab L 0..1（CIELAB L* ≈ 42→80 对应）
    ls = [lo] if w == 1 else [lo + (hi - lo) * k / (w - 1) for k in range(w)]
    if str(order).lower() == "light_to_dark":
        ls = list(reversed(ls))
    out = []
    for gi in range(g):
        hx = anchors[gi % len(anchors)]
        _L0, C0, h0 = hex_to_oklch(hx)
        fam = []
        for L in ls:
            c = max(0.02, min(C0, 0.19)) * 0.92
            fam.append(oklch_to_hex(L, c, h0))
        out.append(fam)
    return out


def families_colors(n_groups=3, n_within=3, **kw):
    """families() 的扁平化：族优先（group-major）展开为系列色彩序列。"""
    return [c for fam in families(n_groups, n_within, **kw) for c in fam]


def families_colors_cli(spec):
    """CLI --palette-family：解析规格→扁平色板；非法规格显式 ERROR + exit 2。"""
    try:
        g, w = parse_family_spec(spec)
    except ValueError as e:
        print(f"ERROR: --palette-family {e}", file=sys.stderr)
        raise SystemExit(2)
    cols = families_colors(g, w)
    print(f"[palette-family] {g} 组 × {w} 档 = {len(cols)} 色（族内明度阶梯；组优先展开）",
          file=sys.stderr)
    return cols


def cmap_colors(name, n=9):
    """取已注册色带的 n 级采样（用于色阶探针与离散档位）。"""
    return ramp(CMAP_ANCHORS[name], n)


def categorical(n, base="atlas"):
    """分类色请求：n≤8 用 atlas 前 n 色；n>8 自动切换明度阶梯（避免色相/灰度塌陷）。"""
    if n <= 0:
        return []
    if n <= len(PALETTES[base]):
        return PALETTES[base][:n]
    # >8 类：单一色相明度阶梯（避免色相堆叠与灰度塌陷）
    return ramp(CMAP_ANCHORS["af_ordinal"], n)


def palette_metrics(pal):
    """v8.4.0：色板可访问性度量（全对最小灰度差 + CVD 最小 ΔE00/ΔE76）。

    灰度=任意两色 L* 差的最小值（并给最差对）；CVD 门禁用 CIEDE2000
    （内建 Viénot 线性矩阵模拟），ΔE76 仅作信息值（非门禁）。"""
    import itertools
    pairs = list(itertools.combinations([str(c) for c in pal], 2))
    if not pairs:
        return {}
    def _dl(a, b):
        return abs(lstar(a) - lstar(b))
    gp = min(pairs, key=lambda ab: _dl(*ab))
    best = {"delta_l": _dl(*gp), "pair": list(gp)}
    cvd = {}
    for kind in ("deutan", "protan", "tritan"):
        sims = [(c, simulate_cvd(c, kind)) for c in pal]
        mins = None
        for (a, sa), (b, sb) in itertools.combinations(sims, 2):
            d00 = delta_e00(sa, sb)
            if mins is None or d00 < mins[0]:
                mins = (d00, (a, b), sa, sb)
        if mins:
            lab_a, lab_b = hex_to_lab(mins[2]), hex_to_lab(mins[3])
            d76 = sum((x - y) ** 2 for x, y in zip(lab_a, lab_b)) ** 0.5
            cvd[kind] = {"min_delta_e00": round(mins[0], 1),
                         "min_delta_e76": round(d76, 1),
                         "pair": list(mins[1])}
    return {"grayscale": best, "cvd": cvd,
            "cvd_problems": sum(1 for v in cvd.values() if v["min_delta_e00"] < 10.0),
            "cvd_metric": "CIEDE2000 on Machado-2009 severity-1.0 simulation"}


def palette_cmap(colors, name="af_custom"):
    """由任意 hex 序列构建线性连续色阶（--palette 注热图用）。"""
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list(name, [str(c) for c in colors])


_REGISTERED = [False]


def register_colormaps():
    """注册 af_* 色带到 matplotlib 注册表（幂等）。"""
    if _REGISTERED[0]:
        return
    from matplotlib.colors import LinearSegmentedColormap
    import matplotlib
    for name, anchors in CMAP_ANCHORS.items():
        cm = LinearSegmentedColormap.from_list(name, ramp(anchors, 256))
        try:
            matplotlib.colormaps.register(cm, name=name)
            matplotlib.colormaps.register(cm.reversed(), name=name + "_r")
        except ValueError:
            pass  # 已注册（重复 import 场景）
    _REGISTERED[0] = True


try:  # 导入即注册（matplotlib 缺失时静默；渲染路径必有 matplotlib）
    register_colormaps()
except Exception:
    pass


# ── v8.3.6 分图型默认色板（族级默认；只作用于 atlas 默认主题） ─────────
FAMILY_ORDINAL = {"ridgeline", "stacked_bar"}   # 有序族：单一色相明度阶梯
FAMILY_SINGLE = {"bar", "hbar", "horizontal_bar", "line", "lollipop"}  # 单序列用主色
FAMILY_GROUP = {"lollipop"}  # 组着色族：data['group'] 的不同取值数=颜色数


def series_count(chart_type, data):
    """推断系列数：dict series/datasets 的键数；组着色族按 group 去重数。"""
    if not isinstance(data, dict):
        return 1
    d = data.get("series") or data.get("datasets") or {}
    if isinstance(d, dict) and d:
        return len(d)
    if chart_type in FAMILY_GROUP:
        g = data.get("group")
        if isinstance(g, (list, tuple)) and g:
            uniq = {str(x) for x in g if str(x).strip()}
            if uniq:
                return len(uniq)
    return 1


def family_colors(chart_type, n, base="atlas"):
    """族级默认色：有序族→明度阶梯；单序列→主色；其余→完整分类板。

    未识别图型必须保留整板（venn/forest/flow 等按固定索引取色，缩板会越界）；
    单色化简只对 FAMILY_SINGLE 且确为单系列时生效。"""
    if chart_type in FAMILY_ORDINAL:
        return ramp(CMAP_ANCHORS["af_ordinal"], max(2, int(n)))
    if chart_type in FAMILY_SINGLE and int(n) <= 1:
        return [PALETTES[base][0]]
    return list(PALETTES[base])


def apply_family_theme(theme, chart_type, data, theme_key=None, has_palette=False):
    """按图型族替换 theme['colors']（仅默认主题 atlas/atelier、且未显式 --palette 时；
    v8.6.0：base 跟随主题色板——atelier 单序列取 atelier 主色而非 atlas 钢蓝）。"""
    t = dict(theme)
    key = theme_key or t.get("theme_key")
    if key in ("atlas", "atelier") and not has_palette:
        base = key if key in PALETTES else "atlas"
        t["colors"] = family_colors(chart_type, series_count(chart_type, data), base=base)
    return t
