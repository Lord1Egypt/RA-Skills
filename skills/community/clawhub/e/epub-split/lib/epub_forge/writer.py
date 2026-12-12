"""EPUB 构建：从 Book 模型重新打包为合法 EPUB.

核心职责：
  1. 只打包被实际引用的资源（含 CSS 里 url() 引用的字体/背景图、@import 的样式），
     拆分产物更干净且不丢字体；
  2. 章节统一写入 text/ 目录，正文内 OPF 相对引用重写为相对路径；
  3. 章节间链接（脚注/交叉引用）按新文件名重定向，目标不在本册时去掉链接保留文字；
  4. 自动生成 EPUB3 Nav + EPUB2 NCX 双目录（支持多级；续页不进目录）；
  5. 输出合法 XHTML：补齐 epub:/xlink: 等命名空间、恢复 SVG 驼峰属性（viewBox）；
  6. 每个分册带封面（cover-image），并使用独立 identifier。
"""
from __future__ import annotations

import posixpath
import re
import uuid
import zipfile
from datetime import datetime, timezone
from urllib.parse import urldefrag
from xml.sax.saxutils import escape

from bs4 import BeautifulSoup

from ._util import HTML_PARSER, css_refs, is_external, rewrite_css_urls, split_suffix
from .models import Book, Chapter

_TEXT_DIR = "text"
_EXT_MIME = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".gif": "image/gif", ".svg": "image/svg+xml", ".webp": "image/webp",
    ".woff": "font/woff", ".woff2": "font/woff2", ".ttf": "font/ttf",
    ".otf": "font/otf", ".mp3": "audio/mpeg", ".mp4": "video/mp4",
    ".css": "text/css", ".js": "application/javascript",
}
_RES_ATTRS = (
    ("img", "src"), ("image", "xlink:href"), ("image", "href"),
    ("source", "src"), ("video", "src"), ("video", "poster"), ("audio", "src"),
    ("embed", "src"), ("object", "data"), ("track", "src"), ("script", "src"),
)
_ID_RE = re.compile(r"""\s(?:id|name)\s*=\s*["']([^"']+)["']""")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

# HTML 解析器会把属性/标签名转成小写，而 XHTML 内的 SVG 大小写敏感
# （viewbox ≠ viewBox → 封面等 SVG 页缩放失效），写回时恢复。
_SVG_ATTRS = (
    "viewBox", "preserveAspectRatio", "gradientUnits", "gradientTransform",
    "patternUnits", "patternContentUnits", "patternTransform", "clipPathUnits",
    "maskUnits", "maskContentUnits", "markerWidth", "markerHeight", "markerUnits",
    "refX", "refY", "startOffset", "textLength", "lengthAdjust", "stdDeviation",
    "baseFrequency", "numOctaves", "filterUnits", "primitiveUnits", "spreadMethod",
    "xChannelSelector", "yChannelSelector", "attributeName", "attributeType",
    "repeatCount", "repeatDur", "keyTimes", "keySplines", "calcMode",
    "requiredFeatures", "requiredExtensions", "systemLanguage", "kernelMatrix",
    "tableValues", "surfaceScale", "diffuseConstant", "specularExponent",
    "specularConstant", "edgeMode", "targetX", "targetY", "zoomAndPan",
)
_SVG_TAGS = (
    "clipPath", "linearGradient", "radialGradient", "foreignObject", "textPath",
    "feGaussianBlur", "feOffset", "feBlend", "feColorMatrix", "feComposite",
    "feFlood", "feMerge", "feMergeNode", "feImage", "feTile", "feMorphology",
    "feTurbulence", "feDisplacementMap", "feComponentTransfer", "feFuncR",
    "feFuncG", "feFuncB", "feFuncA", "feSpecularLighting", "feDiffuseLighting",
    "fePointLight", "feSpotLight", "feDistantLight", "feConvolveMatrix",
    "animateMotion", "animateTransform", "animateColor",
)
_SVG_ATTR_MAP = {a.lower(): a for a in _SVG_ATTRS}
_SVG_TAG_MAP = {t.lower(): t for t in _SVG_TAGS}
_SVG_ATTR_RE = re.compile(r"(\s)(" + "|".join(_SVG_ATTR_MAP) + r")(\s*=)")
_SVG_TAG_RE = re.compile(r"(</?)(" + "|".join(_SVG_TAG_MAP) + r")(?=[\s/>])")

