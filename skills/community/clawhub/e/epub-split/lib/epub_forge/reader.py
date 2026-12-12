"""EPUB 读取：container.xml -> OPF -> manifest/spine/目录(NCX 或 Nav).

章节按 spine 顺序抽取（含 linear="no" 的注释页，不丢内容）；标题与层级优先
取自目录，缺失时回退到正文第一个 heading 或文件名。正文中的资源引用、章节间
链接、内联样式里的 url() 都被规范化为 OPF 相对路径。

加密处理：
- 字体混淆（IDPF / Adobe 算法）→ 读取时自动解混淆，写出的分册字体可正常显示；
- 真正的 DRM（如 Adobe ADEPT 的 aes128-cbc）→ 抛 DRMError，绝不输出乱码书。
"""
from __future__ import annotations

import hashlib
import posixpath
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote, urldefrag
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

from ._util import HTML_PARSER, is_external, norm_css, norm_rel
from .models import Book, Chapter

_HEADING_TAGS = ("h1", "h2", "h3", "h4", "h5", "h6")
IDPF_OBF = "http://www.idpf.org/2008/embedding"
ADOBE_OBF = "http://ns.adobe.com/pdf/enc#RC"
_NON_ASSET_TYPES = ("application/xhtml+xml", "text/html", "application/x-dtbncx+xml",
                    "text/css", "application/oebps-package+xml")
_BODY_ATTRS = ("class", "style", "dir", "lang", "xml:lang")

# 兼容旧代码：外部模块可能引用 reader._norm_rel / reader._is_external
_norm_rel = norm_rel
_is_external = is_external


class DRMError(RuntimeError):
    """EPUB 含真正的 DRM 加密（非字体混淆），无法解析。"""


def _deobfuscate(data: bytes, algo: str, key: bytes) -> bytes:
    n = 1040 if algo == IDPF_OBF else 1024
    head = bytearray(data[:n])
    for i in range(len(head)):
        head[i] ^= key[i % len(key)]
    return bytes(head) + data[n:]


def _obf_key(algo: str, uid: str) -> bytes | None:
    if not uid:
        return None
    if algo == IDPF_OBF:
        return hashlib.sha1("".join(uid.split()).encode("utf-8")).digest()
    raw = uid.strip()
    for p in ("urn:uuid:", "uuid:"):
        if raw.lower().startswith(p):
            raw = raw[len(p):]
    try:
        k = bytes.fromhex(raw.replace("-", "").replace(":", ""))
    except ValueError:
        return None
    return k[:16] if len(k) >= 16 else None


class LazyAssets(Mapping):
    """资源字节的惰性映射：keys/len/in 立即可用（来自 manifest），
    `assets[key]` 才从 epub zip 读字节（混淆字体在此解混淆）。

    真实书（如 283MB / 6710 张图）read_epub 95% 时间都在读图片字节；看目录、
    预览、dry-run 根本不需要图片字节。不做缓存：每张图通常只属于一个分册，
    缓存只会让内存随分册数线性上涨。"""

    def __init__(self, epub_path: str, path_map: dict[str, str],
                 obfuscated: dict[str, tuple[str, bytes]] | None = None):
        self._epub = epub_path
        self._paths = dict(path_map)
        self._obf = dict(obfuscated or {})
        self._zf: zipfile.ZipFile | None = None   # 懒开，所有访问复用同一个 handle

    @property
    def _open(self) -> zipfile.ZipFile:
        if self._zf is None:
            self._zf = zipfile.ZipFile(self._epub)
        return self._zf

    def __getitem__(self, key: str) -> bytes:
        full = self._paths[key]          # KeyError 语义与 dict 一致
        data = self._open.read(full)
        ob = self._obf.get(key)
        if ob:
            data = _deobfuscate(data, *ob)
        return data

    def __iter__(self):
        return iter(self._paths)

    def __len__(self):
        return len(self._paths)

    def __contains__(self, key):
        return key in self._paths

    def close(self) -> None:
        """关闭 zip handle（再次访问会自动重开）。"""
        if self._zf is not None:
            self._zf.close()
            self._zf = None


