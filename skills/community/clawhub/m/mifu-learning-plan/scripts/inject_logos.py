#!/usr/bin/env python3
"""把米赋 logo 注入学习方案模板的三处 {{LOGO1}}/{{LOGO2}}/{{LOGO3}} 占位符（brand-bar / banner水印 / 页脚）。

用法：
    python inject_logos.py <已填内容的html>

就地替换，默认使用本 skill 的 assets/brand/logo-full.png，可用 --logo 指定其他图片。
"""
import argparse
import base64
import os
import sys

DEFAULT_LOGO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "brand", "logo-full.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--logo", default=DEFAULT_LOGO)
    args = ap.parse_args()

    if not os.path.exists(args.logo):
        sys.exit(f"[inject_logos] 缺少品牌文件: {args.logo}")

    with open(args.input, encoding="utf-8") as f:
        html = f.read()
    n = sum(html.count(f"{{{{LOGO{i}}}}}") for i in (1, 2, 3))
    if n == 0:
        sys.exit("[inject_logos] 未找到 {{LOGO1/2/3}} 占位符")

    with open(args.logo, "rb") as f:
        b64 = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    for i in (1, 2, 3):
        html = html.replace(f"{{{{LOGO{i}}}}}", b64)

    with open(args.input, "w", encoding="utf-8") as f:
        f.write(html)
    residual = sum(html.count(f"{{{{LOGO{i}}}}}") for i in (1, 2, 3))
    if residual:
        sys.exit(f"[inject_logos] 替换后仍有 {residual} 个残留占位符")
    print(f"[inject_logos] ok：替换 {n} 处占位符 -> {args.input}")


if __name__ == "__main__":
    main()