# 正文里可能出现的命名空间前缀（epub:type 极常见），根元素必须声明，否则 XML 非法
_PREFIX_RE = re.compile(r"(?:<|\s)([A-Za-z_][\w.-]*):[A-Za-z_][\w.-]*(?=\s*=|[\s/>])")
_KNOWN_NS = {
    "epub": "http://www.idpf.org/2007/ops",
    "xlink": "http://www.w3.org/1999/xlink",
    "svg": "http://www.w3.org/2000/svg",
    "m": "http://www.w3.org/1998/Math/MathML",
    "mathml": "http://www.w3.org/1998/Math/MathML",
    "ibooks": "http://vocabulary.itunes.apple.com/rdf/ibooks/vocabulary-extensions-1.0",
}
_NO_DECL = {"xml", "xmlns"}


def _mime_of(path: str) -> str:
    ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return _EXT_MIME.get(ext, "application/octet-stream")


def _rel(ref: str, from_dir: str) -> str:
    """OPF 相对路径 -> 相对 from_dir 的相对路径。"""
    return posixpath.relpath(ref, from_dir) if from_dir else ref


def _chapter_basename(ch: Chapter) -> str:
    return f"{ch.id}.xhtml"


def _chapter_filename(ch: Chapter) -> str:
    return f"{_TEXT_DIR}/{_chapter_basename(ch)}"


def _attr(v: str) -> str:
    return escape(v, {'"': "&quot;"})


def _fix_xml(html: str) -> str:
    html = _CTRL_RE.sub("", html)
    if "<svg" in html:
        html = _SVG_ATTR_RE.sub(lambda m: m.group(1) + _SVG_ATTR_MAP[m.group(2)] + m.group(3), html)
        html = _SVG_TAG_RE.sub(lambda m: m.group(1) + _SVG_TAG_MAP[m.group(2)], html)
    return html


def _ns_decls(*chunks: str) -> str:
    prefixes = {"epub", "xlink"}
    for c in chunks:
        if ":" in c:
            prefixes.update(_PREFIX_RE.findall(c))
    prefixes -= _NO_DECL
    return "".join(
        f' xmlns:{p}="{_KNOWN_NS.get(p, "urn:x-epub-split:" + p)}"' for p in sorted(prefixes))


class _LinkIndex:
    """章节间链接重定向：源文件路径 / 锚点 id -> 新文件名。"""

    def __init__(self, chapters: list[Chapter]):
        self.by_href: dict[str, list[str]] = {}
        self.by_id: dict[str, list[str]] = {}
        self.ids_of: dict[str, set[str]] = {}
        for ch in chapters:
            f = _chapter_basename(ch)
            for h in [ch.href, *ch.alias_hrefs]:
                if h:
                    self.by_href.setdefault(h, []).append(f)
            ids = set(_ID_RE.findall(ch.html or ""))
            self.ids_of[f] = ids
            for i in ids:
                self.by_id.setdefault(i, []).append(f)

    def resolve(self, path: str, frag: str, cur: str) -> str | None:
        cand = self.by_href.get(path, []) if path else []
        if frag:
            with_id = self.by_id.get(frag, [])
            tgt = next((f for f in cand if f in with_id), None)
            if tgt is None and cand:
                tgt = cand[0]
            if tgt is None and len(with_id) == 1:      # 源文件被合并/切分过，但锚点全书唯一
                tgt = with_id[0]
            if tgt is None:
                return None
            return f"#{frag}" if tgt == cur else f"{tgt}#{frag}"
        return cand[0] if cand else None