def _local(tag: str) -> str:
    """去掉命名空间，返回 local-name。"""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _findall_local(root: ET.Element, name: str):
    return [el for el in root.iter() if _local(el.tag) == name]


@dataclass
class _TocEntry:
    title: str
    href: str            # OPF 相对路径（已去 fragment）
    frag: str = ""
    level: int = 1
    children: list["_TocEntry"] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 目录解析
# ---------------------------------------------------------------------------

def _parse_ncx(root: ET.Element, base_dir: str) -> list[_TocEntry]:
    """递归解析 NCX navMap/navPoint 为层级目录。"""
    nav_map = next((el for el in root.iter() if _local(el.tag) == "navMap"), None)
    if nav_map is None:
        return []

    def parse_points(parent: ET.Element, level: int) -> list[_TocEntry]:
        out: list[_TocEntry] = []
        for np in [c for c in parent if _local(c.tag) == "navPoint"]:
            label_el = next((x for x in np.iter() if _local(x.tag) == "text"), None)
            content_el = next((x for x in np if _local(x.tag) == "content"), None)
            title = (label_el.text or "").strip() if label_el is not None else ""
            src = content_el.get("src", "") if content_el is not None else ""
            src, frag = urldefrag(src)
            entry = _TocEntry(title=title, href=norm_rel(base_dir, src) if src else "",
                              frag=frag, level=level)
            entry.children = parse_points(np, level + 1)
            out.append(entry)
        return out

    return parse_points(nav_map, 1)


def _parse_nav_xhtml(xml_bytes: bytes, base_dir: str) -> list[_TocEntry]:
    """解析 EPUB3 Nav 文档中 epub:type="toc" 的嵌套列表。"""
    soup = BeautifulSoup(xml_bytes, HTML_PARSER)
    nav = None
    for tag in soup.find_all("nav"):
        epub_type = tag.get("epub:type") or tag.get("type") or ""
        if "toc" in epub_type:
            nav = tag
            break
    if nav is None:
        nav = soup.find("nav")
    if nav is None:
        return []
    first_list = nav.find(["ol", "ul"])
    if first_list is None:
        return []

    def parse_li(li, level: int) -> _TocEntry:
        a = li.find("a", recursive=False)
        span = li.find("span", recursive=False)
        label = (a or span)
        title = label.get_text(strip=True) if label else ""
        href = ""
        frag = ""
        if a and a.get("href"):
            raw, frag = urldefrag(a["href"])
            href = norm_rel(base_dir, raw) if raw else ""
        entry = _TocEntry(title=title, href=href, frag=frag, level=level)
        sub = li.find(["ol", "ul"], recursive=False)
        if sub is not None:
            entry.children = [parse_li(c, level + 1)
                              for c in sub.find_all("li", recursive=False)]
        return entry

    return [parse_li(li, 1) for li in first_list.find_all("li", recursive=False)]


def _flatten_toc(entries: list[_TocEntry]) -> list[_TocEntry]:
    flat: list[_TocEntry] = []

    def walk(e: _TocEntry):
        flat.append(e)
        for c in e.children:
            walk(c)
    for e in entries:
        walk(e)
    return flat


def _read_encryption(zf: zipfile.ZipFile, names: set[str]) -> dict[str, str]:
    """META-INF/encryption.xml -> {zip 内路径: 算法 URI}。"""
    if "META-INF/encryption.xml" not in names:
        return {}
    try:
        root = ET.fromstring(zf.read("META-INF/encryption.xml"))
    except ET.ParseError:
        return {}
    out: dict[str, str] = {}
    for ed in _findall_local(root, "EncryptedData"):
        m = next((x for x in ed.iter() if _local(x.tag) == "EncryptionMethod"), None)
        cr = next((x for x in ed.iter() if _local(x.tag) == "CipherReference"), None)
        if m is None or cr is None:
            continue
        uri = unquote(cr.get("URI", "")).lstrip("/")
        if uri:
            out[posixpath.normpath(uri)] = m.get("Algorithm", "")
    return out


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------

