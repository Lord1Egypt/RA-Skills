"""公共工具：HTML 解析器选择、路径规范化、CSS url() 引用处理。"""
from __future__ import annotations

import posixpath
import re
from urllib.parse import unquote

# 优先 lxml（快、容错好）；未安装时回退标准库 html.parser（功能等价，速度稍慢）
try:  # pragma: no cover - 取决于环境
    import lxml  # noqa: F401
    HTML_PARSER = "lxml"
except ImportError:  # pragma: no cover
    HTML_PARSER = "html.parser"

_EXTERNAL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")  # http: https: mailto: data: 等
CSS_URL_RE = re.compile(r"""url\(\s*(['"]?)([^'")]*?)\1\s*\)""", re.I)
CSS_IMPORT_RE = re.compile(r"""@import\s+(['"])([^'"]+)\1""", re.I)


def is_external(ref: str) -> bool:
    return bool(_EXTERNAL_RE.match(ref)) or ref.startswith("//")


def norm_rel(base_dir: str, ref: str) -> str:
    """把相对引用 resolve 为 OPF 根相对的 posix 路径。"""
    ref = unquote(ref).strip().replace("\\", "/")
    if ref.startswith("/"):
        return posixpath.normpath(ref.lstrip("/"))
    joined = posixpath.join(base_dir, ref) if base_dir else ref
    return posixpath.normpath(joined)


def split_suffix(ref: str) -> tuple[str, str]:
    """'a/b.ttf?#iefix' -> ('a/b.ttf', '?#iefix')。"""
    m = re.search(r"[?#]", ref)
    return (ref[:m.start()], ref[m.start():]) if m else (ref, "")


def rewrite_css_urls(css: str, mapper) -> str:
    """对 CSS 中的 url(...) 与 @import "..." 调用 mapper(ref)；返回 None 表示保持原样。"""
    def _ok(ref: str) -> bool:
        return bool(ref) and not ref.startswith("#") and not is_external(ref)

    def sub_url(m):
        q, ref = m.group(1), m.group(2).strip()
        new = mapper(ref) if _ok(ref) else None
        return m.group(0) if new is None else f"url({q}{new}{q})"

    def sub_imp(m):
        q, ref = m.group(1), m.group(2).strip()
        new = mapper(ref) if _ok(ref) else None
        return m.group(0) if new is None else f"@import {q}{new}{q}"

    return CSS_IMPORT_RE.sub(sub_imp, CSS_URL_RE.sub(sub_url, css or ""))


def css_refs(css: str, base_dir: str) -> set[str]:
    """收集 CSS 引用的资源（OPF 相对路径，已去掉 ?/# 后缀）。"""
    found: set[str] = set()

    def rec(ref: str):
        found.add(norm_rel(base_dir, split_suffix(ref)[0]))
        return None
    rewrite_css_urls(css, rec)
    return found


def norm_css(css: str, base_dir: str) -> str:
    """把 CSS 内相对引用改写为 OPF 相对路径（读入阶段用）。"""
    def m(ref: str):
        p, s = split_suffix(ref)
        return norm_rel(base_dir, p) + s if p else None
    return rewrite_css_urls(css, m)