def _rewrite_and_collect(book: Book, ch: Chapter, links: _LinkIndex
                         ) -> tuple[str, set[str], dict[str, str]]:
    """重写一章的资源引用为相对 text/ 的路径，重定向章节间链接，并收集被引用资源。

    返回 (新 body html, 被引用的资源 OPF 相对路径集合, 新 body 属性)。
    """
    used: set[str] = set()

    def css_mapper(ref: str):
        p, s = split_suffix(ref)
        if not p:
            return None
        used.add(p)
        return _rel(p, _TEXT_DIR) + s

    body_attrs = dict(ch.body_attrs)
    if "style" in body_attrs:
        body_attrs["style"] = rewrite_css_urls(body_attrs["style"], css_mapper)
    if not ch.html:
        return "", used, body_attrs

    soup = BeautifulSoup(ch.html, HTML_PARSER)
    root = soup.body or soup
    cur = _chapter_basename(ch)

    for tag_name, attr in _RES_ATTRS:
        for tag in root.find_all(tag_name):
            ref = tag.get(attr)
            if not ref or is_external(ref):
                continue
            used.add(ref)
            tag[attr] = _rel(ref, _TEXT_DIR)

    for tag in root.find_all(style=True):
        tag["style"] = rewrite_css_urls(tag["style"], css_mapper)
    for st in root.find_all("style"):
        if st.string:
            st.string = rewrite_css_urls(st.string, css_mapper)

    for a in root.find_all("a"):
        ref = (a.get("href") or "").strip()
        if not ref or is_external(ref):
            continue
        path, frag = urldefrag(ref)
        if not path:                                   # 本文件内锚点
            if frag and frag not in links.ids_of.get(cur, ()):
                new = links.resolve("", frag, cur)     # 巨章被切开后锚点可能落到别的文件
                if new:
                    a["href"] = new
            continue
        if path in book.assets or path in book.styles:  # 指向资源（如大图）的链接
            used.add(path)
            a["href"] = _rel(path, _TEXT_DIR) + (f"#{frag}" if frag else "")
            continue
        new = links.resolve(path, frag, cur)
        if new is None:
            del a["href"]          # 目标不在本册：去掉链接、保留文字与锚点 id
        else:
            a["href"] = new

    html = "".join(str(c) for c in root.children).strip()
    return _fix_xml(html), used, body_attrs


def _render_chapter_xhtml(book: Book, ch: Chapter, body_html: str,
                          head_css: list[str], body_attrs: dict[str, str]) -> str:
    links = "\n".join(
        f'  <link rel="stylesheet" type="text/css" href="{_attr(_rel(s, _TEXT_DIR))}"/>'
        for s in ch.styles if s in book.styles
    )
    inline = "\n".join(
        f'  <style type="text/css">/*<![CDATA[*/\n{css.replace("]]>", "]] >")}\n/*]]>*/</style>'
        for css in head_css
    )
    battrs = "".join(f' {k}="{_attr(_CTRL_RE.sub("", v))}"' for k, v in body_attrs.items())
    lang = _attr(book.language)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        f'<html xmlns="http://www.w3.org/1999/xhtml"{_ns_decls(body_html, battrs)} '
        f'xml:lang="{lang}" lang="{lang}">\n'
        "<head>\n"
        '  <meta charset="utf-8"/>\n'
        f"  <title>{escape(ch.title or '')}</title>\n"
        + (links + "\n" if links else "")
        + (inline + "\n" if inline else "")
        + "</head>\n"
        f"<body{battrs}>\n"
        f"{body_html}\n"
        "</body>\n</html>\n"
    )


# ---------------------------------------------------------------------------
# 目录树
# ---------------------------------------------------------------------------

def _build_tree(chapters: list[Chapter]) -> list[dict]:
    root: list[dict] = []
    stack: list[tuple[int, dict]] = []
    for ch in chapters:
        node = {"ch": ch, "children": []}
        lvl = max(1, ch.level)
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            root.append(node)
        stack.append((lvl, node))
    return root


def _tree_depth(nodes: list[dict]) -> int:
    return max((1 + _tree_depth(n["children"]) for n in nodes), default=0)


def _toc_chapters(chapters: list[Chapter]) -> list[Chapter]:
    """进目录的章节：原目录里有的（续页不进）；若一个都没有则全部进，保证目录非空。"""
    return [c for c in chapters if c.in_toc] or list(chapters)


def _label(ch: Chapter) -> str:
    return escape(_CTRL_RE.sub("", ch.title or "") or "（无标题）")


def _render_nav(book: Book, tree: list[dict]) -> str:
    def items(nodes: list[dict], indent: int) -> str:
        pad = "  " * indent
        lines = [f"{pad}<ol>"]
        for n in nodes:
            ch = n["ch"]
            lines.append(f'{pad}  <li><a href="{_attr(_chapter_filename(ch))}">{_label(ch)}</a>')
            if n["children"]:
                lines[-1] += "\n" + items(n["children"], indent + 2) + f"\n{pad}  </li>"
            else:
                lines[-1] += "</li>"
        lines.append(f"{pad}</ol>")
        return "\n".join(lines)

    lang = _attr(book.language)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" '
        'xmlns:epub="http://www.idpf.org/2007/ops" '
        f'xml:lang="{lang}" lang="{lang}">\n'
        "<head>\n"
        '  <meta charset="utf-8"/>\n'
        f"  <title>{escape(book.title)} - 目录</title>\n"
        "</head>\n<body>\n"
        '  <nav epub:type="toc" id="toc">\n'
        f"    <h1>{escape(book.title)}</h1>\n"
        f"{items(tree, 3)}\n"
        "  </nav>\n"
        "</body>\n</html>\n"
    )


