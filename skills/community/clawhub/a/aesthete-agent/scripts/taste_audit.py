#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""taste_audit.py — 0.54 味觉闸:抓“模板化/廉价感”的静态信号。

五条(研究结论的可机械代理,不是审美判决):
1) 纯白/纯黑大面积底(#fff/#000/white/black) 2) border-radius>8px
3) box-shadow 4) text-align:center >3 处 5) repeat(3,1fr) + card/阴影签名
用法: python scripts/taste_audit.py page.html [--json] [--strict]
退出码: 默认 0;--strict 有发现时 1。
"""
import argparse
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def css_of(html):
    blocks = re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)
    blocks += re.findall(r'style="([^"]+)"', html)
    css = "\n".join(blocks)
    return re.sub(r"/\*.*?\*/", " ", css, flags=re.S)


def audit(html):
    css = css_of(html)
    out = []
    pure = re.findall(r"background(?:-color)?\s*:\s*(#fff(?:fff)?|#000(?:000)?|white|black)\b",
                      css, re.I)
    if pure:
        out.append(("P2", "纯白/纯黑大底 %d 处——纸/墨要带色相(研究:纯白黑读作系统默认)"
                    % len(pure)))
    radii = sorted({int(x) for x in re.findall(r"border-radius\s*:\s*(\d+)px", css) if int(x) > 8})
    if radii:
        out.append(("P2", "大圆角 %s px(>8)——模板化信号;编辑/文化/奢侈品牌多用 0–6px"
                    % ",".join(map(str, radii))))
    shadows = len(re.findall(r"box-shadow\s*:\s*(?!none)", css, re.I))
    if shadows:
        out.append(("P2", "box-shadow %d 处——层级用 1px 线,不用 elevation" % shadows))
    centers = len(re.findall(r"text-align\s*:\s*center", css, re.I))
    if centers > 3:
        out.append(("P2", "text-align:center %d 处(>3)——居中一切会打断阅读轴;每屏 ≤1" % centers))
    if re.search(r"grid-template-columns\s*:\s*repeat\(\s*3\s*,\s*1fr\s*\)", css, re.I) \
            and (re.search(r"\.card\b|class\s*=\s*[\"'][^\"']*\bcard\b", css + html, re.I)
                 or shadows):
        out.append(("P2", "三等分卡片网格签名(repeat(3,1fr)+card/阴影)——改 7:5、5:4:3 或列表行"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    if not os.path.exists(args.page):
        print("file not found: %s" % args.page, file=sys.stderr)
        sys.exit(2)
    html = open(args.page, encoding="utf-8", errors="replace").read()
    findings = audit(html)
    verdict = "WARN" if findings else "PASS"
    if args.json:
        print(json.dumps({"schema": "taste-gate/1", "verdict": verdict,
                          "findings": [{"sev": s, "msg": m} for s, m in findings]},
                         ensure_ascii=False, indent=1))
    else:
        print("TASTE %s — %d 条" % (verdict, len(findings)))
        for s, m in findings:
            print("[%s] %s" % (s, m))
        if not findings:
            print("未命中模板化信号;审美仍以 showcase 标尺 + 五镜自审为准。")
    sys.exit(1 if (args.strict and findings) else 0)


if __name__ == "__main__":
    main()
