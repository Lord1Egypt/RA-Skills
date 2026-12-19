#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lint_page.py — HTML 交付前的静态审计(机制,非散文)。

检查:
  1. 色板漂移   — 页面实际使用的颜色 vs 声明色板(未声明的"私货色"逐个点名)。
      声明板来源(缺省顺序): 1) --palette 显式给; 2) 缺省 -> 读被检 HTML 的 meta 板声明
        name="aesthete-palette" content="RRGGBB,..."(引擎产物自带,scene_kit/scaffold_kit 注入);
        两者都没有 -> 记 1 条 P1(声明板未知,漂移闸无法执法),其余字号/渐变/黑名单/emoji 闸照常判。
      定级: 板外非近中性色 >=2 种 = P0(整套自造色阶 = 绕板,不是个别遗漏);恰好 1 种 = P1
        (0.24 裁决:AE-N2 默认严之后 P2 永不进 rc = 私货色永久后门,故由 AE-B 的临时 P2 升回 P1;
         测试方实测当前树 scaffold 板外 0 种、scene 板外 1 种属近中性,升 P1 零新增红)。
      近中性判据见 chromatic() 注释:三条闸可复算;后续要更严只许调小阈值(判据只收紧不放松)。
  2. 黑名单族   — profile.json 的 banned hex 家族(中位数陷阱)
  3. 字号下限   — CSS 中的 px 字号低于 --floor 即点名(投影件建议 24-34)。
      AE-FONTGHOST(0.24):未被本页 DOM 命中的规则(幽灵规则,如 scene_css 全量内联进
      别场景的 .wall 规则)静态降级 P2 并打印覆盖面——静态闸只对"真会渲染的声明"执法,
      真判红交给渲染级 computed style(渲染闸才看得到 DOM)。
  4. 渐变剂量   — linear/radial/conic 渐变出现即 P0(审美铁律: 禁渐变, 纯色分层替代)
  5. emoji      — 出现 emoji 计 P2(除非品牌系统使用)
  6. --render evidence.json — 渲染级证据(render_probe.js 采集):主题 vs 档案、
     强调色剂量(areaRatio vs accent_max)、实测最小字号、最差对比对;
     缺 evidence 时剂量闸显式 [SKIP](点名未测什么、怎么补),绝不静默(AE-N3)。
  7. 动效纪律(0.40) — 有 animation/transition 必须有 prefers-reduced-motion 退场;
     时长 >600ms、transition:all、无退场的无限循环、view-transition-name 重名。

