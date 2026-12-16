#!/usr/bin/env python3
"""ui-taste-guard 静态审计：对 HTML 按禁用清单做模式匹配。

用法：
  python3 tools/audit.py pages.json
  pages.json = [{"title": "页面名", "path": "/abs/path.html"}, ...]

配合 library skill 的 download_page_artifacts.py 拉取资料库线上页面后使用。
命中结果需对照 references/判例与误报.md 人工甄别（静态扫描有已知误报模式）。
"""
import os, re, sys, json, unicodedata

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2b50\u2705\u274c\u2728\U0001F900-\U0001F9FF]"
)

def strip_tags(html):
    # remove script/style/svg content, then tags
    html = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", html)

def audit(path, title):
    html = open(path, encoding="utf-8", errors="ignore").read()
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, flags=re.S | re.I))
    css += " ".join(re.findall(r'style="([^"]*)"', html))
    body_text = strip_tags(html)
    hits = {}

    def check(name, cond, detail=""):
        if cond:
            hits[name] = detail[:90]

    # 1. 紫蓝渐变 / 渐变文字
    grad = re.findall(r"(?:linear|radial|conic)-gradient\([^)]*\)", css, re.I)
    pb_grad = [g for g in grad if re.search(r"#(8|7|6|9)[0-9a-f]{2}(5|3|4|2)[0-9a-f]{2}(f|e|d|a)[0-9a-f]{2}|purple|indigo|violet|#8b5cf6|#6366f1|#a78bfa|#7c3aed|#4f46e5", g, re.I)]
    check("紫蓝渐变", len(pb_grad) >= 1, f"{len(pb_grad)}处: {pb_grad[0] if pb_grad else ''}")
    clip_text = re.search(r"background-clip\s*:\s*text|(-webkit-)?text-fill-color\s*:\s*transparent", css, re.I)
    check("渐变文字(clip-text)", bool(clip_text))

    # 2. emoji 图标
    emojis = EMOJI_RE.findall(body_text)
    check("emoji出现在正文", len(emojis) >= 3, f"{len(emojis)}个: {''.join(emojis[:8])}")

    # 3. 同款卡片网格
    card_classes = re.findall(r'class="([^"]*(?:card|feature|item|stat|tile)[^"]*)"', html, re.I)
    from collections import Counter
    cc = Counter(c.split()[0] for c in card_classes if c.strip())
    dup = {k: v for k, v in cc.items() if v >= 6}
    check("同款卡片≥6连发", bool(dup), str(dup))

    # 4. 进度环/sparkline
    ring = re.search(r"stroke-dasharray|conic-gradient", css, re.I)
    check("进度环(conic/dasharray)", bool(ring))

    # 5. eyebrow/kicker
    eb = re.findall(r'class="[^"]*(?:eyebrow|kicker|section-label|section-tag|tag)[^"]*"', html, re.I)
    check("eyebrow小标签", len(eb) >= 2, f"{len(eb)}处")

    # 6. 01/02/03 章节编号
    sec_num = re.findall(r">\s*0[1-9]\s*<|class=\"[^\"]*(?:step-num|section-num)[^\"]*\"", html)
    check("01/02/03编号", len(sec_num) >= 2, f"{len(sec_num)}处")

    # 8. 毛玻璃
    glass = re.search(r"backdrop-filter\s*:\s*blur", css, re.I)
    check("毛玻璃装饰", bool(glass))

    # 9. 单侧色条
    stripe = re.findall(r"border-left\s*:\s*[3-6]px[^;]*solid[^;]*(?!--|transparent)", css)
    check("单侧色条边框", len(stripe) >= 1, f"{len(stripe)}处")

    # 10. 硬偏移阴影
    hard = re.search(r"box-shadow\s*:\s*\d+px\s+\d+px\s+0(?:px)?\s", css)
    check("硬偏移阴影", bool(hard))

    # 11. 等宽戏服（body 或大面积用 monospace）
    mono = re.search(r"(body|:root|html)[^{]*\{[^}]*font-family\s*:\s*['\"]?mo?no?space", css, re.I)
    check("等宽字体戏服", bool(mono))

    # 12. 系统展示字体
    sysfont = re.search(r"font-family[^;]*(?:Impact|Arial Black|'Comic Sans')", css, re.I)
    check("系统展示字体", bool(sysfont))

    # 13. 几何蒙版
    mask = re.findall(r"clip-path\s*:\s*(?:circle|polygon)|border-radius\s*:\s*50%[^;]*(?=;)", css)
    check("几何蒙版", len(mask) >= 2, f"{len(mask)}处")

    # 14. 条纹/网格背景
    stripes = re.search(r"repeating-linear-gradient", css, re.I)
    check("重复条纹背景", bool(stripes))

    # 机械底线抽样
    # 状态完整性
    has_hover = ":hover" in css
    has_focus = ":focus" in css or "focus-visible" in css
    has_empty = bool(re.search(r":empty|\.empty|空状态|暂无", html))
    states = f"hover={'√' if has_hover else '×'} focus={'√' if has_focus else '×'} empty={'√' if has_empty else '×'}"
    # 文案空话
    filler = [w for w in ["赋能", "极致体验", "强大的功能", "一站式", "引领未来", "无限可能", "让创新", "Supercharge"] if w in body_text]
    check("空话文案", bool(filler), str(filler))
    # 对比度：抓低对比灰字
    gray_on_white = re.findall(r"color\s*:\s*#(?:cc|c8|d4|ddd|ccc|e[0-9a-f]{2})\b", css)
    check("疑似低对比灰字", len(gray_on_white) >= 2, f"{len(gray_on_white)}处 {gray_on_white[:3]}")
    # 浏览器默认focus ring保留
    outline_none = bool(re.search(r"outline\s*:\s*(?:none|0)\s*(?:!important)?;", css))
    check("裸删outline无focus替代", outline_none and not has_focus)

    return {"title": title, "file": os.path.basename(path), "hits": hits,
            "states": states, "size_kb": round(len(html)/1024)}

if __name__ == "__main__":
    pages = json.load(open(sys.argv[1]))
    results = [audit(p["path"], p["title"]) for p in pages]
    for r in results:
        n = len(r["hits"])
        print(f"\n=== {r['title']} ({r['size_kb']}KB) — 命中 {n} 项 ===")
        for k, v in r["hits"].items():
            print(f"  ✗ {k}: {v}")
        print(f"  状态完整性: {r['states']}")
