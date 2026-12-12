#!/usr/bin/env python3
"""EPUB 产物校验：结构 / 双目录 / XML / 资源与链接完整性。

用于交付或批量拆分后自检——确认每一本都能被阅读器正常打开、目录条目齐全、
图片/字体等资源与章节间链接没有断链。

用法:
    python3 scripts/verify_epub.py out/分册                  # 校验目录下所有 .epub
    python3 scripts/verify_epub.py a.epub b.epub             # 校验指定文件
    python3 scripts/verify_epub.py out/分册 --quiet          # 只报问题与汇总

退出码 0 = 全部通过；1 = 有失败项。
"""
from __future__ import annotations

import argparse
import glob
import os
import posixpath
import sys
import zipfile
from urllib.parse import unquote, urldefrag
from xml.etree import ElementTree as ET

THIS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(THIS), "lib"))

try:
    import bs4
    from epub_forge._util import HTML_PARSER, css_refs, is_external
    from epub_forge.reader import read_epub
except ModuleNotFoundError as e:
    sys.stderr.write(f"缺少依赖: {e.name}。请先执行：python3 -m pip install beautifulsoup4 pyyaml lxml\n")
    raise SystemExit(3)

CONTAINER = "META-INF/container.xml"


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def check_structure(path: str) -> tuple[list[str], str]:
    """zip 层：mimetype 首项/不压缩/内容、container.xml、OPF 存在、XML 可解析。"""
    issues: list[str] = []
    opf = ""
    with zipfile.ZipFile(path) as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        if not names:
            return ["空压缩包"], opf
        if names[0] != "mimetype":
            issues.append(f"mimetype 非首项（首项={names[0]}）")
        elif infos[0].compress_type != zipfile.ZIP_STORED:
            issues.append("mimetype 被压缩（应为 STORED）")
        if "mimetype" in names and zf.read("mimetype").decode("utf-8", "replace").strip() \
                != "application/epub+zip":
            issues.append("mimetype 内容不正确")
        if CONTAINER not in names:
            issues.append("缺 META-INF/container.xml")
            return issues, opf
        try:
            root = ET.fromstring(zf.read(CONTAINER))
            rf = next((el for el in root.iter() if _local(el.tag) == "rootfile"), None)
            if rf is None:
                issues.append("container.xml 缺 rootfile")
                return issues, opf
            opf = rf.get("full-path") or ""
            if opf not in names:
                issues.append(f"container 指向的 OPF 不存在: {opf}")
        except ET.ParseError as e:
            issues.append(f"container.xml 非法: {e}")
            return issues, opf
        for n in names:
            if n.endswith((".opf", ".ncx", ".xhtml", ".xml")):
                try:
                    ET.fromstring(zf.read(n))
                except ET.ParseError as e:
                    issues.append(f"XML 非法: {n} ({e})")
        # manifest 里声明的文件必须真实存在
        if opf in names:
            try:
                oroot = ET.fromstring(zf.read(opf))
                base = posixpath.dirname(opf)
                for it in [e for e in oroot.iter() if _local(e.tag) == "item"]:
                    full = posixpath.normpath(posixpath.join(base, unquote(it.get("href", ""))))
                    if full not in names:
                        issues.append(f"manifest 声明的文件缺失: {full}")
            except ET.ParseError:
                pass
    return issues, opf


def check_toc(path: str, opf: str) -> tuple[list[str], int, int]:
    """目录层：nav/ncx 存在、两者条目数一致、每个条目指向的文件存在。"""
    issues: list[str] = []
    nav_n = ncx_n = 0
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        navs = [n for n in names if n.endswith("nav.xhtml")]
        ncxs = [n for n in names if n.endswith(".ncx")]
        if not navs:
            issues.append("缺 nav.xhtml（EPUB3 目录）")
        if not ncxs:
            issues.append("缺 toc.ncx（EPUB2 目录）")
        missing: set[str] = set()
        if navs:
            soup = bs4.BeautifulSoup(zf.read(navs[0]), HTML_PARSER)
            navn = next((t for t in soup.find_all("nav")
                         if "toc" in (t.get("epub:type") or t.get("type") or "")), None)
            anchors = navn.find_all("a") if navn else []
            nav_n = len(anchors)
            base = posixpath.dirname(navs[0])
            for a in anchors:
                p = urldefrag(a.get("href", ""))[0]
                if p and posixpath.normpath(posixpath.join(base, unquote(p))) not in names:
                    missing.add(p)
        if ncxs:
            root = ET.fromstring(zf.read(ncxs[0]))
            pts = [el for el in root.iter() if _local(el.tag) == "navPoint"]
            ncx_n = len(pts)
            base = posixpath.dirname(ncxs[0])
            for el in root.iter():
                if _local(el.tag) == "content":
                    p = urldefrag(el.get("src", ""))[0]
                    if p and posixpath.normpath(posixpath.join(base, unquote(p))) not in names:
                        missing.add(p)
    if navs and nav_n == 0:
        issues.append("nav 目录为空")
    if nav_n and ncx_n and nav_n != ncx_n:
        issues.append(f"nav 条目({nav_n}) 与 ncx 条目({ncx_n}) 不一致")
    if missing:
        issues.append(f"目录指向不存在的文件 {len(missing)} 个（如 {sorted(missing)[:3]}）")
    return issues, nav_n, ncx_n