def read_epub(path: str) -> Book:
    """读取一个 EPUB 文件，返回 Book 模型。"""
    try:
        zf = zipfile.ZipFile(path, "r")
    except zipfile.BadZipFile as e:
        raise ValueError(f"不是有效的 EPUB（zip 结构损坏或并非 epub 文件）: {path}") from e

    with zf:
        names = set(zf.namelist())
        if "META-INF/container.xml" not in names:
            raise ValueError("缺少 META-INF/container.xml，不是标准 EPUB")

        # 0) 加密检测：字体混淆可处理，真 DRM 直接报错
        enc = _read_encryption(zf, names)
        drm = {p: a for p, a in enc.items() if a not in (IDPF_OBF, ADOBE_OBF)}
        if drm:
            algos = ", ".join(sorted(set(drm.values())))
            raise DRMError(f"检测到 DRM 加密（{len(drm)} 个文件，算法 {algos}），"
                           f"无法处理。请从正规渠道获取无 DRM 版本后再试。")

        # 1) container.xml -> OPF 路径
        container = ET.fromstring(zf.read("META-INF/container.xml"))
        rootfile = next((el for el in container.iter() if _local(el.tag) == "rootfile"), None)
        if rootfile is None or not rootfile.get("full-path"):
            raise ValueError("container.xml 中没有 rootfile，无法定位 OPF")
        opf_path = rootfile.get("full-path")
        opf_dir = posixpath.dirname(opf_path)

        def full_of(rel: str) -> str:
            return posixpath.normpath(posixpath.join(opf_dir, rel)) if opf_dir \
                else posixpath.normpath(rel)

        def read_rel(rel: str) -> bytes:
            full = full_of(unquote(rel))
            if full in names:
                return zf.read(full)
            if rel in names:           # 容错：部分打包把路径写死
                return zf.read(rel)
            raise KeyError(f"包内找不到文件: {rel}")

        # 2) OPF
        opf = ET.fromstring(zf.read(opf_path))
        book = Book()

        def dc_text(name: str) -> str:
            el = next((e for e in opf.iter()
                       if _local(e.tag) == name and (e.text or "").strip()), None)
            return (el.text or "").strip() if el is not None else ""

        book.title = dc_text("title") or "未命名"
        book.language = dc_text("language") or "zh-CN"
        book.publisher = dc_text("publisher")
        # unique-identifier 指向的 dc:identifier（字体混淆密钥依赖它）
        uid_attr = opf.get("unique-identifier")
        idents = [e for e in opf.iter() if _local(e.tag) == "identifier" and (e.text or "").strip()]
        uid_el = next((e for e in idents if e.get("id") == uid_attr), None)
        if uid_el is None and idents:
            uid_el = idents[0]
        book.identifier = (uid_el.text or "").strip() if uid_el is not None else ""
        for c in [e for e in opf.iter() if _local(e.tag) == "creator"]:
            if (c.text or "").strip():
                book.authors.append(c.text.strip())

        # manifest / spine
        manifest: dict[str, dict] = {}
        for item in [e for e in opf.iter() if _local(e.tag) == "item"]:
            iid = item.get("id")
            if not iid:
                continue
            manifest[iid] = {
                "href": item.get("href", ""),
                "media-type": item.get("media-type", ""),
                "properties": item.get("properties", ""),
            }

        spine_el = next((e for e in opf.iter() if _local(e.tag) == "spine"), None)
        ncx_id = spine_el.get("toc") if spine_el is not None else None
        spine: list[tuple[str, bool]] = []
        if spine_el is not None:
            for ir in [e for e in spine_el if _local(e.tag) == "itemref"]:
                if ir.get("idref"):
                    # linear="no"（注释/附录页）也读入，否则内容丢失、脚注断链
                    spine.append((ir.get("idref"), ir.get("linear", "yes") != "no"))

        # 封面图：EPUB3 properties="cover-image" 优先，其次 EPUB2 <meta name="cover">
        cover_item = next((v for v in manifest.values()
                           if "cover-image" in v["properties"].split()), None)
        if cover_item is None:
            meta = next((e for e in opf.iter()
                         if _local(e.tag) == "meta" and e.get("name") == "cover"), None)
            if meta is not None:
                cover_item = manifest.get(meta.get("content", ""))
        if cover_item is not None and cover_item["media-type"].startswith("image/"):
            book.cover = norm_rel("", cover_item["href"])

        # 3) 目录：EPUB3 nav 优先，其次 NCX
        toc: list[_TocEntry] = []
        nav_item = next((v for v in manifest.values() if "nav" in v["properties"].split()), None)
        if nav_item is not None:
            try:
                toc = _parse_nav_xhtml(read_rel(nav_item["href"]),
                                       posixpath.dirname(nav_item["href"]))
            except Exception:
                toc = []
        if not toc:
            ncx_cands = []
            if ncx_id and ncx_id in manifest:
                ncx_cands.append(manifest[ncx_id])
            ncx_cands += [v for v in manifest.values()
                          if v["media-type"] == "application/x-dtbncx+xml"]
            for ncx in ncx_cands:
                try:
                    toc = _parse_ncx(ET.fromstring(read_rel(ncx["href"])),
                                     posixpath.dirname(ncx["href"]))
                except Exception:
                    toc = []
                if toc:
                    break

        toc_by_href: dict[str, tuple[str, int]] = {}
        for e in _flatten_toc(toc):
            if e.href and e.href not in toc_by_href:   # 取该文件第一次出现的标题/层级
                toc_by_href[e.href] = (e.title, e.level)
        has_toc = bool(toc_by_href)
        if has_toc:
            book.extra_meta["has_toc"] = "1"

        # 4) 逐章读取（按 spine 顺序）
        prev_level = 1
        for idx, (idref, linear) in enumerate(spine, start=1):
            item = manifest.get(idref)
            if not item:
                continue
            href = item["href"]
            if "html" not in item["media-type"]:
                continue
            try:
                raw = read_rel(href)
            except KeyError:
                continue                      # manifest 声明了但包里缺文件：跳过
            ch = _chapter_from_xhtml(raw=raw, href=href, base_dir=posixpath.dirname(href),
                                     toc_by_href=toc_by_href, fallback_id=f"ch{idx}",
                                     book_title=book.title)
            ch.linear = linear
            if has_toc and ch.href not in toc_by_href:
                # 原目录里没有的文件 = 续页（calibre 的 _split_001、封面等）：
                # 层级跟随前一章；拆分时不会被当成新卷/新章的起点
                ch.in_toc = False
                ch.level = prev_level
            prev_level = ch.level
            book.chapters.append(ch)

        # 5) 资源：css 立即读（很小），其余二进制资源懒加载
        lazy_items: dict[str, str] = {}      # rel -> zip 内路径
        obf: dict[str, tuple[str, bytes]] = {}
        for item in manifest.values():
            href, mt = item["href"], item["media-type"]
            if not href:
                continue
            rel = norm_rel("", href)
            full = full_of(unquote(href))
            if mt == "text/css":
                try:
                    css = read_rel(href).decode("utf-8", "replace")
                except KeyError:
                    continue
                book.styles[rel] = css  # 原样保存：写回同一路径，CSS 内相对引用天然有效
            elif mt not in _NON_ASSET_TYPES and "html" not in mt:
                if full not in names:
                    continue
                lazy_items[rel] = full
                book.asset_types[rel] = mt
                if full in enc:
                    key = _obf_key(enc[full], book.identifier)
                    if key:
                        obf[rel] = (enc[full], key)
        if lazy_items:
            book.assets = LazyAssets(path, lazy_items, obf)
        if book.cover and book.cover not in book.assets:
            book.cover = ""

    return book