裁决:P0 存在或 P1>=1 即 exit 1(0.24 默认严;--lenient 过渡口径 P1>=2 ——
AE-N2 裁决(2026-11-18):旧 n_p1>=2 把"恰好 1 条 P1"永久吞成 rc=0,闸有牙被退出码口径阉掉;
同族 qc_kit 本就 n_p1>=1)。
纯 stdlib,无浏览器依赖;render_probe.js 由会话浏览器工具执行(见 SKILL 第 6 步闸门链)。
"""
import argparse
import json
import math
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PROFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "profile.json")
HEX_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")
FONT_RE = re.compile(r"font-size:\s*(\d+(?:\.\d+)?)px|font:\s*(?:(?:italic|oblique)\s+)?(?:bold\s+|bolder\s+|lighter\s+|[1-9]00\s+)?(?:[\d.]+\s*/\s*[\d.]+\s+)?(\d+(?:\.\d+)?)px")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2700-\u27BF\u2600-\u26FF]")

# -- 近中性判据(AE-B ③ / AE-NEUTRAL,可复算,零依赖) ---------------------------------
# 旧口径只有一条 `max-min < 30`(8-bit 跨度,无出处、无文档),它同时漏掉两类私货色:
#   深色带: #1B2233 跨度 24(<30 被豁免)但 HSV S_v=0.47、OKLab C*=0.034 —— 视觉上是一块有色相的墨;
#   浅中调带: #7F8C8C 跨度 13 被豁免,而它的 CIELAB 色度 abC*=4.97(远高于大平面最小可辨色度 dC*~1-2)。
# 一条线性阈值管不住"色相 x 明度"整个面,所以这里用**三条闸,任一命中即判"有色"(非近中性)**:
#   记 8-bit 通道 R,G,B 属于 [0,255]; C8 = max-min(绝对色度跨度); V = max(HSV 明度)
#   S_v = C8 / V (V=0 即纯黑 => S_v := 0)                                        HSV 饱和度 0..1
#   (L_ok, C_ok) = OKLab(Ottosson) 的明度与彩度 C* = sqrt(a^2 + b^2)             0..~0.4
#   闸1 绝对跨度:   C8 >= NEUTRAL_C8_ABS   (=30, 11.8%)   —— 旧口径原值,**没有调大**(调大=更多豁免)
#   闸2 深色相对:   C8 >= NEUTRAL_C8_MIN 且 S_v >= NEUTRAL_SV_MIN  (=12 且 0.20)
#   闸3 浅中调感知: L_ok >= NEUTRAL_L_MIN 且 C_ok >= NEUTRAL_C_OK  (=0.55 且 0.014)
#   近中性(near-neutral) <=> 三条都不命中
# 阈值出处(都能在 5 行内手算复现):
#   * 30/255 = 11.8%:沿用旧值不放宽 => 判据**单调收紧**,旧口径判"有色"的色这里一律仍判"有色"。
#   * 12/255 = 每通道约正负 4 的抖动带:跨度低于它的深色(纯灰、近黑墨)一律中性,
#     免得 #1E2028(设备框墨, C8=10, S_v=0.25)被闸2 误伤成私货。
#   * 0.20 = HSV 洗色带上界:S_v 低于 20% 是灰/纸/米白族;深板青 #1B2233 的 0.47 稳稳越过。
#   * OKLab C* 0.014:实测换算 = CIELAB 色度 4.6~5.0(本文件自证里逐条打印),即最小可辨色度 dC*~1-2
#     的 2~3 倍 => 不会因轻微去饱和误报;而板外带调灰 #9AA8A0(abC* 6.93)、#9FB3BC(8.52)都在闸内。
#     明度门 0.55 不可省:#1E2028 的 C*(0.0155)与父例 #7F8C8C(0.0151)几乎相同,**只有明度能把
#     "深墨带"与"浅中调带"分开**(L=0.245 对 0.630);深色带靠闸2,浅色带靠闸3,互不越界。
#   * 方向纪律:后续要更严只允许**调小** C_OK / SV_MIN 或调小 L_MIN;调大 = 更多颜色静默豁免 = AE-NEUTRAL 复发。
# 算例(每条可手算): #1E2028 C8=10,L=0.245 => 中性; #1B2233 S_v=0.47 => 有色(闸2);
#   #7F8C8C L=0.630,C*=0.0151 => 有色(闸3); #526871 C8=31 => 有色(闸1,与旧口径同判);
#   #FAF3DD L=0.964,C*=0.0299 => 有色(浅色奶油不再是免死金牌); #E8EEF6 C*=0.0126 => 中性;
#   #E0E6D3(surf,板上) => 有色但板上不入 drift; #222222/#888888/#000000/#FFFFFF C*=0 => 中性。
NEUTRAL_C8_ABS = 30
NEUTRAL_C8_MIN = 12
NEUTRAL_SV_MIN = 0.20
NEUTRAL_L_MIN = 0.55
NEUTRAL_C_OK = 0.014
# 板外非近中性色到这个种数即 P0(2 种起是成体系的自造色阶;1 种在 0.24 由临时 P2 升回 P1,
# 理由见文件头 docstring —— AE-N2 默认严后 P2 永不进 rc,留着就是私货色后门)
OFF_PALETTE_P0_MIN = 2


def _srgb_lin(u):
    """sRGB 8-bit 通道 -> 线性光(Ottosson OKLab 的入参口径)。"""
    c = abs(u / 255.0)
    return 12.92 * c if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklab_lc(r, g, b):
    """(OKLab 明度 L, OKLab 彩度 C* = hypot(a,b))。纯 stdlib,矩阵取 Ottosson 原文常数。
    与引擎 palette_forge.oklch_from_hex 同一条公式(测试里按 1e-6 对齐复算)。
    出处:Bjorn Ottosson, "A perceptual color space for image processing"(OKLab, 2020)。
    """
    R, G, B = _srgb_lin(r), _srgb_lin(g), _srgb_lin(b)
    l = (0.4122214708 * R + 0.5363325363 * G + 0.0514459929 * B) ** (1.0 / 3.0)
    m = (0.2119034982 * R + 0.6806995451 * G + 0.1073969566 * B) ** (1.0 / 3.0)
    s = (0.0883024619 * R + 0.2817188376 * G + 0.6299787005 * B) ** (1.0 / 3.0)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            math.hypot(1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                       0.0259040371 * l + 0.7827717662 * m - 0.8086757160 * s))


def chromatic(r, g, b):
    """True = 非近中性(是一块有选择的颜色);False = 近中性/纸系洗色。三条闸见上方判据注释。"""
    mx, mn = max(r, g, b), min(r, g, b)
    c8 = mx - mn
    if c8 >= NEUTRAL_C8_ABS:  # 闸1:绝对跨度(旧口径原值,不放宽)
        return True
    if c8 >= NEUTRAL_C8_MIN and (mx == 0 or c8 / float(mx) >= NEUTRAL_SV_MIN):
        return True  # 闸2:深色带相对饱和度
    L_ok, C_ok = oklab_lc(r, g, b)
    return L_ok >= NEUTRAL_L_MIN and C_ok >= NEUTRAL_C_OK  # 闸3:浅中调带感知彩度


def hex_chromatic(hx):
    """hx: 6 位大写、无 # 的 hex 串。"""
    return chromatic(int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16))


def NEUTRAL(r, g, b):
    """近中性判定(保留旧函数名与旧调用点);等价于 not chromatic(r, g, b)。"""
    return not chromatic(r, g, b)


def used_colors(html):
    """收集 <style>/内联样式里声明的颜色(hex 归一 6 位 + rgb 转 hex)。"""
    styles = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    styles += " ".join(re.findall(r'style="([^"]+)"', html))
    found = set()
    for m in HEX_RE.finditer(styles):
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        found.add(h.upper())
    for m in RGB_RE.finditer(styles):
        r, g, b = (int(x) for x in m.groups())
        if chromatic(r, g, b):
            found.add("%02X%02X%02X" % (r, g, b))
    return found