def check_refs(book) -> list[str]:
    """正文资源引用、CSS 内 url()、章节间链接是否都能在包内找到。"""
    issues: list[str] = []
    missing: set[str] = set()
    for ch in book.chapters:
        soup = bs4.BeautifulSoup(ch.html or "", HTML_PARSER)
        for tag in soup.find_all(["img", "image", "source", "video", "audio"]):
            ref = tag.get("src") or tag.get("xlink:href") or tag.get("href")
            if not ref or is_external(ref):
                continue
            if ref not in book.assets:
                missing.add(ref)
    for rel, css in book.styles.items():
        for ref in css_refs(css, posixpath.dirname(rel)):
            if ref not in book.assets and ref not in book.styles:
                missing.add(ref)
    if missing:
        issues.append(f"资源引用断链 {len(missing)} 个（如 {sorted(missing)[:3]}）")

    chapter_hrefs = {c.href for c in book.chapters}
    broken: set[str] = set()
    for ch in book.chapters:
        soup = bs4.BeautifulSoup(ch.html or "", HTML_PARSER)
        for a in soup.find_all("a", href=True):
            ref = a["href"]
            if ref.startswith("#") or is_external(ref):
                continue
            p = urldefrag(ref)[0]
            if p and p not in chapter_hrefs and p not in book.assets:
                broken.add(p)
    if broken:
        issues.append(f"章节间链接断链 {len(broken)} 个（如 {sorted(broken)[:3]}）")
    return issues


def verify(path: str) -> tuple[list[str], dict]:
    stats: dict = {"path": path, "size": os.path.getsize(path)}
    try:
        issues, opf = check_structure(path)
    except zipfile.BadZipFile as e:
        return [f"不是有效的 zip: {e}"], stats
    try:
        book = read_epub(path)
    except Exception as e:  # noqa: BLE001
        issues.append(f"无法解析: {type(e).__name__}: {e}")
        return issues, stats

    stats.update({"title": book.title, "chapters": len(book.chapters),
                  "chars": book.total_chars, "styles": len(book.styles),
                  "assets": len(book.assets), "cover": bool(book.cover)})
    if not book.chapters:
        issues.append("章节为空")
        return issues, stats
    if not any(c.title for c in book.chapters):
        issues.append("所有章节均无标题")

    toc_issues, nav_n, ncx_n = check_toc(path, opf)
    issues.extend(toc_issues)
    stats.update({"nav": nav_n, "ncx": ncx_n})
    issues.extend(check_refs(book))
    return issues, stats


def collect(paths: list[str]) -> list[str]:
    out: list[str] = []
    for p in paths:
        p = os.path.expanduser(p)
        if os.path.isdir(p):
            out.extend(sorted(glob.glob(os.path.join(p, "*.epub"))))
        elif p.lower().endswith(".epub"):
            out.append(p)
        else:
            out.extend(sorted(glob.glob(p)))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="EPUB 产物校验（结构/双目录/XML/资源与链接断链）")
    ap.add_argument("paths", nargs="+", help="EPUB 文件或目录")
    ap.add_argument("--quiet", action="store_true", help="只输出问题与汇总")
    args = ap.parse_args(argv)

    files = collect(args.paths)
    if not files:
        print("未找到任何 .epub")
        return 1

    print("=" * 80)
    failed = 0
    total_chars = total_chapters = 0
    for f in files:
        issues, stats = verify(f)
        mark = "PASS" if not issues else "FAIL"
        failed += bool(issues)
        name = os.path.basename(f)
        if not args.quiet or issues:
            print(f"[{mark}] {name[:44]:<44} "
                  f"{stats.get('chapters', 0):>5}章 目录{stats.get('nav', 0):>4} "
                  f"{stats.get('chars', 0):>10,}字 资源{stats.get('assets', 0):>5} "
                  f"{'封面' if stats.get('cover') else '    '} "
                  f"{stats.get('size', 0) / 1024 / 1024:>6.1f}MB")
        for it in issues:
            print(f"         ↳ {it}")
        total_chars += stats.get("chars", 0)
        total_chapters += stats.get("chapters", 0)

    print("=" * 80)
    print(f"共 {len(files)} 本 | 通过 {len(files) - failed} | 失败 {failed} | "
          f"合计 {total_chapters:,} 章 / {total_chars:,} 字")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
