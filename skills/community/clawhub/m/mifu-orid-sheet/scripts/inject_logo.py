#!/usr/bin/env python3
"""把米赋官方 logo（assets/brand/logo-full.png）注入 ORID 总结表模板的 {{LOGO_FULL}} 占位符。

用法：
    python inject_logo.py <模板或已填内容的html> -o <输出html>

模板必须含 {{LOGO_FULL}} 占位符（assets/orid-template.html 自带）。
"""
import argparse
import base64
import os
import sys

BRAND_LOGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "brand", "logo-full.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    args = ap.parse_args()

    if not os.path.exists(BRAND_LOGO):
        sys.exit(f"[inject_logo] 缺少品牌文件: {BRAND_LOGO}")

    with open(args.input, encoding="utf-8") as f:
        html = f.read()
    if "{{LOGO_FULL}}" not in html:
        sys.exit("[inject_logo] 输入中未找到 {{LOGO_FULL}} 占位符")

    with open(BRAND_LOGO, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    html = html.replace("{{LOGO_FULL}}", "data:image/png;base64," + b64)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[inject_logo] ok -> {args.output}（data URI x{html.count('data:image/png;base64,')}）")


if __name__ == "__main__":
    main()