def normalize_palette(text):
    """板文本 -> 归一色集(6 位大写、无 #),显式 --palette 与 meta 共用一套口径。
    容错: # 前缀、3 位短写展开、大小写、逗号/分号/空白分隔、去重;非 hex 直接丢弃。"""
    out = set()
    if not text:
        return out
    flat = str(text).replace("#", ",").replace(";", ",")
    for piece in flat.split(","):
        h = piece.strip().upper()
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6 and all(c in "0123456789ABCDEF" for c in h):
            out.add(h)
    return out


def _meta_tags(html):
    """逐个字面量取 meta 标签(不用正则:少一个能被引号/属性顺序玩坏的解析器)。"""
    out, low, i = [], html.lower(), 0
    while True:
        j = low.find("<meta", i)
        if j < 0:
            return out
        k = low.find(">", j)
        if k < 0:
            return out
        out.append(html[j:k + 1])
        i = k + 1


def _meta_attr(tag, name):
    """从单个 meta 标签取属性值:属性顺序不敏感,单双引号都收,无引号不认。
    lower() 只用于定位、不改变下标,所以切片仍取原文(大小写原样进 normalize)。"""
    low, key = tag.lower(), name.lower() + "="
    j = low.find(key)
    if j < 0:
        return None
    j += len(key)
    while j < len(tag) and tag[j].isspace():
        j += 1
    if j >= len(tag) or tag[j] not in ('"', "'"):
        return None
    q = tag[j]
    k = tag.find(q, j + 1)
    return None if k < 0 else tag[j + 1:k]


def meta_palette(html):
    """缺省 --palette 时的取板路径(AE-B ①):读被检 HTML 里的引擎板声明。
      格式(scene_kit/scaffold_kit 注入):
        meta name="aesthete-palette" content="01161E,124559,...,EFF6E0"   6 位大写无 # 逗号分隔
      多个 meta 取并集;取不到返回空集(调用方记 1 条 P1)。
      只认 aesthete-palette:aesthete-tokens 是角色表(bg=/surf=),拿它当板会把角色名当色。"""
    found = set()
    for tag in _meta_tags(html):
        if (_meta_attr(tag, "name") or "").strip().lower() == "aesthete-palette":
            found |= normalize_palette(_meta_attr(tag, "content") or "")
    return found


def _dom_class_ids(html):
    """本页 DOM 出现过的 class/id 名(静态保守口径;JS 运行时注入的类归渲染闸管)。
    三种属性形态都收:双引号/单引号/无引号。"""
    dom = set()
    for m in re.finditer(r'class\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>"\']+))', html):
        dom.update((m.group(1) or m.group(2) or m.group(3) or "").split())
    for m in re.finditer(r'id\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>"\']+))', html):
        v = m.group(1) or m.group(2) or m.group(3)
        if v:
            dom.add(v)
    return dom


