# -*- coding: utf-8 -*-
"""token_sheet.py — tokens 命令实现体:色板 → 全套语义设计令牌(CSS + JSON)。

在 scaffold_kit 的角色派生(自动调墨)之上补工程语义层:
  色 token 带明暗双幕(bg/ink 与 night/on-night 交叉成对,页面可混排明暗幕) +
  --accent(图形用)与 --accent-ink(文字用)分离——强调色直接做正文是常见翻车点,
  不达标自动爬坡调墨并给出达标值;字阶/间距/圆角/动效 token 一并发出。
tokens.json 记录全部实测对比度 + 指纹互锁(sha256 输入+裁决),验收可对账。
零依赖(纯 stdlib),被 palette_forge.py 的 cmd_tokens 调用。
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scaffold_kit import derive, _contrast, _mix  # noqa: E402

SPACE_SCALE = [4, 8, 12, 16, 24, 32, 48, 64, 96, 128]
RADII = [("sm", 8), ("md", 12), ("lg", 16), ("xl", 24)]
MOTION = [("dur-1", "150ms"), ("dur-2", "300ms"), ("dur-3", "600ms"),
          ("ease-out", "cubic-bezier(.2,.6,.2,1)"),
          ("ease-in-out", "cubic-bezier(.65,0,.35,1)"),
          ("ease-enter", "cubic-bezier(.16,1,.3,1)")]
FONTS = [
    ("font-serif", "'Noto Serif SC','Source Han Serif SC','Songti SC',Georgia,serif"),
    ("font-sans", "-apple-system,'PingFang SC','Microsoft YaHei','Segoe UI',sans-serif"),
    ("font-mono", "ui-monospace,'SF Mono',Consolas,'JetBrains Mono',monospace"),
]


def scale12(hexes):
    """五色 → 12 步语义阶(Radix 式):1 最浅…12 最深,浅暗双模式共用语义。
    色板色按亮度秩映射到对应档,再向目标亮度微调(与白/黑混合)。"""
    uniq = []
    for h in hexes:
        h = h.upper().lstrip("#")
        if len(h) == 6 and h not in uniq:
            uniq.append(h)

    def lum(h):
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def tint(h, k):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return "".join(f"{round(v + (255 - v) * k):02X}" for v in (r, g, b))

    def shade(h, k):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return "".join(f"{round(v * (1 - k)):02X}" for v in (r, g, b))

    ranked = sorted(uniq, key=lum)                     # 浅→深
    n = len(ranked)
    steps = {}
    for i in range(1, 13):
        tpos = (i - 1) / 11
        idx = min(n - 1, round(tpos * (n - 1)))
        base = ranked[idx]
        target = 0.97 - (i - 1) * 0.76 / 11
        h = base
        for _ in range(8):
            cur = lum(h)
            diff = target - cur
            if abs(diff) < 0.02:
                break
            h = tint(h, 0.25) if diff > 0 else shade(h, 0.25)
        steps[i] = h.upper()
    return steps


# -- Radix 12 角色(0.29 对齐官方 docs/palette-composition/understanding-the-scale) --
# 每步绑定一个具体 UI 角色;11/12(文字)对 step-2 底保证 APCA Lc 60/90(APCA 0.1.9;
# Radix 官方口径——检索层曾传"WCAG 4.5:1",以官方页为准)。黄/琥珀/橙阶在 Radix
# 本身存在例外(社区 issue),我们由派生器调墨强制达标,不留例外。
STEP_ROLES = ["app-bg", "sub-bg", "el-bg", "el-hover-bg", "el-active-bg",
              "border-subtle", "border", "border-hover",
              "solid", "solid-hover", "text-low", "text-high"]
APCA_TARGET = {"text-low": 60.0, "text-high": 90.0}   # 对 step-2 底


def _apca_lc(txt_hex, bg_hex):
    """APCA 0.1.9 Lc(|幅度|)。常数取 APCA-W3 公开算法(软钳 0.022/幂 0.56-0.62/×1.14)。"""
    def y(h):
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
        return 0.2126 * r ** 2.4 + 0.7152 * g ** 2.4 + 0.0722 * b ** 2.4

    def soft(v):
        return v + (0.022 - v) ** 1.414 if v < 0.022 else v

    yt, yb = soft(y(txt_hex)), soft(y(bg_hex))
    if yb > yt:                                  # 常规极性:深字浅底
        lc = (yb ** 0.56 - yt ** 0.57) * 1.14
    else:                                        # 逆极性:浅字深底
        lc = (yt ** 0.57 - yb ** 0.62) * 1.14
    return abs(lc) * 100.0


def tune_text_steps(steps, targets=None, floors=None):
    """0.29 文字步对比保证:step 11/12 对 step-2 底调墨到位(APCA Lc≥target)。
    方向=向黑加压(scale12 恒 1 最浅 12 最深,常规极性)。
    targets=理想值(可因底色物理上限不可达——Lc 上限由底色亮度决定);
    floors=硬底线(默认 APCA_TARGET=60/90),到纯黑仍低于硬底线=拒绝产出。
    返回 (steps, {role: 实测Lc})。"""
    targets = targets or dict(APCA_TARGET)
    floors = floors or dict(APCA_TARGET)
    out = dict(steps)

    def shade(h, k):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return "".join(f"{round(v * (1 - k)):02X}" for v in (r, g, b))

    step2 = out[2]
    measured = {}
    for role, want in targets.items():
        idx = STEP_ROLES.index(role) + 1
        floor = floors.get(role, APCA_TARGET.get(role, 60.0))
        h = out[idx]
        lc = _apca_lc(h, step2)
        for k in range(1, 25):
            if lc >= want:
                break
            h = shade(h, k / 24.0)
            lc = _apca_lc(h, step2)
        if lc < floor:
            raise ValueError(
                "token_sheet: 文字步 %s 调墨到纯黑仍 Lc %.1f < 硬底线 %.0f(对 step-2 #%s)"
                " —— 派生器拒绝产出(0.29 保证:文字步不达底线不发货)"
                % (role, lc, floor, step2))
        out[idx] = h
        measured[role] = round(lc, 1)
    return out, measured


def _tune_text(hex_fg, hex_bg, need=4.5):
    """把前景调到达标:按明度关系选向黑压或向白提,逐级混合,返回(达标色, 实测比)。"""
    r = _contrast(hex_fg, hex_bg)
    if r >= need:
        return hex_fg, r
    toward = "000000" if _lum(hex_fg) <= _lum(hex_bg) else "FFFFFF"
    for k in range(1, 21):
        cand = _mix(hex_fg, toward, k / 20.0)
        r = _contrast(cand, hex_bg)
        if r >= need:
            return cand, r
    return hex_fg, r


def _dtcg_color(hex6):
    """#RRGGBB -> DTCG 2025.10 color 值(srgb 分量 0-1 + hex 伴生)。"""
    h = hex6.lstrip("#").upper()
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return {"colorSpace": "srgb", "components": [round(r / 255.0, 4),
                                                  round(g / 255.0, 4),
                                                  round(b / 255.0, 4)],
            "hex": "#" + h}


