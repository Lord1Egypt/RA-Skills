#!/usr/bin/env python3
"""注入米赋官方品牌 logo 到诊断课报告模板。

用法:
    python inject_brand.py <模板.html> -o <输出.html>

功能:
    - 读取 assets/brand/ 下的官方 logo
    - 替换模板中的 logo 占位符为 base64 内嵌图片：
        {{LOGO1}} = logo-full.png   （顶部品牌条完整 logo，紫底白字横版）
        {{LOGO2}} = logo-mark.png   （紫色横幅右侧水印徽标）
        {{LOGO3}} = logo-white.png  （页脚深紫底白化 logo）
    - 兼容旧占位符 {{LOGO_FULL_B64}} / {{LOGO_WHITE_B64}}
    - 内嵌后 HTML 不依赖网络与外部文件，DOCX/PDF 转换、直接转发均可用

依赖: 仅标准库。
"""
import argparse
import base64
import os
import sys

BRAND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "brand")

# 占位符 → (品牌文件, 是否需要拼 data URI 前缀)
# 新占位符 {{LOGO1/2/3}} 写作 src="{{LOGO1}}"，需拼完整 data URI；
# 旧占位符 {{LOGO_FULL_B64}}/{{LOGO_WHITE_B64}} 在旧模板中已带前缀，只替换裸 base64
PLACEHOLDERS = {
    "{{LOGO1}}": ("logo-full.png", True),
    "{{LOGO2}}": ("logo-mark.png", True),
    "{{LOGO3}}": ("logo-white.png", True),
    "{{LOGO_FULL_B64}}": ("logo-full.png", False),
    "{{LOGO_WHITE_B64}}": ("logo-white.png", False),
}


def b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def inject(template_path: str, output_path: str) -> None:
    with open(template_path, encoding="utf-8") as f:
        html = f.read()

    used = [t for t in PLACEHOLDERS if t in html]
    if not used:
        sys.exit("[inject_brand] 模板中未找到任何 logo 占位符（{{LOGO1}}/{{LOGO2}}/{{LOGO3}}）")

    for tag, (fname, with_prefix) in PLACEHOLDERS.items():
        if tag not in html:
            continue
        p = os.path.join(BRAND_DIR, fname)
        if not os.path.exists(p):
            sys.exit(f"[inject_brand] 缺少品牌文件: {p}")
        data = b64(p)
        if with_prefix:
            data = "data:image/png;base64," + data
        html = html.replace(tag, data)

    leftover = [t for t in PLACEHOLDERS if t in html]
    if leftover:
        sys.exit(f"[inject_brand] 占位符未替换干净: {leftover}")

    n_img = html.count("data:image/png;base64,")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[inject_brand] OK -> {output_path} ({os.path.getsize(output_path)//1024} KB, 内嵌图片 {n_img} 处)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("template", help="模板 HTML 路径")
    ap.add_argument("-o", "--output", required=True, help="输出 HTML 路径")
    args = ap.parse_args()
    inject(args.template, args.output)