def _font_scan(html):
    """收集字号声明,分"会渲染"(used)/"幽灵规则"(ghost)两桶(AE-FONTGHOST)。
    归属口径(静态保守):内联 style 恒为 used;<style> 规则按选择器引用的 class/id
    是否出现在本页 DOM 判定(任一命中即算 used);@media 内层规则保守全部算 used
    (响应式规则按条件命中,静态无法证伪);无 class/id 的元素选择器算可能命中。"""
    dom = _dom_class_ids(html)
    used, ghost = [], []
    n_total = n_unused = 0
    inline = " ".join(re.findall(r'style="([^"]+)"', html))
    inline_sizes = [float(g1 or g2) for g1, g2 in FONT_RE.findall(inline)]
    used.extend(inline_sizes)
    n_total += len(inline_sizes)
    for block in re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I):
        for mm in re.finditer(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*[^{}]*)\}", block):
            media_sizes = [float(g1 or g2) for g1, g2 in FONT_RE.findall(mm.group(1))]
            used.extend(media_sizes)
            n_total += len(media_sizes)
        body = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", " ", block)
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", body):
            sizes = [float(g1 or g2) for g1, g2 in FONT_RE.findall(m.group(2))]
            if not sizes:
                continue
            n_total += len(sizes)
            toks = {t for pair in re.findall(r"\.([A-Za-z_][\w-]*)|#([A-Za-z_][\w-]*)", m.group(1))
                    for t in pair}
            if toks and not (toks & dom):
                n_unused += len(sizes)
                ghost.extend(sizes)
            else:
                used.extend(sizes)
    return used, ghost, n_total, n_unused


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--palette", default=None,
                    help="声明的色板,逗号分隔 hex;缺省时自动读被检 HTML 里的 "
                         "meta name=aesthete-palette 板声明(引擎产物自带)")
    ap.add_argument("--floor", type=float, default=12, help="字号下限 px(投影件建议 24-34)")
    ap.add_argument("--max-grad", type=int, default=0, help="渐变容量(默认 0=禁渐变)")
    ap.add_argument("--lenient", action="store_true",
                    help="过渡口径:P1 需 >=2 条才红(夜间先跑;默认严:单条 P1 即红)")
    ap.add_argument("--render", default=None, help="render_probe.js 采集的 evidence.json")
    args = ap.parse_args()

    with open(args.page, encoding="utf-8") as f:
        html = f.read()
    declared, board_src = normalize_palette(args.palette), "--palette"
    if not declared:  # 缺省(或给了空串)=> 自动取产物 meta 声明
        declared, board_src = meta_palette(html), "meta"
    used = used_colors(html)

    findings = []
    drift = []
    if not declared:
        findings.append(("P1", "色板漂移闸跳过:未传 --palette 且页面无 meta name=aesthete-palette 声明"
                         " => 声明板未知,无法判定私货色(引擎产物应自带 meta;其余闸门照常)"))
    else:
        print(f"[INFO] 声明板来源={board_src},共 {len(declared)} 色")
        # 板外非近中性色。旧代码那两条冗余过滤(startswith("0") / FFFFFF)已被判据覆盖,删掉:
        # 近中性只有一条可复算定义,不留第二套"看起来更严"的旁路。
        # 声明板未知时**不判漂移**(否则 used - 空集 = 全部自用色,会把引擎自己的板当私货)。
        drift = sorted(c for c in used - declared if hex_chromatic(c))
    if drift:
        # 定级阶梯:>=2 种 = P0(执法点);恰好 1 种 = P1(0.24 由临时 P2 升回 —— AE-N2 裁决)
        sev = "P0" if len(drift) >= OFF_PALETTE_P0_MIN else "P1"
        findings.append((sev, f"色板漂移[{len(drift)} 种板外非近中性色,{sev}]:"
                         f"页面使用了声明色板之外的颜色 {', '.join('#'+c for c in drift)}"
                         " —— 每个私货色必须回答'它编码什么'(镜3)"
                         + ("" if sev == "P1" else
                            f";{OFF_PALETTE_P0_MIN} 种及以上即整套自造色阶(绕板),不是个别遗漏 => P0")))

    banned = {}
    try:
        with open(PROFILE, encoding="utf-8") as f:
            banned = json.load(f).get("banned_hex_families", {})
    except Exception as e:
        # 0.26 闸门诚实:黑名单闸数据不可读绝不静默 —— 跳过即记 P1(默认严=红)
        findings.append(("P1", f"黑名单族闸跳过:profile.json 不可读({e}) —— tailwind 默认/紫域黑名单本轮未测,修复后重跑"))
    for fam, hexes in banned.items():
        hit = sorted(set(h.upper() for h in hexes) & used)
        if hit:
            findings.append(("P0" if fam == "tailwind_defaults" else "P1",
                             f"黑名单族 {fam} 命中: {', '.join('#'+h for h in hit)}"))

    used_sizes, ghost_sizes, n_sizes, n_ghost = _font_scan(html)
    small = sorted(s for s in used_sizes if s < args.floor)
    if small:
        findings.append(("P1", f"字号低于下限 {args.floor}px: {sorted(set(small))}(含 font: 简写形态)"))
    small_ghost = sorted(s for s in ghost_sizes if s < args.floor)
    if small_ghost:
        findings.append(("P2", f"幽灵规则字号低于下限 {args.floor}px: {sorted(set(small_ghost))}"
                         " —— 所在规则未命中本页 DOM,不渲染;渲染级 computed style 才判真红"))
    print(f"[INFO] 字号闸: 扫描 {n_sizes} 条字号声明, 其中 {n_ghost} 条所在规则未命中本页 DOM(幽灵,降级 P2)")

    grads = len(re.findall(r"linear-gradient|radial-gradient|conic-gradient", html))
    if grads > args.max_grad:
        findings.append(("P0", f"禁渐变: 渐变出现 {grads} 次(>0)——一律用纯色分层替代, 渐变即不合格"))

    emojis = EMOJI_RE.findall(html)
    if emojis:
        findings.append(("P2", f"emoji 出现 {len(emojis)} 处(除非品牌系统使用)"))

    dosage_gate, n_measured = "SKIP", 0
    if args.render:
        ev = json.load(open(args.render, encoding="utf-8"))
        prof = {}
        try:
            with open(PROFILE, encoding="utf-8") as f:
                prof = json.load(f)
        except Exception as e:
            # 0.26 闸门诚实:档案(主题/剂量阈值)不可读绝不静默
            findings.append(("P1", f"档案闸跳过:profile.json 不可读({e}) —— 主题对账与剂量阈值未核"))
        dreg = prof.get("registers", {}).get(prof.get("default_register", ""), {})
        want, acc_max = dreg.get("theme"), dreg.get("accent_max_area", 0.10)
        if want and ev.get("theme") != want:
            findings.append(("P1", f"PROFILE/渲染: 档案要求 {want} 底,页面实测 {ev.get('theme')} 底(bodyBg={ev.get('bodyBg')})"))
        bg_hex = (ev.get("bodyBg") or "").upper()
        n_measured = len(ev.get("colors", []))
        dosage_gate = "MEASURED"
        # AE-N3:不再无条件砍掉首位(旧 `[1:]` 让 accent 大底漏判)——bg_hex 过滤本就在下一行
        loud = [c for c in ev.get("colors", [])
                if c["hex"] != bg_hex and c["areaRatio"] > acc_max
                and not NEUTRAL(int(c["hex"][0:2], 16), int(c["hex"][2:4], 16), int(c["hex"][4:6], 16))]
        if loud:
            findings.append(("P1", "剂量失控(渲染实测): " +
                             ", ".join(f"#{c['hex']} 占 {c['areaRatio']*100:.0f}% (>{acc_max*100:.0f}%)" for c in loud[:3])))
        mf = ev.get("minFont", 99)
        if mf < args.floor:
            findings.append(("P2", f"渲染实测最小字号 {mf}px < {args.floor}px(样本: {ev.get('fontSample','')[:20]})"))
        # 0.22 分区复验:probe v2 zones(顶层区块渲染 bg)的脏色大底,渲染事实级
        import colorsys as _cs
        for z in ev.get("zones", []):
            zh_ = str(z.get("hex", "")).upper()
            if len(zh_) != 6 or z.get("share", 0) < 0.12:
                continue
            rr, gg, bb = (int(zh_[i:i + 2], 16) / 255 for i in (0, 2, 4))
            hh, ll, ss = _cs.rgb_to_hls(rr, gg, bb)
            if ss >= 0.25 and 0.30 < ll < 0.85:
                findings.append(("P2", "渲染事实:区块大底 #%s 占 %.0f%% 命中中饱和中明带(显脏)"
                                 % (zh_, z["share"] * 100)))
        worst = [p for p in ev.get("worstPairs", []) if p["ratio"] < 3.0]
        if worst:
            findings.append(("P1", "实测对比对不足 3:1: " +
                             ", ".join(f"#{p['fg']}/#{p['bg']}={p['ratio']}" for p in worst[:3])))
    else:
        # AE-N3: 剂量维度缺失绝不静默 —— 显式点名未测什么、为什么、怎么补
        print("[SKIP] 剂量闸 SKIP(未提供 --render evidence.json): 强调色剂量/主题/实测字号/最差对比对 本轮未测 —— "
              "用 scripts/render_probe.js 采集后以 --render 传入")

    # ---- 0.38 无障碍语义闸(完整文档才判:DOCTYPE 缺失=片段页跳过) ----
    is_doc = bool(re.search(r"<!doctype\s+html", html, re.I))
    if is_doc:
        m = re.search(r"<html([^>]*)>", html, re.I)
        if m and not re.search(r"\blang\s*=", m.group(1), re.I):
            findings.append(("P1", "无障碍: <html> 缺 lang 属性(屏幕阅读器无法定音;中文页应 lang=zh-CN)"))
        if not re.search(r"<main[\s>]", html, re.I):
            findings.append(("P2", "无障碍: 缺 <main> 地标(跳读到主内容的结构锚)"))
        h1n = len(re.findall(r"<h1[\s>]", html, re.I))
        if h1n != 1:
            findings.append(("P2", f"无障碍: h1 数量={h1n}(应为恰好 1 个,主标唯一)"))
        if re.search(r"<nav[\s>]", html, re.I) and not re.search(r"href\s*=\s*[\"']#(main|content)", html, re.I):
            findings.append(("P2", "无障碍: 有 <nav> 但无跳读链接(skip-link → #main)"))

    # ---- 0.39 性能预算闸(静态粗量:字节/规则数/字号档位数) ----
    css_blocks = re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)
    css_bytes = sum(len(b.encode("utf-8")) for b in css_blocks)
    if css_bytes > 48 * 1024:
        findings.append(("P2", f"性能预算: 内联 CSS {css_bytes // 1024}KB > 48KB(拆分或删死规则)"))
    n_rules = sum(len(re.findall(r"\{[^{}]*\}", b)) for b in css_blocks)
    if n_rules > 400:
        findings.append(("P2", f"性能预算: CSS 规则数 {n_rules} > 400(每规则都应回答'它管什么')"))
    all_sizes = list(used_sizes) + list(ghost_sizes)
    if len(set(all_sizes)) > 10:
        findings.append(("P2", f"性能预算: 字号档位 {len(set(all_sizes))} 档 > 10(收敛到模块字阶)"))

    # ---- 0.40 动效纪律闸(有动效才判;注释先剥离,避免 token 用法注释冒充退场规则) ----
    css_all = "\n".join(css_blocks) + "\n" + " ".join(re.findall(r'style="([^"]+)"', html))
    css_nc = re.sub(r"/\*.*?\*/", " ", css_all, flags=re.S)
    has_motion = bool(re.search(r"(?:^|[;{])\s*(?:animation|transition)(?:-[a-z-]+)?\s*:", css_nc, re.I))
    has_vt = bool(re.search(r"view-transition-name\s*:", css_nc, re.I))
    has_starting = bool(re.search(r"@starting-style\b", css_nc, re.I))
    rm_guard = bool(re.search(r"@media[^{]*prefers-reduced-motion\s*:\s*reduce", css_nc, re.I))
    if has_motion or has_vt or has_starting:
        if has_motion and not rm_guard:
            findings.append(("P1", "动效: 有 animation/transition 但缺 @media (prefers-reduced-motion:reduce) 退场规则(前庭安全)"))
        times = []
        for m in re.finditer(r"(?:^|[;{])\s*(?:animation|transition)(?:-[a-z-]+)?\s*:([^;}]+)", css_nc, re.I):
            for num, unit in re.findall(r"(\d+(?:\.\d+)?)(ms|s)\b", m.group(1), re.I):
                times.append(float(num) * (1000.0 if unit.lower() == "s" else 1.0))
        if times and max(times) > 600:
            findings.append(("P2", f"动效: 声明时长 {max(times):.0f}ms > 600ms 上界(默认节奏 150/300/600;长动效须有理由)"))
        if re.search(r"transition\s*:\s*all\b", css_nc, re.I):
            findings.append(("P2", "动效: transition:all(不可预测且拖性能;列出具体属性)"))
        if not rm_guard and re.search(r"animation[^;}]*\binfinite\b", css_nc, re.I):
            findings.append(("P1", "动效: 无限循环动画无 reduced-motion 退场(前庭安全硬项)"))
        vt_names = re.findall(r"view-transition-name\s*:\s*([A-Za-z_][\w-]*)", css_nc, re.I)
        dup = sorted({n for n in vt_names if n.lower() != "none" and vt_names.count(n) > 1})
        if dup:
            findings.append(("P1", f"动效: view-transition-name 重名 {', '.join(dup)}(同名元素会互相吞并过渡)"))
        if has_starting and not rm_guard:
            findings.append(("P2", "动效: @starting-style 入场无 reduced-motion 退场"))

    # ---- 0.41 Baseline 平台闸(现代特性分级:newly/limited 必须 @supports + 回退) ----
    platform = []
    if re.search(r"(?:^|[;{\s])(?:anchor-name|position-anchor)\s*:|\banchor\(", css_nc, re.I):
        if not re.search(r"@supports[^{]*\banchor", css_nc, re.I):
            platform.append(("P1", "平台: anchor positioning 未包 @supports(Firefox 2026-11 仍阻断)——必须回退到常规定位"))
    if re.search(r"animation-timeline\s*:", css_nc, re.I):
        if not re.search(r"@supports[^{]*animation-timeline", css_nc, re.I):
            platform.append(("P1", "平台: scroll-driven animation-timeline 未包 @supports——基础态必须是完整功能"))
    if re.search(r"calc-size\(", css_nc, re.I) and not re.search(r"@supports[^{]*calc-size", css_nc, re.I):
        platform.append(("P2", "平台: calc-size() Firefox/Safari 不支持——关键尺寸动画改显式值或 grid 0fr→1fr"))
    if re.search(r"attr\([^)]*\btype\(", css_nc, re.I) and not re.search(r"@supports[^{]*attr", css_nc, re.I):
        platform.append(("P2", "平台: 类型化 attr() 被 Safari 2026-09 阻断——仅作增强并留回退"))
    if re.search(r"grid-template-(?:rows|columns)\s*:[^;}]*\bmasonry\b", css_nc, re.I):
        platform.append(("P2", "平台: 旧 masonry 值已更名 Grid Lanes——改 grid-lanes/fit-tolerance,旧值只作回退"))
    if re.search(r"appearance\s*:\s*base-select", css_nc, re.I):
        platform.append(("P2", "平台: base-select 仅 Safari 27+——必须保留原生 select 回退"))
    findings.extend(platform)
    if platform:
        print(f"[INFO] 平台闸: 命中 {len(platform)} 条现代特性风险(Baseline 分级)")

    # ---- 0.42 无障碍 2.2(静态可判项;WCAG 2.2 AA 硬基线,APCA 只做建议) ----
    a11y = []
    for m in re.finditer(r"<img\b([^>]*)>", html, re.I):
        attrs = m.group(1)
        if re.search(r"\balt\s*=", attrs, re.I):
            continue
        if re.search(r"\b(?:aria-hidden\s*=\s*[\"']?true|role\s*=\s*[\"']?presentation)", attrs, re.I):
            continue
        a11y.append(("P1", "无障碍 2.2: <img> 缺 alt(装饰图用 alt=\"\" 或 aria-hidden;1.1.1)"))
        break
    if re.search(r":focus\b[^{]*\{[^}]*outline\s*:\s*(?:none|0)\b", css_nc, re.I) \
            and not re.search(r":focus-visible", css_nc, re.I):
        a11y.append(("P1", "无障碍 2.2: :focus 去掉 outline 且无 :focus-visible 替代(2.4.7 焦点可见)"))
    for m in re.finditer(r"<input\b([^>]*)>", html, re.I):
        a = m.group(1)
        if re.search(r"type\s*=\s*[\"']?password", a, re.I) and re.search(r"autocomplete\s*=\s*[\"']?off", a, re.I):
            a11y.append(("P2", "无障碍 2.2: 密码框 autocomplete=off(阻断密码管理器;3.3.8)"))
        if re.search(r"onpaste\s*=\s*[\"']?\s*return\s+false", a, re.I):
            a11y.append(("P1", "无障碍 2.2: 输入框禁用粘贴(阻断密码管理器/OTP;3.3.8)"))
        if re.search(r"inputmode\s*=\s*[\"']?numeric", a, re.I) \
                and not re.search(r"autocomplete\s*=\s*[\"']?one-time-code", a, re.I) \
                and re.search(r"maxlength\s*=\s*[\"']?[4-8]\b", a, re.I):
            a11y.append(("P2", "无障碍 2.2: 疑似 OTP 输入缺 autocomplete=one-time-code(3.3.8)"))
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css_nc):
        sel, body = m.group(1), m.group(2)
        if not re.search(r"(?:^|[\s,>+~])(?:a|button)(?:$|[\s,.:#\[])", sel):
            continue
        w = re.search(r"(?:^|;)\s*width\s*:\s*(\d+(?:\.\d+)?)px", body)
        h = re.search(r"(?:^|;)\s*height\s*:\s*(\d+(?:\.\d+)?)px", body)
        if (w and float(w.group(1)) < 24) or (h and float(h.group(1)) < 24):
            a11y.append(("P2", f"无障碍 2.2: 交互目标 <24px({sel.strip()[:28]};2.5.8 AA)"))
            break
    if re.search(r"position\s*:\s*(?:sticky|fixed)", css_nc, re.I) \
            and re.search(r"(?:^|[;{])\s*top\s*:\s*0", css_nc, re.I) \
            and not re.search(r"scroll-padding-top\s*:", css_nc, re.I):
        a11y.append(("P2", "无障碍 2.2: 固定/粘性顶栏但无 scroll-padding-top(锚点聚焦可能被遮挡;2.4.11)"))
    findings.extend(a11y)
    if a11y:
        print(f"[INFO] 无障碍 2.2 闸: 命中 {len(a11y)} 条")

    # ---- 0.44 排印 2026(clreq 断行/CJK 回退栈/正文负字距/字体度量) ----
    type_find = []
    if re.search(r"word-break\s*:\s*break-all", css_nc, re.I):
        type_find.append(("P2", "排印: word-break:break-all 破坏 CJK 断行(clreq 6.1.1;改 normal/keep-all)"))
    if re.search(r"<html[^>]*lang\s*=\s*[\"']?zh", html, re.I):
        fams = [f for f in re.findall(r"font-family\s*:\s*([^;}]+)", css_nc, re.I) if "var(--" not in f]
        if fams and not any(re.search(r"PingFang|Noto (?:Sans|Serif) (?:SC|TC|JP)|Microsoft YaHei|Source Han|Songti|Heiti|SimSun|system-ui", f, re.I) for f in fams):
            type_find.append(("P2", "排印: zh 页 font-family 缺 CJK 回退族(PingFang/Noto SC/YaHei…)"))
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css_nc):
        sel, body = m.group(1), m.group(2)
        if re.search(r"(?:^|[\s,>+~])(?:body|p|li|main|article)(?:$|[\s,.:#\[])", sel) \
                and re.search(r"letter-spacing\s*:\s*-", body):
            type_find.append(("P1", f"排印: 正文级负字距({sel.strip()[:24]})——CJK 负字距破坏字面,只许 display 级"))
            break
    for m in re.finditer(r"@font-face\s*\{([^}]*)\}", css_nc, re.I):
        if not re.search(r"(?:size-adjust|ascent-override|descent-override)\s*:", m.group(1), re.I):
            type_find.append(("P2", "排印: @font-face 缺 metric override(size-adjust/ascent-override)——CLS 风险"))
            break
    findings.extend(type_find)
    if type_find:
        print(f"[INFO] 排印 2026 闸: 命中 {len(type_find)} 条")

    # ---- 0.45 色彩 2026(CSS Color 4/5 渐进与 color-scheme) ----
    color_find = []
    if (re.search(r"light-dark\(", css_nc, re.I) or re.search(r"prefers-color-scheme", css_nc, re.I)) \
            and not re.search(r"(?:^|[;{])\s*color-scheme\s*:", css_nc, re.I):
        color_find.append(("P2", "色彩: 使用 light-dark()/prefers-color-scheme 但缺 color-scheme 声明(原生控件不跟随)"))
    if re.search(r"color\(\s*display-p3", css_nc, re.I) \
            and not re.search(r"@supports[^{]*color\(\s*display-p3", css_nc, re.I):
        color_find.append(("P2", "色彩: display-p3 未包 @supports——先给 sRGB 回退"))
    if re.search(r"contrast-color\(", css_nc, re.I):
        color_find.append(("P2", "色彩: contrast-color() 仍是 tbd 定义——只作渐进增强,对比度按 WCAG 2.2 实算"))
    findings.extend(color_find)
    if color_find:
        print(f"[INFO] 色彩 2026 闸: 命中 {len(color_find)} 条")

    # ---- 0.46 布局 2026(视口单位/subgrid 回退/绝对定位预算) ----
    layout_find = []
    if re.search(r"\b100vh\b", css_nc, re.I) and not re.search(r"\b100(?:d|s)vh\b", css_nc, re.I):
        layout_find.append(("P2", "布局: 100vh 未配 100dvh/100svh(移动端地址栏跳动)"))
    if re.search(r"\b100vw\b", css_nc, re.I):
        layout_find.append(("P2", "布局: 100vw 易致横向溢出(滚动条宽);用 100% 或 dvw"))
    n_abs = len(re.findall(r"position\s*:\s*absolute", css_nc, re.I))
    if n_abs > 12:
        layout_find.append(("P2", f"布局: absolute 定位 {n_abs} 处 >12(堆叠式布局信号;优先 grid/flex)"))
    if re.search(r"subgrid", css_nc, re.I) and not re.search(r"@supports[^{]*subgrid", css_nc, re.I):
        layout_find.append(("P2", "布局: subgrid 未包 @supports——先给普通网格回退"))
    findings.extend(layout_find)
    if layout_find:
        print(f"[INFO] 布局 2026 闸: 命中 {len(layout_find)} 条")

    # ---- 0.47 性能 2026(字体/阻塞资源/图片 CLS/内容可见性) ----
    perf_find = []
    for m in re.finditer(r"@font-face\s*\{([^}]*)\}", css_nc, re.I):
        if not re.search(r"font-display\s*:", m.group(1), re.I):
            perf_find.append(("P2", "性能: @font-face 缺 font-display(默认 block ~3s;用 swap/optional)"))
            break
    if re.search(r"@import\s+(?:url\()?['\"]", css_nc, re.I):
        perf_find.append(("P2", "性能: CSS @import 串行阻塞——合并或用 <link>"))
    head = re.split(r"</head\s*>", html, maxsplit=1, flags=re.I)[0]
    if len(re.findall(r"<link[^>]+rel\s*=\s*[\"']?stylesheet", head, re.I)) > 3:
        perf_find.append(("P2", "性能: 头部外链样式 >3 个(阻塞渲染;合并或内联关键 CSS)"))
    if re.search(r"<script\b(?![^>]*(?:defer|async|type\s*=\s*[\"']module))[^>]*src\s*=", head, re.I):
        perf_find.append(("P2", "性能: 头部 <script src> 无 defer/async(阻塞解析)"))
    imgs = re.findall(r"<img\b([^>]*)>", html, re.I)
    if len(imgs) > 3:
        no_lazy = [a for a in imgs if not re.search(r"loading\s*=", a, re.I)]
        if no_lazy:
            perf_find.append(("P2", f"性能: {len(no_lazy)} 张 <img> 未设 loading=lazy(首屏外延迟加载)"))
    no_dim = [a for a in imgs
              if not (re.search(r"\bwidth\s*=", a, re.I) and re.search(r"\bheight\s*=", a, re.I))]
    if no_dim:
        perf_find.append(("P2", f"性能: {len(no_dim)} 张 <img> 缺 width/height(CLS 风险)"))
    if re.search(r"content-visibility\s*:\s*auto", css_nc, re.I) \
            and not re.search(r"contain-intrinsic-size\s*:", css_nc, re.I):
        perf_find.append(("P2", "性能: content-visibility:auto 缺 contain-intrinsic-size(滚动跳动)"))
    findings.extend(perf_find)
    if perf_find:
        print(f"[INFO] 性能 2026 闸: 命中 {len(perf_find)} 条")

    # ---- 0.49 i18n/CJK 2026(半角标点/RTL 逻辑属性/lang-dir) ----
    i18n = []
    lang_m = re.search(r"<html[^>]*\blang\s*=\s*[\"']([^\"']+)", html, re.I)
    lang = lang_m.group(1).lower() if lang_m else ""
    dir_m = re.search(r"<html[^>]*\bdir\s*=\s*[\"']([^\"']+)", html, re.I)
    direction = dir_m.group(1).lower() if dir_m else ""
    if lang.split("-")[0] in ("ar", "he", "fa", "ur") and direction != "rtl":
        i18n.append(("P2", "i18n: RTL 语言缺 dir=rtl(阿拉伯/希伯来/波斯/乌尔都)"))
    if direction == "rtl":
        if re.search(r"(?:margin|padding)-(?:left|right)\s*:", css_nc, re.I) \
                or re.search(r"text-align\s*:\s*(?:left|right)", css_nc, re.I):
            i18n.append(("P2", "i18n: dir=rtl 页面用了物理方向属性(margin-left/right、text-align:left/right)——改 logical(start/end)"))
    text = re.sub(r"<(script|style|pre|code)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    bad = re.findall(r"[\u4e00-\u9fff][,;:?!()]|[,;:?!()][\u4e00-\u9fff]", text)
    if bad:
        i18n.append(("P2", f"i18n: 中文文本含半角标点 {len(bad)} 处(用全角;混排交给 text-autospace)"))
    findings.extend(i18n)
    if i18n:
        print(f"[INFO] i18n 2026 闸: 命中 {len(i18n)} 条")

    order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    for sev, msg in sorted(findings, key=lambda t: order[t[0]]):
        print(f"[{sev}] {msg}")
    if not findings:
        print("[OK] 静态审计通过;渲染级证据(视线顺序/密度/构图)由五镜自审截图环节补齐")
    n_p0 = sum(1 for s, _ in findings if s == "P0")
    n_p1 = sum(1 for s, _ in findings if s == "P1")
    n_p2 = sum(1 for s, _ in findings if s == "P2")
    dg_txt = dosage_gate if dosage_gate == "SKIP" else f"{dosage_gate}(扫描 {n_measured} 色)"
    print(f"[SUMMARY] P0={n_p0} P1={n_p1} P2={n_p2} 剂量闸={dg_txt}")
    p1_gate = 2 if args.lenient else 1
    sys.exit(1 if n_p0 or n_p1 >= p1_gate else 0)


if __name__ == "__main__":
    main()