def _render_ncx(book: Book, tree: list[dict], uid: str) -> str:
    counter = {"n": 0}

    def points(nodes: list[dict], indent: int) -> str:
        pad = "  " * indent
        out = []
        for n in nodes:
            counter["n"] += 1
            ch = n["ch"]
            nid = f"navPoint-{counter['n']}"
            head = (
                f'{pad}<navPoint id="{nid}" playOrder="{counter["n"]}">\n'
                f"{pad}  <navLabel><text>{_label(ch)}</text></navLabel>\n"
                f'{pad}  <content src="{_attr(_chapter_filename(ch))}"/>\n'
            )
            if n["children"]:
                out.append(head + points(n["children"], indent + 1) + f"\n{pad}</navPoint>")
            else:
                out.append(head + f"{pad}</navPoint>")
        return "\n".join(out)

    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" '
        '"http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        " <head>\n"
        f'  <meta name="dtb:uid" content="{_attr(uid)}"/>\n'
        f'  <meta name="dtb:depth" content="{max(1, _tree_depth(tree))}"/>\n'
        '  <meta name="dtb:totalPageCount" content="0"/>\n'
        '  <meta name="dtb:maxPageNumber" content="0"/>\n'
        " </head>\n"
        f" <docTitle><text>{escape(book.title)}</text></docTitle>\n"
        " <navMap>\n"
        f"{points(tree, 2)}\n"
        " </navMap>\n"
        "</ncx>\n"
    )


def _render_opf(book: Book, uid: str, manifest_items: list[dict],
                spine: list[tuple[str, bool]], cover_id: str | None) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    creators = "".join(f"    <dc:creator>{escape(a)}</dc:creator>\n" for a in book.authors)
    publisher = f"    <dc:publisher>{escape(book.publisher)}</dc:publisher>\n" if book.publisher else ""
    cover_meta = f'    <meta name="cover" content="{cover_id}"/>\n' if cover_id else ""
    manifest_xml = "\n".join(
        f'    <item id="{it["id"]}" href="{_attr(it["href"])}" media-type="{_attr(it["media-type"])}"'
        + (f' properties="{it["properties"]}"' if it.get("properties") else "") + "/>"
        for it in manifest_items
    )
    spine_xml = "\n".join(
        f'    <itemref idref="{iid}"' + ("" if linear else ' linear="no"') + "/>"
        for iid, linear in spine
    )
    lang = _attr(book.language)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
        f'unique-identifier="bookid" xml:lang="{lang}">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'    <dc:identifier id="bookid">{escape(uid)}</dc:identifier>\n'
        f"    <dc:title>{escape(book.title)}</dc:title>\n"
        f"    <dc:language>{escape(book.language)}</dc:language>\n"
        f"{publisher}{creators}{cover_meta}"
        f'    <meta property="dcterms:modified">{now}</meta>\n'
        "  </metadata>\n"
        "  <manifest>\n"
        f"{manifest_xml}\n"
        "  </manifest>\n"
        '  <spine toc="ncx">\n'
        f"{spine_xml}\n"
        "  </spine>\n"
        "</package>\n"
    )


_CONTAINER_XML = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
    "  <rootfiles>\n"
    '    <rootfile full-path="OEBPS/content.opf" '
    'media-type="application/oebps-package+xml"/>\n'
    "  </rootfiles>\n"
    "</container>\n"
)