def _dtcg_dim(px):
    return {"value": float(px), "unit": "px"}


def _dtcg_dur(ms):
    return {"value": float(ms), "unit": "ms"}


def _bezier(s):
    nums = [float(x) for x in re.findall(r"-?\d*\.?\d+", s)]
    return nums[:4]


def build_dtcg(t, name, verdict, fingerprint, contrast):
    """语义 token -> DTCG 2025.10 结构($type 分组 + 别名 + $extensions 证据)。"""
    dtcg = {
        "$description": "aesthete-agent semantic tokens — %s" % (name or "palette"),
        "$extensions": {"aesthete": {
            "verdict": verdict, "fingerprint": fingerprint,
            "contrast": contrast, "format": "DTCG/2025.10"}},
        "color": {"$type": "color"},
        "font": {"$type": "fontFamily"},
        "space": {"$type": "dimension"},
        "radius": {"$type": "dimension"},
        "motion": {"duration": {"$type": "duration"},
                   "easing": {"$type": "cubicBezier"}},
        "semantic": {"$type": "color"},
    }
    for k, v in t.items():
        dtcg["color"][k.replace("_", "-")] = {"$value": _dtcg_color(v)}
    for k, v in FONTS:
        dtcg["font"][k.replace("font-", "")] = {"$value": v}
    dtcg["space"]["base"] = {"$value": _dtcg_dim(8),
                             "$description": "母变量:改一个数全阶联动"}
    for i, px in enumerate(SPACE_SCALE, 1):
        dtcg["space"]["s%d" % i] = {"$value": _dtcg_dim(px)}
    for suf, px in RADII:
        dtcg["radius"][suf] = {"$value": _dtcg_dim(px)}
    for k, v in MOTION:
        if k.startswith("dur-"):
            nm = {"dur-1": "fast", "dur-2": "base", "dur-3": "slow"}.get(k, k)
            dtcg["motion"]["duration"][nm] = {"$value": _dtcg_dur(v.replace("ms", ""))}
        else:
            dtcg["motion"]["easing"][k] = {"$value": _bezier(v)}
    for k in ("bg", "bg-raised", "ink", "ink-muted", "line", "accent", "accent-ink"):
        dtcg["semantic"][k] = {"$value": "{color.%s}" % k}
    return dtcg