# ---------------------------------------------------------------------------
# 章节解析
# ---------------------------------------------------------------------------

def _chapter_from_xhtml(raw: bytes, href: str, base_dir: str,
                        toc_by_href: dict[str, tuple[str, int]],
                        fallback_id: str, book_title: str = "") -> Chapter:
    soup = BeautifulSoup(raw, HTML_PARSER)
    body = soup.find("body")

    # head 中的 css 外链与内联 <style>
    styles: list[str] = []
    head_styles: list[str] = []
    for link in soup.find_all("link"):
        href_attr = link.get("href")
        rel = link.get("rel") or []
        rel = " ".join(rel) if isinstance(rel, list) else rel
        if href_attr and ("stylesheet" in rel or link.get("type") == "text/css"):
            if not is_external(href_attr):
                styles.append(norm_rel(base_dir, href_attr))
    head = soup.find("head")
    if head is not None:
        for st in head.find_all("style"):
            css = st.string if st.string is not None else st.get_text()
            if css and css.strip():
                head_styles.append(norm_css(css, base_dir))

    html_fragment = ""
    text = ""
    first_heading = ""
    body_attrs: dict[str, str] = {}
    if body is not None:
        text = body.get_text("", strip=True)
        h = body.find(_HEADING_TAGS)
        if h is not None:
            first_heading = h.get_text(strip=True)
        for k, v in body.attrs.items():
            if k in _BODY_ATTRS:
                body_attrs[k] = " ".join(v) if isinstance(v, list) else str(v)
        if "style" in body_attrs:
            body_attrs["style"] = norm_css(body_attrs["style"], base_dir)
        _rewrite_refs(body, base_dir)
        html_fragment = "".join(str(child) for child in body.children).strip()

    norm_href = norm_rel("", href)
    title, level = toc_by_href.get(norm_href, ("", 1))
    if not title:
        head_title = ""
        if head is not None and head.find("title") is not None:
            head_title = head.find("title").get_text(strip=True)
            if head_title == book_title:   # calibre 等把书名写进每页 <title>，无区分度
                head_title = ""
        title = first_heading or head_title or _title_from_filename(href)

    return Chapter(id=fallback_id, title=title, html=html_fragment, text=text,
                   level=level, href=norm_href, styles=styles,
                   head_styles=head_styles, body_attrs=body_attrs)