_RESERVED = {"nav.xhtml", "toc.ncx", "content.opf"}


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def write_epub(book: Book, out_path: str) -> dict:
    """把 Book 写成 EPUB 文件，返回打包统计信息。"""
    if not book.chapters:
        raise ValueError(f"《{book.title}》没有任何章节，拒绝写出空书")

    # 重排章节 id，保证连续唯一
    for i, ch in enumerate(book.chapters, start=1):
        ch.id = f"ch{i}"
    links = _LinkIndex(book.chapters)

    # 重写引用并收集被引用资源
    used_styles: set[str] = set()
    used_assets: set[str] = set()
    rendered: list[tuple[Chapter, str]] = []

    def use_css(rel: str):
        if rel in used_styles:
            return
        used_styles.add(rel)
        for ref in css_refs(book.styles[rel], posixpath.dirname(rel)):
            if ref in book.styles:
                use_css(ref)
            else:
                used_assets.add(ref)

    for ch in book.chapters:
        body_html, used, battrs = _rewrite_and_collect(book, ch, links)
        head_css = [rewrite_css_urls(css, lambda r: _head_css_map(r, used)) for css in ch.head_styles]
        for u in used:
            if u in book.styles:
                use_css(u)
            else:
                used_assets.add(u)
        for s in ch.styles:
            if s in book.styles:
                use_css(s)
        rendered.append((ch, _render_chapter_xhtml(book, ch, body_html, head_css, battrs)))
        for u in used:                     # head 内联样式里新收集到的
            if u not in book.styles:
                used_assets.add(u)

    if book.cover and book.cover in book.assets:
        used_assets.add(book.cover)

    uid = book.identifier or f"urn:uuid:{uuid.uuid4()}"

    manifest_items: list[dict] = []
    spine: list[tuple[str, bool]] = []
    files: dict[str, bytes] = {}  # 包内路径 -> 内容

    for ch, xhtml in rendered:
        props = [p for p, k in (("svg", "<svg"), ("mathml", "<math"), ("scripted", "<script"))
                 if k in xhtml]
        manifest_items.append({"id": ch.id, "href": _chapter_filename(ch),
                               "media-type": "application/xhtml+xml",
                               "properties": " ".join(props)})
        spine.append((ch.id, ch.linear))
        files[f"OEBPS/{_chapter_filename(ch)}"] = xhtml.encode("utf-8")

    manifest_items.append({"id": "nav", "href": "nav.xhtml",
                           "media-type": "application/xhtml+xml", "properties": "nav"})
    manifest_items.append({"id": "ncx", "href": "toc.ncx",
                           "media-type": "application/x-dtbncx+xml"})

    reserved = _RESERVED | {_chapter_filename(ch) for ch in book.chapters}
    for n, rel_path in enumerate(sorted(used_styles), start=1):
        if rel_path in reserved:
            continue
        manifest_items.append({"id": f"css-{n}", "href": rel_path, "media-type": "text/css"})
        files[f"OEBPS/{rel_path}"] = book.styles[rel_path].encode("utf-8")

    cover_id = None
    n_assets = 0
    for rel_path in sorted(used_assets):
        if rel_path not in book.assets or rel_path in reserved or rel_path.startswith(".."):
            continue
        n_assets += 1
        aid = f"asset-{n_assets}"
        item = {"id": aid, "href": rel_path,
                "media-type": book.asset_types.get(rel_path) or _mime_of(rel_path)}
        if rel_path == book.cover:
            item["properties"] = "cover-image"
            cover_id = aid
        manifest_items.append(item)
        files[f"OEBPS/{rel_path}"] = book.assets[rel_path]

    tree = _build_tree(_toc_chapters(book.chapters))
    files["OEBPS/nav.xhtml"] = _render_nav(book, tree).encode("utf-8")
    files["OEBPS/toc.ncx"] = _render_ncx(book, tree, uid).encode("utf-8")
    files["OEBPS/content.opf"] = _render_opf(book, uid, manifest_items, spine, cover_id).encode("utf-8")
    files["META-INF/container.xml"] = _CONTAINER_XML.encode("utf-8")

    # 打包：mimetype 首项且不压缩
    with zipfile.ZipFile(out_path, "w") as zf:
        zf.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip",
                    compress_type=zipfile.ZIP_STORED)
        for path, data in files.items():
            zf.writestr(path, data, compress_type=zipfile.ZIP_DEFLATED)

    if hasattr(book.assets, "close"):   # 释放源 zip handle（再次访问会自动重开）
        book.assets.close()

    return {
        "out": out_path,
        "chapters": len(book.chapters),
        "toc_entries": len(_toc_chapters(book.chapters)),
        "styles": len(used_styles),
        "assets": n_assets,
        "chars": book.total_chars,
        "cover": bool(cover_id),
    }


def _head_css_map(ref: str, used: set[str]):
    p, s = split_suffix(ref)
    if not p:
        return None
    used.add(p)
    return _rel(p, _TEXT_DIR) + s