DTCG_TYPES = {"color", "dimension", "fontFamily", "duration", "cubicBezier",
              "number", "boolean", "string", "shadow", "strokeStyle", "border",
              "transition", "gradient", "typography"}


def validate_dtcg(root):
    """DTCG 2025.10 结构/类型/别名/循环校验;返回问题列表(空=通过)。纯 stdlib。"""
    problems = []
    if not isinstance(root, dict):
        return ["根节点必须是对象"]
    leaves = {}

    def walk(node, path, inherited):
        t = node.get("$type", inherited)
        if "$value" in node:
            leaves[path] = node["$value"]
            if t is None:
                problems.append("%s: 缺 $type" % path)
            elif t not in DTCG_TYPES:
                problems.append("%s: 未知 $type %r" % (path, t))
            v = node["$value"]
            if isinstance(v, str) and v.startswith("{") and v.endswith("}"):
                pass
            elif t == "color":
                if not (isinstance(v, dict) and isinstance(v.get("colorSpace"), str)
                        and isinstance(v.get("components"), list) and len(v["components"]) in (3, 4)):
                    problems.append("%s: color 值需 {colorSpace, components[3|4]}" % path)
            elif t in ("dimension", "duration"):
                if not (isinstance(v, dict) and isinstance(v.get("value"), (int, float))
                        and isinstance(v.get("unit"), str)):
                    problems.append("%s: %s 值需 {value, unit}" % (path, t))
            elif t == "cubicBezier":
                if not (isinstance(v, list) and len(v) == 4
                        and all(isinstance(x, (int, float)) for x in v)
                        and all(0 <= x <= 1 for x in v[:2])):
                    problems.append("%s: cubicBezier 需 4 数且 x∈[0,1]" % path)
            elif t == "fontFamily":
                if not (isinstance(v, str) or (isinstance(v, list) and all(isinstance(x, str) for x in v))):
                    problems.append("%s: fontFamily 需字符串或字符串数组" % path)
        for k, c in node.items():
            if k.startswith("$"):
                continue
            if not isinstance(c, dict):
                problems.append("%s.%s: 节点必须是对象" % (path, k) if path else "%s: 节点必须是对象" % k)
                continue
            walk(c, (path + "." + k) if path else k, t)

    walk(root, "", None)
    graph = {p: v[1:-1] for p, v in leaves.items()
             if isinstance(v, str) and v.startswith("{") and v.endswith("}")}
    for p, ref in graph.items():
        if ref not in leaves:
            problems.append("%s: 别名目标不存在 {%s}" % (p, ref))
    for start in graph:
        seen, cur = set(), start
        while cur in graph:
            if cur in seen:
                problems.append("%s: 别名循环" % start)
                break
            seen.add(cur)
            cur = graph[cur]
    return problems


def _lum(h):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _ratio(t):
    return "%.2f" % t if t < 10 else "%.1f" % t


def build_tokens(hexes, name="", brand="", dark=False, need=4.5):
    """色板 → (tokens dict, ratios dict, problems list)。全部墨色自动调墨到位。
    need=调墨目标(0.29 --contrast:standard 4.5 / high 7.0,AAA 向)。"""
    d = derive({"hexes": hexes}, brand or name or "Brand", "", "")
    night, pale = d["NIGHT"], d["PALE"]
    card, ink2, mist = d["CARD"], d["INK2"], d["MIST"]
    accent, line = d["ACCENT"], d["LINE"]
    surface = d["SURFACE"]

    if dark:
        bg = night
        bg_raised = _mix(night, "FFFFFF", 0.07)
        ink = pale
        ink_muted = mist
        line_c = _mix(night, "FFFFFF", 0.14)
        paper, on_paper = pale, night
    else:
        bg = pale
        bg_raised = card
        ink = night
        ink_muted = ink2
        line_c = line
        paper, on_paper = night, pale

    ink, r_ink = _tune_text(ink, bg, need)
    ink_muted = _tune_text(ink_muted, bg, need)[0]
    ink_muted = _tune_text(ink_muted, bg_raised, need)[0]
    on_paper = _tune_text(on_paper, paper, need)[0]
    accent_ink, r_acc = _tune_text(accent, bg, need)
    on_night = _tune_text(pale, night, need)[0]
    on_night_muted = _tune_text(mist, night, need)[0]

    t = {
        "bg": bg, "bg_raised": bg_raised, "ink": ink, "ink_muted": ink_muted,
        "line": line_c, "accent": accent, "accent_ink": accent_ink,
        "accent_soft": _mix(accent, bg, 0.78),
        "night": night, "on_night": on_night, "on_night_muted": on_night_muted,
        "surface": surface, "paper": paper, "on_paper": on_paper,
    }
    ratios = {
        "ink/bg": _contrast(t["ink"], t["bg"]),
        "ink_muted/bg": _contrast(t["ink_muted"], t["bg"]),
        "ink_muted/bg_raised": _contrast(t["ink_muted"], t["bg_raised"]),
        "on_paper/paper": _contrast(t["on_paper"], t["paper"]),
        "on_night/night": _contrast(t["on_night"], t["night"]),
        "on_night_muted/night": _contrast(t["on_night_muted"], t["night"]),
        "accent_ink/bg": _contrast(t["accent_ink"], t["bg"]),
        "accent/bg(图形≥3)": _contrast(t["accent"], t["bg"]),
    }
    problems = []
    for k in ("ink/bg", "ink_muted/bg", "ink_muted/bg_raised",
              "on_paper/paper", "on_night/night", "on_night_muted/night", "accent_ink/bg"):
        if ratios[k] < need:
            problems.append(f"{k} = {ratios[k]:.2f} < {need}")
    return t, ratios, problems


