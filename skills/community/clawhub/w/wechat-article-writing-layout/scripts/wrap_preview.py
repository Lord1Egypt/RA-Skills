#!/usr/bin/env python3
"""把已校验的公众号正文片段（纯 <section>）包成带「复制」按钮的浏览器预览页。

用户打开预览页 → 点右上角「复制到公众号」→ 按钮选中并复制里面渲染后的富文本
（等价手动 Ctrl+A/Ctrl+C，样式全保留）→ 到公众号编辑器 Ctrl+V 粘贴即可。

按钮和 JS 只存在于预览外壳里，**不在被复制的 section 内**，所以粘进公众号的
仍是干净合规的正文，不含 <script>/<button>。校验请对原始 section 文件跑
validate_gzh_html.py（本预览页含 script/style，不参与校验）。

用法:
    wrap_preview.py <section.html> [output.html]
    默认输出 <section去扩展名>_预览.html
"""

import base64
import html
import mimetypes
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse


IMG_SRC_RE = re.compile(r'(<img\b[^>]*?\bsrc=["\'])([^"\']+)(["\'])', re.I)


def _local_src_to_path(src, base_dir):
    parsed = urlparse(src)
    if parsed.scheme in {"http", "https", "data", "blob", "cid"}:
        return None
    if src.startswith("//"):
        return None
    if parsed.scheme:
        raise ValueError("只接受文稿目录内的相对图片路径")
    folder = Path(base_dir).resolve()
    image = (folder / unquote(parsed.path)).resolve()
    if folder not in image.parents or image.suffix.lower() not in {".jpg",".jpeg",".gif",".webp",".png"}:
        raise ValueError("图片越出文稿目录或格式不支持")
    return image


def inline_local_images(html, base_dir):
    """Convert local image src values to data URLs so copy-to-WeChat can carry images."""
    warnings = []

    def repl(match):
        prefix, src, suffix = match.groups()
        path = _local_src_to_path(src, base_dir)
        if not path:
            return match.group(0)
        if not path.is_file():
            warnings.append(f"图片未找到，保留原路径: {src}")
            return match.group(0)
        mime = mimetypes.guess_type(path.name)[0] or "image/png"
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"{prefix}data:{mime};base64,{data}{suffix}"

    return IMG_SRC_RE.sub(repl, html), warnings


def main():
    if len(sys.argv) < 2:
        print("用法: wrap_preview.py <section.html> [output.html]")
        sys.exit(1)
    src = sys.argv[1]
    if not os.path.isfile(src):
        print(f"✗ 找不到文件: {src}")
        sys.exit(1)

    src_path = Path(src).resolve()
    content = open(src_path, encoding="utf-8").read().strip()
    content, warnings = inline_local_images(content, src_path.parent)
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "assets", "preview-template.html")
    tpl = open(tpl_path, encoding="utf-8").read()

    title = os.path.splitext(os.path.basename(src))[0]
    out_html = tpl.replace("{{TITLE}}", html.escape(title, quote=True)).replace("<!--GZH_CONTENT-->", content)

    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + "_预览.html"
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if Path(out).suffix.lower() not in (".htm",".html"): raise ValueError("请选择 HTML 文件")
    with Path(out).open("x", encoding="utf-8") as fp:
        fp.write(out_html)
    print(f"✓ 已生成带「复制」按钮的预览页: {out}")
    print("  用浏览器打开它，点右上角「复制到公众号」，再去公众号编辑器 Ctrl/⌘+V 粘贴。")
    if warnings:
        print("  图片提示:")
        for warning in warnings:
            print(f"  - {warning}")


if __name__ == "__main__":
    main()