def _rewrite_refs(body, base_dir: str) -> None:
    """把 body 内的资源引用 / 章节间链接 / 内联样式 url() 原地规范化为 OPF 相对路径。"""
    attr_map = (
        ("img", "src"), ("image", "xlink:href"), ("image", "href"),
        ("script", "src"), ("source", "src"), ("video", "src"), ("video", "poster"),
        ("audio", "src"), ("embed", "src"), ("object", "data"), ("track", "src"),
    )
    for tag_name, attr in attr_map:
        for tag in body.find_all(tag_name):
            ref = tag.get(attr)
            if not ref or is_external(ref):
                continue
            ref_no_frag, _frag = urldefrag(ref)
            if not ref_no_frag:
                continue
            tag[attr] = norm_rel(base_dir, ref_no_frag)
    # 章节间链接（脚注、交叉引用）：写回时再按新文件名重定向
    for a in body.find_all("a"):
        ref = (a.get("href") or "").strip()
        if not ref or ref.startswith("#") or is_external(ref):
            continue
        p, frag = urldefrag(ref)
        if p:
            a["href"] = norm_rel(base_dir, p) + (f"#{frag}" if frag else "")
    for tag in body.find_all(style=True):
        tag["style"] = norm_css(tag["style"], base_dir)
    for st in body.find_all("style"):
        if st.string:
            st.string = norm_css(st.string, base_dir)


def _title_from_filename(href: str) -> str:
    name = posixpath.basename(href)
    stem = name.rsplit(".", 1)[0]
    return stem or "章节"