def emit(hexes, name="", brand="", dark=False, out_base="tokens", contrast="standard"):
    """生成 tokens.css + tokens.json;返回(dict 摘要, 退出码)。
    contrast(0.29 --contrast 旋钮):standard=APCA Lc 60/90;high=75/95(AAA 向,
    Linear 式"对比度即无障碍旋钮")。"""
    need = 7.0 if contrast == "high" else 4.5
    t, ratios, problems = build_tokens(hexes, name, brand, dark, need=need)
    verdict = "PASS" if not problems else "FAIL"

    def c(k):
        return "#" + t[k]

    lines = [
        "/* %s — aesthete-agent tokens(0.9.0)" % (name or "palette"),
        "   色板: " + " ".join("#" + h.upper() for h in hexes),
        "   模式: %s · 裁决 %s" % ("dark-primary" if dark else "light-primary", verdict),
        "   墨色已按对比度自动调墨;数值注释为 WCAG 实测比。*/",
        ":root{",
        "  color-scheme: light dark;  /* 0.45:原生控件/滚动条跟随系统幕 */",
    ]
    rows = [
        ("--bg", t["bg"], "大底(与 --ink %s:1)" % _ratio(ratios["ink/bg"])),
        ("--bg-raised", t["bg_raised"], "卡片面(次字 %s:1)" % _ratio(ratios["ink_muted/bg_raised"])),
        ("--ink", t["ink"], "主字(%s:1)" % _ratio(ratios["ink/bg"])),
        ("--ink-muted", t["ink_muted"], "次字/说明(%s:1)" % _ratio(ratios["ink_muted/bg"])),
        ("--line", t["line"], "发丝线/分隔"),
        ("--accent", t["accent"],
         "强调·图形/色块(图形比 %s:1)%s" % (
             _ratio(ratios["accent/bg(图形≥3)"]),
             ";做正文请用 --accent-ink" if ratios["accent_ink/bg"] > ratios["accent/bg(图形≥3)"] else "")),
        ("--accent-ink", t["accent_ink"], "强调·文字(%s:1)" % _ratio(ratios["accent_ink/bg"])),
        ("--accent-soft", t["accent_soft"], "强调柔态:标签底/hover 面"),
        ("--night", t["night"], "暗幕大底(明暗旅程的暗段)"),
        ("--on-night", t["on_night"], "暗幕主字(%s:1)" % _ratio(ratios["on_night/night"])),
        ("--on-night-muted", t["on_night_muted"], "暗幕次字(%s:1)" % _ratio(ratios["on_night_muted/night"])),
        ("--paper", t["paper"], "反幕大底(暗页中的亮节)"),
        ("--on-paper", t["on_paper"], "反幕主字(%s:1)" % _ratio(ratios["on_paper/paper"])),
    ]
    lines += ["  %s:#%s;  /* %s */" % (k, v, note) for k, v, note in rows]
    for k, v in FONTS:
        lines.append("  --%s:%s;" % (k, v))
    # 0.32 间距母变量派生(Tailwind v4 模式):全部间距 = calc(--spacing × 倍数)
    lines.append("  --spacing:8px;  /* 母变量:改一个数,全间距阶联动 */")
    for i, (mult, s) in enumerate(zip((0.5, 1, 1.5, 2, 3, 4, 6, 8, 12, 16), SPACE_SCALE), 1):
        lines.append("  --s%d:calc(var(--spacing) * %g);  /* %dpx */" % (i, mult, s))
    for suf, v in RADII:
        lines.append("  --r-%s:%dpx;" % (suf, v))
    for k, v in MOTION:
        lines.append("  --%s:%s;" % (k, v))
    lines += [
        "}",
        "/* 用法:明暗幕成对使用——暗段容器底 var(--night) 字 var(--on-night);",
        "   减动效:@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}} */",
    ]
    css = "\n".join(lines) + "\n"

    payload = {
        "name": name, "brand": brand, "dark_primary": bool(dark),
        "palette": [h.upper() for h in hexes],
        "tokens": {k: "#" + v for k, v in t.items()},
        "ratios": ratios, "problems": problems, "verdict": verdict,
    }
    payload["fingerprint"] = hashlib.sha256(
        ("aesthete-tokens/v1|" + ",".join(h.upper() for h in sorted(hexes)) +
         ("|dark" if dark else "|light") + "|" + verdict).encode("utf-8")).hexdigest()

    with open(out_base + ".css", "w", encoding="utf-8", newline="\n") as f:
        f.write(css)
    # 12 步语义阶(0.29 对齐 Radix 官方角色;文字步 APCA Lc 保证;OKLCH 注释+color-mix 派生)
    try:
        raw12 = scale12([h.lstrip("#").upper() for h in hexes])
        lc_targets = {"text-low": 75.0, "text-high": 92.0} if contrast == "high" \
            else dict(APCA_TARGET)
        steps12, lc_measured = tune_text_steps(raw12, lc_targets,
                                               floors=dict(APCA_TARGET))
        payload["scale12"] = {STEP_ROLES[i - 1]: steps12.get(i) for i in range(1, 13)}
        payload["scale12_apca"] = lc_measured
        payload["scale12_contrast"] = contrast
        try:
            from palette_forge import oklch_from_hex
            okl = lambda hx: "oklch(%.3f %.3f %.1f)" % oklch_from_hex("#" + hx)
        except Exception:
            okl = lambda hx: ""
        block = ("\n/* 12 步语义阶(0.29 对齐 Radix 角色;文字步对 step-02-sub-bg 保证 "
                 "APCA Lc %s;OKLCH 注释=感知坐标,color-mix 派生透明变体) */\n:root{\n"
                 % ("/".join("%.0f" % v for v in lc_targets.values())))
        for i, role in enumerate(STEP_ROLES, 1):
            hx = steps12.get(i, "CCCCCC")
            o = okl(hx)
            block += f"  --step-{i:02d}-{role}: #{hx};" + (f"  /* {o} */" if o else "") + "\n"
            if o:                                   # 0.32:OKLCH 伴生变量(感知空间直接接线)
                block += f"  --step-{i:02d}-{role}-ok: {o};\n"
        for i in (2, 3, 4, 5):                      # 面态步的 12% 透明变体(hover/柔底)
            role = STEP_ROLES[i - 1]
            hx = steps12.get(i, "CCCCCC")
            block += (f"  --step-{i:02d}-{role}-a12: color-mix(in oklab, #{hx} 12%, transparent);\n")
        block += "}\n"
        # 0.37 双向别名:主幕之外,对侧幕随系统 scheme 换幕(light 主→dark 别名;dark 主→light 别名)
        try:
            alt_dark = not dark
            vt, _vr, _vp = build_tokens([h.lstrip("#").upper() for h in hexes],
                                        name, brand, dark=alt_dark, need=need)
            scheme = "dark" if alt_dark else "light"
            block += (f"/* {scheme} 别名(0.37 双向):跟随系统 scheme 换幕——六核心面/墨 */\n"
                      f"@media (prefers-color-scheme: {scheme}){{\n:root{{\n")
            for k in ("bg", "bg_raised", "ink", "ink_muted", "line"):
                block += f"  --{k.replace('_', '-')}:#{vt[k]};\n"
            block += "}\n}\n"
        except Exception:
            pass
        css = css + block
        with open(out_base + ".css", "w", encoding="utf-8", newline="\n") as f2:
            f2.write(css)
    except ValueError as e:
        raise
    except Exception:
        payload["scale12"] = {}
    with open(out_base + ".json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    dtcg = build_dtcg(t, name, verdict, payload["fingerprint"], contrast)
    with open(out_base + ".dtcg.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dtcg, f, ensure_ascii=False, indent=1)
    payload["dtcg"] = out_base + ".dtcg.json"
    return payload, (0 if verdict == "PASS" else 1)
