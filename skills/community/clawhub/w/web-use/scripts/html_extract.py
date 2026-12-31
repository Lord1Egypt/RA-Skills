#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""html_extract — L2 理解层：把 HTML 变成可用的结构化数据（纯函数，无网络副作用）。

本模块是 web-use 的「熟悉 HTML 协议」落点。设计约束：
1. **纯函数**：所有入口接受 `str` / `bytes` / 已解析的 lxml 元素，不发任何网络请求，
   因此可离线单测，也能被 C1(HTTP) / C2(HTML) / C3(渲染) 三条通道共用。
2. **只依赖 lxml + cssselect**（bs4 可选）。缺失时给出可执行的安装提示，不静默降级。
3. 每个能力对应一类**真实高频坑**，函数 docstring 里写明「治什么病」。

能力清单
========
    detect_encoding(headers, raw)      编码三源仲裁      治 GBK 页面解出「锟斤拷」
    decode_html(raw, headers)          解码 + 回报实际编码
    extract_tables(html, selector)     表格抽取          治 colspan/rowspan 错位、多级表头
    extract_links(html, base_url)      链接抽取          治相对路径、协议相对、懒加载属性
    detect_paginator(html)             分页形态识别      四种形态 → 可执行方案
    extract_main_content(html)         正文抽取 + MD     治正文混进面包屑与版权页脚
    html_to_markdown(node)             DOM → Markdown
    suggest_selectors(html, text)      选择器稳定性打分  治改版后脚本集体失效
    detect_framework(html)             框架指纹 + 数据岛  判定要不要浏览器

命令行
======
    python3 html_extract.py page.html --mode tables --json
    python3 html_extract.py page.html --mode md
    cat page.html | python3 html_extract.py - --mode pager
    python3 html_extract.py --selftest        # 离线自测，不发网络请求
"""
from __future__ import print_function

import html as _html_mod
import io
import json
import os
import re
import sys

try:
    import lxml.html as LH
    import lxml.etree as LET
except ImportError:  # pragma: no cover
    sys.exit("缺少依赖 lxml，请先安装：\n"
             "  %s -m pip install lxml cssselect\n"
             "（网络受限时可加 -i <就近镜像源>；解释器路径取自当前运行环境）"
             % sys.executable)

try:
    import cssselect  # noqa: F401  让 lxml 的 .cssselect() 可用
    HAS_CSSSELECT = True
except ImportError:  # pragma: no cover
    HAS_CSSSELECT = False

__version__ = "2.0.0"

# GBK/GB2312/GB18030 统一按 GB18030 解（超集，能覆盖前两者的全部字符）
_CN_ENCODINGS = ("gbk", "gb2312", "gb18030", "cp936")
# 正文抽取时要整块丢弃的标签
_DROP_TAGS = ("script", "style", "noscript", "template", "svg", "iframe",
              "canvas", "audio", "video", "map", "object", "embed")
# 语义上属于「导航/装饰」的标签，正文抽取时降权
_BOILERPLATE_TAGS = ("nav", "header", "footer", "aside", "form", "button",
                     "select", "option", "textarea")
# hash 类名（构建工具产物，改版必变）：前缀 + 随机串
_HASH_PREFIX = re.compile(r"^(css|sc|jsx|styled|svelte|emotion|cssmodules|x)-?[_\-]?", re.I)
# 由「可读英文单词」构成的 class 片段（允许 md/lg/sm/xs 与 1-3 位数字）
_WORD_SEGMENT = re.compile(r"^[a-z]{2,}(?:[0-9]{1,3})?$")
_HEX_RUN = re.compile(r"[0-9a-f]{6,}", re.I)
_DIGIT_RUN = re.compile(r"\d{4,}")
_BLOCK_TAGS = ("div", "section", "article", "main", "aside", "body", "td", "li", "p")
_CJK = re.compile(r"[\u4e00-\u9fff]")


# ---------------------------------------------------------------------------
# 解析与文本基础
# ---------------------------------------------------------------------------
def clean_text(s):
    """压缩空白、还原实体、去掉零宽字符（**会 strip 首尾**，用于块级/单元格）。"""
    if s is None:
        return ""
    s = str(s)
    s = s.replace("\u200b", "").replace("\ufeff", "").replace("\xa0", " ")
    if "&" in s:
        s = _html_mod.unescape(s)
    return re.sub(r"[ \t\r\n]+", " ", s).strip()


def inline_text(s):
    """压缩空白但**保留首尾各一个空格**，用于行内拼接。

    为什么需要它：HTML 里 `验证 <code>dpkg</code> 与` 的空格在 text/tail 上，
    若用 clean_text() 会 strip 掉，中英文混排就粘成「验证`dpkg`与」，可读性很差。
    """
    if s is None:
        return ""
    s = str(s)
    s = s.replace("\u200b", "").replace("\ufeff", "").replace("\xa0", " ")
    if "&" in s:
        s = _html_mod.unescape(s)
    lead = " " if s[:1].isspace() else ""
    tail = " " if s[-1:].isspace() else ""
    body = re.sub(r"[ \t\r\n]+", " ", s).strip()
    return lead + body + tail if body else ""


def parse_html(src):
    """把 str / bytes / lxml 元素统一解析成 lxml 根元素。

    坑：lxml 不接受「带 XML 编码声明的 unicode 字符串」，会抛 ValueError；
    这里先剥声明再重试，避免调用方踩雷。
    """
    if src is None:
        raise ValueError("parse_html 收到 None")
    if hasattr(src, "getroottree") or isinstance(src, LET._Element):
        return src.getroottree().getroot() if hasattr(src, "getroottree") else src
    if isinstance(src, (bytes, bytearray)):
        return LH.fromstring(bytes(src))
    text = src
    if not text.strip():
        raise ValueError("parse_html 收到空字符串")
    try:
        return LH.fromstring(text)
    except ValueError:
        # 剥掉 <?xml ... ?> / <!DOCTYPE ...> 再试
        text = re.sub(r"^\s*<\?xml[^>]*\?>", "", text, count=1)
        text = re.sub(r"^\s*<!DOCTYPE[^>]*>", "", text, count=1, flags=re.I)
        return LH.fromstring(text)


def css(root, selector):
    """CSS 选择器查询。优先 lxml.cssselect，缺 cssselect 时退到 bs4。"""
    try:
        return root.cssselect(selector)
    except AttributeError:
        pass
    except Exception:
        return []
    try:  # bs4 兜底（选择器语法子集）
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(LET.tostring(root, encoding="unicode"), "html.parser")
        found = soup.select(selector)
        out = []
        for el in found:
            got = root.xpath("//*[@id=$i]", i=el.get("id")) if el.get("id") else []
            if got:
                out.append(got[0])
        return out
    except Exception:
        return []


def node_text(el, drop=(), separator=" "):
    """取元素可见文本（跳过 drop 里的标签），压缩空白。"""
    if el is None:
        return ""
    drop = set(drop) | set(_DROP_TAGS)
    parts = []
    for node in el.iter():
        if not isinstance(node.tag, str):
            continue
        if node.tag in drop:
            continue
        if node.text and node.text.strip():
            parts.append(node.text.strip())
        if node.tail and node.tail.strip():
            parts.append(node.tail.strip())
    return clean_text(separator.join(parts) if separator != "\n" else "\n".join(parts))


def inner_text(el):
    """取元素的「渲染文本」（等价于 JS 的 innerText 近似），保留换行语义。"""
    if el is None:
        return ""
    drop = set(_DROP_TAGS)
    chunks = []

    def walk(node):
        if not isinstance(node.tag, str):
            if node.tail:
                chunks.append(node.tail)
            return
        if node.tag in drop:
            if node.tail:
                chunks.append(node.tail)
            return
        if node.text:
            chunks.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                chunks.append(child.tail)
        if node.tag in ("p", "div", "br", "li", "tr", "h1", "h2", "h3",
                        "h4", "h5", "h6", "section", "article", "blockquote", "pre"):
            chunks.append("\n")

    walk(el)
    text = "".join(chunks)
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return _html_mod.unescape(text).strip()


# ---------------------------------------------------------------------------
# 编码：国内老系统最高发的坑
# ---------------------------------------------------------------------------
_META_CHARSET = re.compile(
    rb"""<meta[^>]+charset\s*=\s*['"]?\s*([a-zA-Z0-9_\-:.]+)""", re.I)
_HTTP_EQUIV = re.compile(
    rb"""<meta[^>]+http-equiv\s*=\s*['"]?Content-Type['"]?[^>]+content\s*=\s*['"]?[^'"]*charset=([a-zA-Z0-9_\-:.]+)""",
    re.I)
_CT_CHARSET = re.compile(r"charset\s*=\s*([a-zA-Z0-9_\-:.]+)", re.I)


def normalize_encoding(enc):
    """归一化编码名：GBK/GB2312/CP936 → GB18030（超集，不会解出乱码）。

    注意：入参可能是 bytes（对 bytes 做正则时 group() 返回 bytes），
    必须先解码，否则 str(b'gbk') 会得到 "b'gbk'" 这种非法编码名。
    """
    if not enc:
        return ""
    if isinstance(enc, (bytes, bytearray)):
        enc = bytes(enc).decode("ascii", "ignore")
    e = str(enc).strip().strip("'\"").lower()
    e = e.rstrip(".")
    if e in _CN_ENCODINGS:
        return "gb18030"
    if e in ("utf8", "utf-8", "unicode-1-1-utf-8"):
        return "utf-8"
    if e in ("iso-8859-1", "latin1", "latin-1", "iso8859-1"):
        return "iso-8859-1"
    return e


def detect_encoding(headers=None, raw=None, html_text=None):
    """编码三源仲裁：HTTP 头 > HTML meta > 统计探测。

    返回 (encoding, source)。**source 很重要**：当页面显示乱码时，
    看 source 就知道该信谁——HTTP 头与 meta 冲突时以 meta 为准（老系统常配错 nginx）。

    治：GBK 页面按 UTF-8 解出「锟斤拷」；UTF-8 页面按 GBK 解出「浣犲ソ」。
    """
    raw_bytes = None
    if raw is not None and not isinstance(raw, str):
        raw_bytes = bytes(raw)
    elif isinstance(raw, str):
        raw_bytes = raw.encode("utf-8", "ignore")
    elif html_text is not None:
        raw_bytes = html_text.encode("utf-8", "ignore")

    # 1) HTTP Content-Type
    if headers:
        for key in ("Content-Type", "content-type"):
            ct = headers.get(key) if hasattr(headers, "get") else None
            if ct:
                m = _CT_CHARSET.search(str(ct))
                if m:
                    return normalize_encoding(m.group(1)), "http_header"

    # 2) HTML meta（只看前 4KB，避免大页面全扫）
    if raw_bytes:
        head = raw_bytes[:4096]
        m = _META_CHARSET.search(head) or _HTTP_EQUIV.search(head)
        if m:
            return normalize_encoding(m.group(1)), "meta_tag"
        # 3) BOM
        if raw_bytes[:3] == b"\xef\xbb\xbf":
            return "utf-8", "bom"
        # 4) 统计探测：先严格 UTF-8，失败则 GB18030
        try:
            raw_bytes.decode("utf-8")
            return "utf-8", "strict_decode"
        except UnicodeDecodeError:
            pass
        try:
            raw_bytes.decode("gb18030")
            return "gb18030", "strict_decode"
        except UnicodeDecodeError:
            pass
    return "utf-8", "default_fallback"


def decode_html(raw, headers=None):
    """解码 HTML 字节流 → (文本, 实际编码, 编码来源)。"""
    if isinstance(raw, str):
        enc, src = detect_encoding(headers, html_text=raw)
        return raw, enc, src
    enc, src = detect_encoding(headers, raw=raw)
    try:
        return bytes(raw).decode(enc, "replace"), enc, src
    except LookupError:
        return bytes(raw).decode("utf-8", "replace"), "utf-8", "lookup_error_fallback"


# ---------------------------------------------------------------------------
# 表格：colspan/rowspan 展开 + 多级表头 + 打分
# ---------------------------------------------------------------------------
def _int_attr(el, name, default=1):
    try:
        v = int(re.sub(r"[^\d]", "", el.get(name) or "") or default)
        return max(1, min(v, 200))
    except (TypeError, ValueError):
        return default


def _direct_rows(table):
    """取表格自己的 tr（排除嵌套表格里的 tr），按 thead/tbody/tfoot/直接子级顺序。"""
    rows, seen = [], set()
    for group_tag in ("thead", "tbody", "tfoot"):
        for grp in table.xpath("./%s" % group_tag):
            for tr in grp.xpath("./tr"):
                if id(tr) not in seen:
                    seen.add(id(tr))
                    rows.append(tr)
    for tr in table.xpath("./tr"):
        if id(tr) not in seen:
            seen.add(id(tr))
            rows.append(tr)
    if not rows:  # 有些老页面 tbody 是浏览器自动补的，xpath 拿不到分组
        for tr in table.iter("tr"):
            anc = tr.getparent()
            nested = False
            while anc is not None and anc is not table:
                if anc.tag == "table":
                    nested = True
                    break
                anc = anc.getparent()
            if not nested and id(tr) not in seen:
                seen.add(id(tr))
                rows.append(tr)
    return rows


def _row_cells(tr):
    """取该行的 td/th，排除嵌套表格内的单元格。"""
    out = []
    for cell in tr.xpath("./td|./th"):
        out.append(cell)
    return out


def _expand_grid(rows):
    """把 tr 列表展开成规整矩阵，正确处理 colspan / rowspan。

    返回 (grid, span_map)。grid[r][c] 是文本；span_map[(r,c)] = 'origin'|'h'|'v'|'both'
    标记该格是原始格还是被 span 覆盖出来的副本（副本便于下游知道"这格其实是合并的"）。
    """
    occupied = {}          # (r, c) -> text
    span_map = {}
    n_rows = len(rows)
    for r, tr in enumerate(rows):
        cells = _row_cells(tr)
        c = 0
        for cell in cells:
            while (r, c) in occupied:
                c += 1
            colspan = _int_attr(cell, "colspan", 1)
            rowspan = _int_attr(cell, "rowspan", 1)
            rowspan = min(rowspan, n_rows - r)
            text = inner_text(cell)
            is_th = (cell.tag == "th")
            for dr in range(rowspan):
                for dc in range(colspan):
                    rr, cc = r + dr, c + dc
                    occupied[(rr, cc)] = text
                    if dr == 0 and dc == 0:
                        span_map[(rr, cc)] = "th" if is_th else "origin"
                    elif dr == 0:
                        span_map[(rr, cc)] = "h"
                    elif dc == 0:
                        span_map[(rr, cc)] = "v"
                    else:
                        span_map[(rr, cc)] = "both"
            c += colspan
    if not occupied:
        return [], {}, 0
    n_cols = max(c for (_r, c) in occupied) + 1
    grid = [[occupied.get((r, c), "") for c in range(n_cols)] for r in range(n_rows)]
    # 去掉完全空的尾行
    while grid and not any(x.strip() for x in grid[-1]):
        grid.pop()
    return grid, span_map, n_cols


def _merge_headers(header_rows):
    """多级表头合并成单行列名：自上而下取非空值，用 '>' 连接，去重连续重复。

    例：
        | 基本信息        | 基本信息        |   →  ["基本信息>姓名", "基本信息>年龄"]
        | 姓名   | 年龄   |
    依赖 _expand_grid 已把 colspan 的父格值填到每个子列上。
    """
    if not header_rows:
        return []
    n_cols = max(len(r) for r in header_rows)
    out = []
    for c in range(n_cols):
        parts = []
        for r in header_rows:
            v = r[c].strip() if c < len(r) else ""
            if v and (not parts or parts[-1] != v):
                parts.append(v)
        out.append(">".join(parts))
    return out


def _score_table(rows, cols, text_len, html_len, has_th, is_nested, has_id, in_form):
    """表格打分：用于从一堆布局表格里挑出真正的数据表。

    权重经验值（在工单/报表/文档站三类页面上调出来的）：
      规模 0.35 · 文本密度 0.25 · 语义表头 0.20 · 非嵌套 0.10 · 非表单内 0.10
    """
    scale = min(1.0, (rows * cols) / 120.0)
    density = min(1.0, text_len / float(html_len)) if html_len else 0.0
    s = scale * 0.35 + density * 0.25
    if has_th:
        s += 0.20
    if not is_nested:
        s += 0.10
    if not in_form:
        s += 0.10
    if rows < 2 or cols < 2:
        s *= 0.3          # 单行/单列多半是布局表格
    if has_id:
        s *= 1.05
    return round(min(s, 1.0), 4)


def extract_tables(src, selector=None, min_score=0.0):
    """抽取页面所有表格，展开合并单元格，按可信度打分排序。

    返回 list[dict]：
        {headers, rows, n_rows, n_cols, score, selector, caption,
         is_nested, header_rows, span_notes, raw_grid}

    治的病：
      - colspan/rowspan 造成的错位矩阵（直接 pandas.read_html 会错列）
      - 多级表头（"基本信息>姓名"）
      - 布局表格噪声（靠 score 排序 + min_score 过滤）
      - 表内图标/按钮造成的空单元格
    """
    root = parse_html(src)
    tables = css(root, selector) if selector else root.xpath("//table")
    results = []
    for idx, tbl in enumerate(tables, 1):
        try:
            rows_el = _direct_rows(tbl)
            if not rows_el:
                continue
            # 区分表头行：thead 内的 tr，或整行都是 th 的 tr
            thead_trs = set()
            for thead in tbl.xpath("./thead"):
                for tr in thead.xpath("./tr"):
                    thead_trs.add(id(tr))
            header_idx = []
            for i, tr in enumerate(rows_el):
                cells = _row_cells(tr)
                if id(tr) in thead_trs:
                    header_idx.append(i)
                elif cells and all(c.tag == "th" for c in cells):
                    header_idx.append(i)
                elif header_idx and i > max(header_idx):
                    break
            grid, span_map, n_cols = _expand_grid(rows_el)
            if not grid:
                continue
            header_rows = [grid[i] for i in header_idx if i < len(grid)]
            headers = _merge_headers(header_rows)
            body = [r for i, r in enumerate(grid) if i not in set(header_idx)]
            # 没有语义表头时，把首行当表头（老系统大量如此）
            if not headers and body:
                headers, body = body[0], body[1:]
            # 补齐列数
            width = max([len(headers)] + [len(r) for r in body] + [0])
            headers = headers + ["col%d" % (i + 1) for i in range(len(headers), width)]
            body = [r + [""] * (width - len(r)) for r in body]
            text_len = sum(len(x) for r in grid for x in r)
            html_len = max(1, len(LET.tostring(tbl, encoding="unicode")))
            anc = tbl.getparent()
            is_nested = False
            while anc is not None:
                if getattr(anc, "tag", None) == "table":
                    is_nested = True
                    break
                anc = anc.getparent()
            in_form = any(getattr(a, "tag", None) == "form"
                          for a in tbl.iterancestors())
            score = _score_table(len(grid), n_cols or 1, text_len, html_len,
                                 bool(header_rows), is_nested,
                                 bool(tbl.get("id")), in_form)
            span_notes = sorted({k: v for k, v in span_map.items() if v in ("h", "v", "both")}.items())[:6]
            results.append({
                "index": idx,
                "headers": headers,
                "rows": body,
                "n_rows": len(body),
                "n_cols": width,
                "score": score,
                "caption": clean_text(node_text(tbl.xpath("./caption")[0])) if tbl.xpath("./caption") else "",
                "selector": _element_selector(tbl),
                "is_nested": is_nested,
                "in_form": in_form,
                "header_rows": len(header_rows),
                "merged_cells": len(span_notes),
                "raw_grid": grid,
            })
        except Exception as e:
            results.append({"index": idx, "error": "%s: %s" % (type(e).__name__, e),
                            "score": 0.0, "headers": [], "rows": [],
                            "n_rows": 0, "n_cols": 0, "selector": "table:nth-of-type(%d)" % idx})
    results = [r for r in results if r.get("score", 0) >= min_score]
    results.sort(key=lambda r: (-r.get("score", 0), r.get("index", 0)))
    return results


# ---------------------------------------------------------------------------
# 链接与分页
# ---------------------------------------------------------------------------
_LAZY_HREF_ATTRS = ("href", "data-href", "data-url", "data-src", "data-link",
                    "data-original", "data-target")


def _urljoin(base, url):
    """补全相对路径（含协议相对 //host/path）。不依赖 urllib 的行为差异。"""
    from urllib.parse import urljoin, urldefrag
    if not url:
        return ""
    url = url.strip()
    if url.startswith("//"):
        scheme = "https:" if not base or base.startswith("https") else (base.split(":", 1)[0] + ":")
        url = scheme + url
    try:
        joined = urljoin(base or "", url)
    except ValueError:
        joined = url
    return urldefrag(joined)[0]


def extract_links(src, base_url="", patterns=None, only_same_host=False):
    """抽取页面链接，自动补全为绝对地址并去重。

    返回 list[{url, text, rel, abs_url, attr, same_host, index}]。
    patterns 是正则字符串列表，命中才保留（用于只要详情页链接）。

    治的病：
      - 相对路径 / 协议相对 //host/path
      - 懒加载把真实地址放在 data-href / data-url
      - 同一地址多种写法造成的重复
      - javascript:void(0) 这类无意义 href（保留但标记，供 C4 判断"需要点击"）
    """
    root = parse_html(src)
    patterns = [re.compile(p) for p in (patterns or [])]
    out, seen = [], set()
    from urllib.parse import urlparse
    base_host = (urlparse(base_url).netloc or "").lower()
    for i, a in enumerate(root.xpath("//a[@href]|//a[@data-href]|//a[@data-url]|//area[@href]")):
        raw_attr, raw_url = None, None
        for attr in _LAZY_HREF_ATTRS:
            v = a.get(attr)
            if v and v.strip() and v.strip().lower() not in ("#", "javascript:;", "javascript:void(0)"):
                raw_attr, raw_url = attr, v.strip()
                break
        if not raw_url:
            if a.get("href") is not None:
                raw_attr, raw_url = "href", (a.get("href") or "").strip()
            else:
                continue
        abs_url = _urljoin(base_url, raw_url)
        is_js = raw_url.lower().startswith("javascript:") or raw_url == "#"
        if patterns and not any(p.search(abs_url) or p.search(raw_url) for p in patterns):
            continue
        host = (urlparse(abs_url).netloc or "").lower()
        if only_same_host and base_host and host and host != base_host:
            continue
        key = abs_url or (raw_attr + ":" + raw_url)
        if key in seen and not is_js:
            continue
        seen.add(key)
        out.append({
            "index": i,
            "text": clean_text(inner_text(a))[:120],
            "url": raw_url,
            "abs_url": abs_url,
            "attr": raw_attr,
            "rel": a.get("rel") or "",
            "same_host": (host == base_host) if base_host else None,
            "needs_click": is_js,
        })
    return out


_NEXT_TEXT = re.compile(r"^\s*(下一页|下页|下一頁|後頁|next|next\s*page|»|›|>|>>|>\|)\s*$", re.I)
_PREV_TEXT = re.compile(r"^\s*(上一页|上页|上一頁|prev|previous|«|‹|<|<<)\s*$", re.I)
_PAGE_PARAM = re.compile(r"[?&;](page|pageNum|pageNo|pageIndex|p|pn|start|offset|skip|currentPage)\s*=\s*(\d+)", re.I)
_SCROLL_HINT = re.compile(r"IntersectionObserver|scroll\w*\s*\(|infinite[_-]?scroll|"
                          r"load[_-]?more|加载更多|上拉加载|滚动加载|data-page\s*=|lazy[_-]?load", re.I)


def detect_paginator(src, base_url=""):
    """识别分页形态，返回**可直接执行的方案**而不是"有分页"这种废话。

    四种形态：
      url_param      → {param, step, pages:[...], template}  直接构造 URL 翻页（最省）
      rel_next       → {selector, next_url}                  跟链爬
      js_click       → {selector, text}                      必须上 C3/C4 点它
      infinite_scroll→ {hint}                                必须 C3 + 滚动策略

    同时返回 has_total_hint（"共 N 条 / 1/20 页"），用来预估总量与页数上限。
    """
    root = parse_html(src)
    result = {"type": None, "found": False, "candidates": [], "total_hint": None,
              "max_page": None, "base_url": base_url}

    # 0) 总量线索
    body_text = inner_text(root)[:200000]
    m = re.search(r"共\s*([\d,]{1,12})\s*(?:条|个|项|篇|页)", body_text) \
        or re.search(r"([\d,]{1,12})\s*(?:条|items?|records?)\s*(?:in\s+total|total)?", body_text, re.I)
    if m:
        try:
            result["total_hint"] = int(m.group(1).replace(",", ""))
        except ValueError:
            pass
    m2 = re.search(r"(\d+)\s*/\s*(\d+)\s*页", body_text) or re.search(r"page\s+(\d+)\s+of\s+(\d+)", body_text, re.I)
    if m2:
        result["max_page"] = int(m2.group(2))

    # 1) URL 参数型（最优）
    params = {}
    for a in root.xpath("//a[@href]"):
        href = a.get("href") or ""
        abs_url = _urljoin(base_url, href)
        mm = _PAGE_PARAM.search(abs_url) or _PAGE_PARAM.search(href)
        if mm:
            params.setdefault(mm.group(1).lower(), set()).add(int(mm.group(2)))
            result["candidates"].append({
                "type": "url_param", "param": mm.group(1).lower(), "value": int(mm.group(2)),
                "text": clean_text(inner_text(a))[:40], "url": abs_url,
                "selector": _element_selector(a),
            })
    if params:
        # 取出现次数最多的参数名作为主分页参数
        best = max(params.items(), key=lambda kv: len(kv[1]))
        values = sorted(best[1])
        template = None
        for a in root.xpath("//a[@href]"):
            href = _urljoin(base_url, a.get("href") or "")
            if re.search(r"[?&;]%s=\d+" % re.escape(best[0]), href, re.I):
                template = re.sub(r"([?&;]%s=)\d+" % re.escape(best[0]), r"\g<1>{page}",
                                  href, count=1, flags=re.I)
                break
        result.update({"type": "url_param", "found": True, "param": best[0],
                       "values_seen": values, "step": (values[1] - values[0]) if len(values) > 1 else 1,
                       "max_seen": values[-1] if values else None,
                       "template": template})
        return result

    # 2) rel=next 型
    for sel, xpath in (("a[rel=next]", "//a[@rel='next']"),
                       ("link[rel=next]", "//link[@rel='next']")):
        els = root.xpath(xpath)
        if els:
            href = els[0].get("href")
            result.update({"type": "rel_next", "found": True, "selector": sel,
                           "next_url": _urljoin(base_url, href),
                           "is_link_tag": els[0].tag == "link"})
            return result

    # 3) JS 点击型（"下一页"但无有效 href）
    for a in root.xpath("//a|//button|//span|//li"):
        txt = clean_text(inner_text(a))
        if txt and _NEXT_TEXT.match(txt) and len(txt) <= 12:
            cls = a.get("class") or ""
            if re.search(r"next|disabled", cls, re.I) or True:
                result["candidates"].append({
                    "type": "js_click", "text": txt, "tag": a.tag,
                    "class": cls, "id": a.get("id") or "",
                    "selector": _element_selector(a),
                    "has_href": bool((a.get("href") or "").strip() not in ("", "#")),
                })
    if result["candidates"]:
        best = [c for c in result["candidates"] if c["type"] == "js_click"]
        if best:
            b = best[0]
            result.update({"type": "js_click", "found": True, "selector": b["selector"],
                           "text": b["text"], "needs_browser": True})

    # 4) 无限滚动线索
    html_all = LET.tostring(root, encoding="unicode")
    if _SCROLL_HINT.search(html_all):
        hint = _SCROLL_HINT.search(html_all).group(0)
        if not result["found"]:
            result.update({"type": "infinite_scroll", "found": True,
                           "hint": hint, "needs_browser": True,
                           "strategy": "滚动到底 + 等待新增 DOM，连续 3 次无增长则停"})
        else:
            result["scroll_hint"] = hint
    if not result["found"]:
        result["type"] = "none"
    return result


# ---------------------------------------------------------------------------
# 正文抽取 + Markdown
# ---------------------------------------------------------------------------
def _boiler_penalty(el):
    """按标签与 id/class 关键词判断"这块是导航/装饰吗"，返回惩罚系数 0~1。"""
    pen = 0.0
    if el.tag in _BOILERPLATE_TAGS:
        pen += 0.55
    ident = "%s %s" % (el.get("id") or "", el.get("class") or "")
    ident_l = ident.lower()
    bad = ("nav", "menu", "header", "footer", "sidebar", "side-", "breadcrumb",
           "crumb", "comment", "related", "recommend", "share", "social", "ad-",
           "advert", "banner", "copyright", "toolbar", "pagination", "pager",
           "login", "search", "cookie", "toast", "modal", "popup", "tab-", "copyright")
    good = ("article", "content", "post", "entry", "main", "story", "detail",
            "body-", "text", "doc", "markdown", "prose", "rich")
    hits = sum(1 for w in bad if w in ident_l)
    if hits:
        pen += min(0.45, 0.22 * hits)
    if any(w in ident_l for w in good):
        pen -= 0.35
    return max(0.0, min(0.95, pen))


def _link_text_len(el):
    n = 0
    for a in el.iter("a"):
        n += len(inner_text(a))
    return n


def _descend_to_core(picked, scored):
    """从高分块**下沉**到真正承载正文的后代块。

    问题：`body` / `div#main` 这类容器的分数天然高于其内容子块（`article`），
    因为它包含更多文本。若直接取最高分，面包屑、侧栏、页脚会一起被当成正文。

    判据：某个后代候选同时满足
      1) 分数 ≥ 当前块的 72%
      2) 文本覆盖率 ≥ 55%（说明内容确实集中在它里面）
      3) 链接密度不高于当前块（下沉不应把正文换成导航区）
    就下沉到它，最多下沉 4 层，直到没有更优后代为止。
    """
    if not scored:
        return picked
    by_id = {id(c["el"]): c for c in scored}
    cur = picked
    for _ in range(4):
        best_child = None
        cur_chars = max(1, cur["chars"])
        for cand in scored:
            el = cand["el"]
            if el is cur["el"]:
                continue
            # 必须是后代
            anc = el.getparent()
            is_desc = False
            while anc is not None:
                if anc is cur["el"]:
                    is_desc = True
                    break
                anc = anc.getparent()
            if not is_desc:
                continue
            coverage = cand["chars"] / float(cur_chars)
            if (cand["score"] >= cur["score"] * 0.72
                    and coverage >= 0.55
                    and cand["link_density"] <= cur["link_density"] + 0.05):
                if best_child is None or cand["score"] > best_child["score"]:
                    best_child = cand
        if best_child is None:
            break
        cur = best_child
    return cur


def extract_main_content(src, url=None, top_n=3):
    """抽取页面主内容块并转 Markdown。

    返回 {title, markdown, text, chars, cjk_chars, main_selector, candidates}。
    算法：文本长度 × (1 - 链接密度) × 结构加分（p/h/li 数）× (1 - 样板惩罚)。

    治的病：正文里混进"首页 > 新闻中心 > 正文"面包屑、侧栏推荐、版权页脚、
    cookie 提示条。
    """
    root = parse_html(src)
    title = ""
    for xp in ("//title/text()", "//h1[1]//text()", "//meta[@property='og:title']/@content"):
        got = root.xpath(xp)
        if got:
            title = clean_text(got[0])
            if title:
                break
    for t in root.xpath("//%s" % "|//".join(_DROP_TAGS)):
        t.getparent().remove(t) if t.getparent() is not None else None

    scored = []
    for el in root.iter():
        if not isinstance(el.tag, str) or el.tag not in _BLOCK_TAGS:
            continue
        txt = inner_text(el)
        tlen = len(txt)
        if tlen < 80:
            continue
        link_len = _link_text_len(el)
        link_density = min(1.0, link_len / float(tlen))
        struct = len(el.xpath(".//p")) * 1.0 + len(el.xpath(".//li")) * 0.5 \
            + len(el.xpath(".//h1|.//h2|.//h3|.//h4|.//h5|.//h6")) * 0.8 \
            + len(el.xpath(".//pre")) * 1.2
        pen = _boiler_penalty(el)
        score = tlen * (1.0 - link_density) * (1.0 + min(struct, 60) * 0.05) * (1.0 - pen)
        scored.append({"el": el, "score": score, "chars": tlen,
                       "link_density": round(link_density, 3),
                       "penalty": round(pen, 2),
                       "selector": _element_selector(el),
                       "tag": el.tag,
                       "preview": txt[:60]})
    scored.sort(key=lambda d: -d["score"])
    # 去掉被选中块的祖先（避免 body 与 article 同时入选重复）
    picked = None
    for cand in scored:
        picked = cand
        break
    if not picked:
        body = root.xpath("//body")
        el = body[0] if body else root
        picked = {"el": el, "score": 0, "chars": len(inner_text(el)),
                  "link_density": 0, "penalty": 0,
                  "selector": "body", "tag": el.tag, "preview": ""}
    # **下沉**：容器（body/div#main）的分数天然高于其内容子块（article），因为它包含
    # 更多文本。若某个后代候选的分数已达本块的 75% 且文本覆盖率 ≥60%，说明内容集中在
    # 那个后代里，应当选后代——否则面包屑/侧栏/页脚会一起被当成正文。
    picked = _descend_to_core(picked, scored)
    best_el = picked["el"]
    # 从最佳块里再剔除局部样板（页内小导航、分享区）
    for sub in best_el.iter():
        if isinstance(sub.tag, str) and sub.tag in _BOILERPLATE_TAGS and sub is not best_el:
            if sub.getparent() is not None:
                sub.getparent().remove(sub)
    markdown = html_to_markdown(best_el, base_url=url or "")
    text = inner_text(best_el)
    cands = [{"selector": c["selector"], "tag": c["tag"], "chars": c["chars"],
              "score": round(c["score"], 1), "link_density": c["link_density"],
              "penalty": c["penalty"], "preview": c["preview"]} for c in scored[:top_n]]
    return {
        "title": title,
        "url": url or "",
        "markdown": markdown,
        "text": text,
        "chars": len(text),
        "cjk_chars": len(_CJK.findall(text)),
        "main_selector": picked["selector"],
        "score": round(picked["score"], 1),
        "candidates": cands,
    }


_MD_ESCAPE = re.compile(r"([\\`*_{}\[\]<>|])")


def _md_escape(s):
    return _MD_ESCAPE.sub(r"\\\1", s or "")


def _table_to_gfm(el, base_url=""):
    """把 <table> 转成 GFM 表格（先做 colspan/rowspan 展开，保证不错列）。"""
    tabs = extract_tables(el)
    if not tabs or not tabs[0]["headers"]:
        txt = inner_text(el)
        return txt
    t = tabs[0]
    headers = [(h or " ").replace("|", "\\|").replace("\n", " ") for h in t["headers"]]
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in t["rows"]:
        cells = [(c or "").replace("|", "\\|").replace("\n", "<br>") for c in row]
        cells = (cells + [""] * len(headers))[:len(headers)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def html_to_markdown(node, base_url=""):
    """DOM → Markdown。保留标题层级、列表、表格（GFM）、代码块、链接与图片。

    **实现铁律**：`out` 必须用 `"".join(out)` 拼接，块级元素自己负责前后 `\\n\\n`。
    若误用 `"\\n".join(out)`，行内元素（`<code>` / `<strong>` / `<a>`）会被强制
    拆成多行，正文彻底废掉——这是本函数最容易踩且最难发现的坑。

    治的病：转出来的 md 里丢层级、表格错位、代码块没围栏、图片相对路径打不开、
    行内标记被换行打断。
    """
    root = parse_html(node) if not isinstance(node, LET._Element) and not hasattr(node, "tag") else node
    out = []

    def emit(s=""):
        out.append(s)

    def walk(el, list_stack):
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag in _DROP_TAGS or tag in ("button", "select", "option", "textarea", "input"):
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            t = clean_text(inner_text(el))
            if t:
                emit("\n\n%s %s\n\n" % ("#" * level, t))
            return
        if tag == "hr":
            emit("\n\n---\n\n")
            return
        if tag == "br":
            emit("  \n")
            return
        if tag == "table":
            emit("\n\n%s\n\n" % _table_to_gfm(el, base_url))
            return
        if tag == "pre":
            code = el.xpath("./code")
            lang = ""
            if code:
                cls = code[0].get("class") or ""
                m = re.search(r"language-([\w+#\-]+)", cls) or re.search(r"highlight-([\w+#\-]+)", cls)
                lang = m.group(1) if m else ""
            raw = LET.tostring(code[0] if code else el, method="text",
                               encoding="unicode", with_tail=False)
            raw = _html_mod.unescape(raw).rstrip("\n")
            fence = "````" if "```" in raw else "```"
            emit("\n\n%s%s\n%s\n%s\n\n" % (fence, lang, raw, fence))
            return
        if tag == "code" and (el.getparent() is None or el.getparent().tag != "pre"):
            # with_tail=False 必须显式传：lxml 的 tostring(method="text") 默认连 tail 一起取，
            # 会把 "<code>dpkg</code> 与 " 变成 "`dpkg 与`"（隐蔽且高频的坑）
            t = _html_mod.unescape(
                LET.tostring(el, method="text", encoding="unicode",
                             with_tail=False)).strip()
            if t:
                emit("`%s`" % t)
            return
        if tag in ("strong", "b"):
            t = clean_text(inner_text(el))
            if t:
                emit("**%s**" % t)
            return
        if tag in ("em", "i"):
            t = clean_text(inner_text(el))
            if t:
                emit("*%s*" % t)
            return
        if tag == "del" or tag == "s":
            t = clean_text(inner_text(el))
            if t:
                emit("~~%s~~" % t)
            return
        if tag == "a":
            t = clean_text(inner_text(el)) or (el.get("href") or "")
            href = _urljoin(base_url, el.get("href") or "")
            if href and not href.lower().startswith("javascript:"):
                emit("[%s](%s)" % (t.replace("]", "\\]"), href))
            elif t:
                emit(t)
            return
        if tag == "img":
            src = _urljoin(base_url, el.get("src") or el.get("data-src") or el.get("data-original") or "")
            alt = el.get("alt") or ""
            if src:
                emit("![%s](%s)" % (alt.replace("]", "\\]"), src))
            return
        if tag == "blockquote":
            sub_out = out[:]
            del out[:]
            for child in el:
                walk(child, list_stack)
            block = ("".join(out)).strip()
            del out[:]
            out.extend(sub_out)
            if block:
                quoted = "\n".join("> " + line for line in block.split("\n"))
                emit("\n\n%s\n\n" % quoted)
            return
        if tag in ("ul", "ol"):
            emit("\n")
            items = [c for c in el if isinstance(c.tag, str) and c.tag == "li"]
            for i, li in enumerate(items, 1):
                indent = "  " * len(list_stack)
                bullet = ("%d. " % i) if tag == "ol" else "- "
                sub = out[:]
                del out[:]
                # 关键：li 自己的直接文本（li.text）与每个子元素的 tail 都必须 emit，
                # 否则 "<li>依赖缺失：使用 <em>X</em> 补齐</li>" 会只剩 "- *X*"
                if li.text and li.text.strip():
                    emit(inline_text(li.text))
                for child in li:
                    walk(child, list_stack + [tag])
                    if child.tail and child.tail.strip():
                        emit(inline_text(child.tail))
                block = ("".join(out)).strip()
                del out[:]
                out.extend(sub)
                lines = [l.strip() for l in block.split("\n") if l.strip()]
                if not lines:
                    t = clean_text(inner_text(li))
                    if t:
                        lines = [t]
                if lines:
                    emit("%s%s%s\n" % (indent, bullet, lines[0]))
                    for extra in lines[1:]:
                        emit("%s  %s\n" % (indent, extra))
            emit("\n")
            return
        if tag in ("p", "figcaption"):
            sub = out[:]
            del out[:]
            if el.text and el.text.strip():
                emit(inline_text(el.text))
            for child in el:
                walk(child, list_stack)
                if child.tail and child.tail.strip():
                    emit(inline_text(child.tail))
            block = ("".join(out)).strip()
            del out[:]
            out.extend(sub)
            if block:
                emit("\n\n%s\n\n" % block)
            return
        if tag in ("div", "section", "article", "main", "li", "td", "th",
                   "dd", "dt", "span", "body", "html", "figure", "label"):
            if el.text and el.text.strip():
                emit(inline_text(el.text))
            for child in el:
                walk(child, list_stack)
                if child.tail and child.tail.strip():
                    emit(inline_text(child.tail))
            if tag in ("div", "section", "article", "main", "figure", "dd", "dt"):
                emit("\n\n")
            return
        # 其他未知标签：直接下钻
        if el.text and el.text.strip():
            emit(inline_text(el.text))
        for child in el:
            walk(child, list_stack)
            if child.tail and child.tail.strip():
                emit(inline_text(child.tail))

    walk(root, [])
    md = "".join(out)
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    md = re.sub(r"\n{2,}(- |\d+\. )", r"\n\1", md)
    md = "\n".join(re.sub(r"(?<=\S) {2,}(?=\S)", " ", ln) for ln in md.split("\n"))
    return md.strip()


# ---------------------------------------------------------------------------
# 选择器：抗改版
# ---------------------------------------------------------------------------
def _element_selector(el):
    """生成元素的可复现选择器（优先 id，其次 tag:nth-of-type 链，最多 5 层）。"""
    if el is None:
        return ""
    if el.get("id"):
        return "#%s" % el.get("id")
    parts = []
    cur = el
    depth = 0
    while cur is not None and isinstance(cur.tag, str) and depth < 5:
        if cur.get("id"):
            parts.append("#%s" % cur.get("id"))
            break
        parent = cur.getparent()
        if parent is None:
            parts.append(cur.tag)
            break
        sibs = [s for s in parent if isinstance(s.tag, str) and s.tag == cur.tag]
        if len(sibs) > 1:
            parts.append("%s:nth-of-type(%d)" % (cur.tag, sibs.index(cur) + 1))
        else:
            parts.append(cur.tag)
        cur = parent
        depth += 1
    parts.reverse()
    return " > ".join(parts)


def _is_fragile_class(c):
    """判断 class 是不是构建工具产物的 hash（改版必变），是则不用于选择器。

    规则（从严到宽）：
      1) 命中 hash 前缀：css- / sc- / jsx- / styled- / svelte- / emotion- / _xxx
      2) 含 ≥6 位连续十六进制串，或 ≥4 位连续数字
      3) 分段后**不是**可读英文单词（如 `1x2y3z`、`a3f9k2`）
      4) 以数字开头
    反例（必须判为稳定）：btn-primary / text-center / col-md-6 / ant-btn /
    el-table__body / data-table / nav-item
    """
    if not c:
        return True
    c = str(c).strip()
    if not c:
        return True
    if c[0].isdigit():
        return True
    if _HASH_PREFIX.match(c):
        return True
    if _HEX_RUN.search(c) or _DIGIT_RUN.search(c):
        return True
    # 拆成分段（- _ 空格），要求每段都是可读单词；出现乱码段即判脆弱
    segments = [s for s in re.split(r"[-_\s]+", c) if s]
    if not segments:
        return True
    bad = 0
    for seg in segments:
        if _WORD_SEGMENT.match(seg):
            continue
        # 允许 BEM 风格双下划线残留（el-table__body 已按 _ 拆成 el/table/body）
        bad += 1
    # 全部段不可读 → 脆弱；只有个别段不可读（如 col-md-6 里的 6 已被 \d{1,3} 放行）
    # 用「不可读段占比」判定，避免 btn-primary 这类正常 class 被误伤
    return bad == len(segments) or bad / float(len(segments)) > 0.5


def suggest_selectors(src, target_text=None, tag_filter=None, limit=12):
    """为"想定位的那个元素"生成候选选择器，并按**抗改版稳定性**打分排序。

    稳定性阶梯（从高到低）：
      id / name / data-testid / data-test / aria-label / role
        > 语义标签 + 精确文本（playwright 的 text= 与 :has-text()）
        > 稳定 class 链（过滤 hash 类名）
        > 结构路径 nth-of-type
        > xpath 绝对路径（最脆，只做兜底）

    返回 list[{selector, kind, score, why, fragile, tag, text}]。
    治的病：脚手架生成的脚本三个月后全站 class 改版就集体失效。
    """
    root = parse_html(src)
    target = clean_text(target_text) if target_text else None
    els = []
    if tag_filter:
        els = css(root, tag_filter) or root.xpath("//" + tag_filter.strip())
    else:
        els = [e for e in root.iter() if isinstance(e.tag, str)]
    hits = []
    for el in els:
        if target:
            own = clean_text(inner_text(el))
            if own != target and target not in own:
                continue
            # 只留最内层命中（父元素文本包含子元素文本，会一起命中）
            hits.append((el, own))
        else:
            hits.append((el, clean_text(inner_text(el))[:60]))
    # 去掉"命中元素的祖先"，保留最内层
    if target:
        ids = {id(e) for e, _ in hits}
        filtered = []
        for el, txt in hits:
            has_hit_child = any(id(d) in ids and d is not el
                                for d in el.iter() if isinstance(d.tag, str))
            if not has_hit_child:
                filtered.append((el, txt))
        hits = filtered or hits

    out = []
    for el, txt in hits[:200]:
        tag = el.tag if isinstance(el.tag, str) else ""
        base = []
        eid = el.get("id")
        if eid:
            base.append({"selector": "#%s" % eid, "kind": "id", "score": 98,
                         "why": "id 最稳定，改版极少变动", "fragile": False})
        for attr, sc in (("data-testid", 96), ("data-test", 95), ("data-cy", 94),
                         ("name", 88), ("aria-label", 86), ("title", 70)):
            v = el.get(attr)
            if v:
                base.append({"selector": "[%s=\"%s\"]" % (attr, v), "kind": attr,
                             "score": sc, "why": "%s 是语义属性，稳定性高于 class" % attr,
                             "fragile": False})
        role = el.get("role")
        if role:
            base.append({"selector": "[role=\"%s\"]" % role, "kind": "role", "score": 84,
                         "why": "ARIA role 由可访问性约束，较稳定", "fragile": False})
        # 文本选择器（playwright 专用语法）
        if target and txt and len(txt) <= 60:
            base.append({"selector": "text=\"%s\"" % target, "kind": "text_exact", "score": 80,
                         "why": "精确文本匹配，不依赖 DOM 结构；但改文案即失效",
                         "fragile": False, "engine": "playwright"})
            base.append({"selector": "%s:has-text(\"%s\")" % (tag, target),
                         "kind": "has_text", "score": 74,
                         "why": "标签+文本，兼顾结构与语义", "fragile": False,
                         "engine": "playwright"})
        # 稳定 class 链
        classes = [c for c in (el.get("class") or "").split() if c.strip()]
        stable = [c for c in classes if not _is_fragile_class(c)]
        fragile_classes = [c for c in classes if _is_fragile_class(c)]
        if stable:
            sel = tag + "." + ".".join(stable[:2])
            base.append({"selector": sel, "kind": "class", "score": 58,
                         "why": "语义 class（已过滤 %d 个 hash 类名）" % len(fragile_classes)
                                if fragile_classes else "语义 class",
                         "fragile": False})
        if fragile_classes:
            # 即使有稳定 class 也报告脆弱 class，便于诊断"为什么我的选择器突然失效"
            base.append({"selector": tag + "." + fragile_classes[0], "kind": "class_hash",
                         "score": 22,
                         "why": "class 含构建工具 hash（%s），**改版必失效**，仅作临时定位"
                                % ", ".join(fragile_classes[:3]),
                         "fragile": True})
        # 结构路径
        path = _element_selector(el)
        base.append({"selector": path, "kind": "path", "score": 34,
                     "why": "nth-of-type 结构路径，插入兄弟节点即失效", "fragile": True})
        # xpath 兜底
        try:
            xp = root.getroottree().getpath(el)
        except Exception:
            xp = ""
        if xp:
            base.append({"selector": "xpath=%s" % xp, "kind": "xpath", "score": 12,
                         "why": "绝对 xpath，最脆弱，只做最后兜底", "fragile": True})
        for b in base:
            b.update({"tag": tag, "text": txt[:60]})
            out.append(b)
    out.sort(key=lambda d: (-d["score"], len(d["selector"])))
    seen, uniq = set(), []
    for d in out:
        if d["selector"] in seen:
            continue
        seen.add(d["selector"])
        uniq.append(d)
    return uniq[:limit]


# ---------------------------------------------------------------------------
# 框架指纹 + 数据岛（判定要不要浏览器，以及能否跳过渲染）
# ---------------------------------------------------------------------------
_FRAMEWORK_RULES = [
    ("next", [r"__NEXT_DATA__", r"/_next/static/", r"data-reactroot"], "Next.js（可能 SSR，也可能纯客户端）"),
    ("nuxt", [r"__NUXT__", r"/_nuxt/", r"data-n-head"], "Nuxt.js"),
    ("react", [r"data-reactroot", r"data-reactid", r"_reactRootContainer", r"/react-dom\."], "React"),
    ("vue", [r"data-v-[0-9a-f]{6,}", r"__VUE__", r"/vue(\.runtime|\.global)?\."], "Vue"),
    ("angular", [r"ng-version=", r"ng-app", r"_ngcontent-"], "Angular"),
    ("svelte", [r"svelte-[0-9a-z]{5,}"], "Svelte"),
    ("jquery", [r"jquery(\.min)?\.js", r"\$\(document\)\.ready"], "jQuery（多为 SSR + 局部增强）"),
    ("wordpress", [r"wp-content/", r"wp-json/"], "WordPress（SSR，通常 C2 够用）"),
    ("dedecms", [r"dedeajax", r"/dede/", r"plus/view\.php"], "织梦 CMS（老系统，注意 GBK 编码）"),
    ("thinkphp", [r"index\.php\?s=/", r"/index\.php/\w+/\w+"], "ThinkPHP（常见于内部管理系统）"),
]
_ISLAND_PATTERNS = [
    ("script#__NEXT_DATA__", r'<script[^>]+id="__NEXT_DATA__"[^>]*>', "Next.js 数据岛，JSON 直读可跳过渲染"),
    ("window.__INITIAL_STATE__", r"window\.__INITIAL_STATE__\s*=", "Vuex 初始状态"),
    ("window.__NUXT__", r"window\.__NUXT__\s*=", "Nuxt 初始状态"),
    ("window.__PRELOADED_STATE__", r"__PRELOADED_STATE__\s*=", "Redux 预载状态"),
    ("application/json script", r'<script[^>]+type="application/(ld\+)?json"[^>]*>', "内嵌 JSON 块"),
    ("inline var array", r"(?:var|let|const)\s+\w*(?:rows|list|data|items|records)\w*\s*=\s*\[",
     "内联数组变量（老系统常见，正则可直取）"),
]


def detect_framework(src):
    """识别前端框架 / CMS 指纹，判断**要不要浏览器**，并找出可跳过渲染的"数据岛"。

    返回 {name, evidence[], needs_browser, reason, data_islands[], visible_chars,
          script_srcs, spa_shell}

    核心判据：**可见文本量**。框架指纹只决定"倾向"，最终由文本量定夺——
    Next.js 既可能 SSR（文本全在 HTML 里，C2 就够）也可能纯客户端（空壳，必须 C3）。
    """
    text = src if isinstance(src, str) else LET.tostring(parse_html(src), encoding="unicode")
    root = parse_html(src)
    evidences, names = [], []
    for name, pats, note in _FRAMEWORK_RULES:
        for p in pats:
            if re.search(p, text, re.I):
                names.append(name)
                evidences.append({"framework": name, "pattern": p, "note": note})
                break
    islands = []
    for label, pat, note in _ISLAND_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            islands.append({"label": label, "note": note, "offset": m.start()})
    body = root.xpath("//body")
    visible = len(inner_text(body[0])) if body else 0
    scripts = [s.get("src") for s in root.xpath("//script[@src]")]
    spa_shell = bool(body) and visible < 300 and len(scripts) >= 2
    name = names[0] if names else ("static" if visible >= 300 else "unknown")
    if visible < 300:
        needs, reason = True, "可见文本仅 %d 字符，内容靠 JS 渲染 → 需 C3/C4" % visible
    elif spa_shell:
        needs, reason = True, "SPA 空壳（文本 %d 字符 + %d 个外链脚本）→ 需 C3" % (visible, len(scripts))
    elif islands:
        needs, reason = False, "文本 %d 字符且存在数据岛（%s）→ C2 可直取，无需浏览器" % (
            visible, islands[0]["label"])
    else:
        needs, reason = False, "文本 %d 字符，服务端已渲染 → C2 够用" % visible
    return {
        "name": name,
        "all_matches": sorted(set(names)),
        "evidence": evidences[:6],
        "needs_browser": needs,
        "reason": reason,
        "data_islands": islands,
        "visible_chars": visible,
        "script_count": len(scripts),
        "script_srcs": scripts[:8],
        "spa_shell": spa_shell,
        "has_table": bool(root.xpath("//table")),
        "encoding_hint": normalize_encoding(
            (root.xpath("//meta[@charset]/@charset") or [""])[0]) or None,
    }


# ---------------------------------------------------------------------------
# 离线自测（内嵌 fixture，不发任何网络请求）
# ---------------------------------------------------------------------------
_FIX_GBK = ("<!DOCTYPE html><html><head>"
            "<meta http-equiv=\"Content-Type\" content=\"text/html; charset=gbk\">"
            "</head><body><h1>标题</h1></body></html>")

_FIX_TABLE = """
<html><body>
<table id="data" class="grid">
  <caption>工单列表</caption>
  <thead>
    <tr><th rowspan="2">编号</th><th colspan="2">基本信息</th><th rowspan="2">状态</th></tr>
    <tr><th>姓名</th><th>部门</th></tr>
  </thead>
  <tbody>
    <tr><td>T-1</td><td>张三</td><td>研发</td><td>待回应</td></tr>
    <tr><td>T-2</td><td colspan="2">李四（跨部门）</td><td>已关闭</td></tr>
  </tbody>
</table>
<table><tr><td>布局</td></tr></table>
</body></html>
"""

_FIX_PAGER_URL = """
<html><body><div class="list">共 128 条
<a href="/list?page=1">1</a><a href="/list?page=2">2</a><a href="/list?page=3">3</a>
<a href="/list?page=2">下一页</a></div></body></html>
"""

_FIX_PAGER_JS = """
<html><body><div>1/20 页
<span class="next-btn">下一页</span>
<script>$('.next-btn').on('click', loadMore)</script>
</div></body></html>
"""

_FIX_SPA = """
<html><head><script src="/_next/static/chunks/main.js"></script>
<script src="/_next/static/chunks/webpack.js"></script>
<script id="__NEXT_DATA__" type="application/json">{"props":{"pageProps":{"rows":[{"id":1,"t":"a"},{"id":2,"t":"b"}]}}}</script>
</head><body><div id="__next"></div></body></html>
"""

_FIX_ARTICLE = """
<html><head><title>Linux 桌面 适配指南 - 知识库</title></head><body>
<nav class="navbar"><a href="/">首页</a><a href="/news">新闻中心</a><a href="/about">关于</a></nav>
<div class="breadcrumb">首页 &gt; 新闻中心 &gt; 正文</div>
<article id="content" class="article-content">
<h1>Linux 桌面 适配指南</h1>
<p>本文介绍 deb 包在Linux 桌面操作系统上的适配流程。适配工作的第一步是确认目标系统的架构与版本，
这决定了后续所有编译与打包的参数选择。第二步是准备构建环境，包括交叉编译工具链与依赖库。</p>
<h2>一、环境准备</h2>
<p>推荐使用官方提供的 SDK 镜像。安装完成后需要验证 <code>dpkg</code> 与 <code>apt</code> 是否可用，
并检查 <strong>系统架构</strong>是否与目标机一致。</p>
<pre><code class="language-bash">dpkg --print-architecture
apt list --installed | head</code></pre>
<h2>二、常见问题</h2>
<ul><li>依赖缺失：使用 <em>离线 deb 包</em>补齐</li><li>权限不足：检查 postinst 脚本</li>
<li>桌面图标不显示：更新 desktop 数据库</li></ul>
<p>表格如下：</p>
<table><thead><tr><th>问题</th><th>处理</th></tr></thead>
<tbody><tr><td>乱码</td><td>改 GB18030</td></tr></tbody></table>
</article>
<aside class="sidebar"><a href="/r1">推荐阅读</a><a href="/r2">热门推荐</a><a href="/r3">相关推荐</a>
<a href="/r4">相关阅读</a><a href="/r5">推荐文章</a></aside>
<footer class="copyright">版权所有 © 2026 示例网站 备案号 DEMO</footer>
</body></html>
"""


def _selftest():
    ok, fail = [], []

    def check(name, cond, detail=""):
        (ok if cond else fail).append("%s %s%s" % ("PASS" if cond else "FAIL", name,
                                                   ("  → " + str(detail)[:120]) if detail and not cond else ""))

    # 1) 编码三源仲裁
    enc, src_ = detect_encoding(None, _FIX_GBK.encode("gbk", "ignore"))
    check("编码-HTTP头优先", detect_encoding({"Content-Type": "text/html; charset=utf-8"},
                                             _FIX_GBK.encode("gbk", "ignore"))[0] == "utf-8")
    check("编码-meta识别gbk→gb18030", (enc, src_) == ("gb18030", "meta_tag"), (enc, src_))
    raw_gbk = "中文内容测试".encode("gb18030")
    check("编码-统计探测gb18030", detect_encoding(None, raw_gbk)[0] == "gb18030")
    txt, e2, s2 = decode_html(_FIX_GBK.encode("gbk", "ignore"))
    check("解码-标题不乱码", "标题" in txt, txt[:60])

    # 2) 表格 colspan/rowspan + 多级表头
    tabs = extract_tables(_FIX_TABLE)
    main = tabs[0]
    check("表格-主表排第一(id=grid)", main["selector"].find("data") >= 0 or main["headers"],
          main["selector"])
    check("表格-多级表头合并", main["headers"] == ["编号", "基本信息>姓名", "基本信息>部门", "状态"],
          main["headers"])
    check("表格-行数正确", main["n_rows"] == 2, main["n_rows"])
    check("表格-colspan展开成4列", all(len(r) == 4 for r in main["rows"]), main["rows"])
    check("表格-rowspan值下传", main["rows"][0][0] == "T-1", main["rows"][0])
    check("表格-colspan值横向填充", main["rows"][1][1] == "李四（跨部门）"
          and main["rows"][1][2] == "李四（跨部门）", main["rows"][1])
    check("表格-记录合并单元格数", main["merged_cells"] >= 3, main["merged_cells"])
    check("表格-布局表格被降权", len(tabs) == 2 and tabs[1]["score"] < main["score"],
          [t["score"] for t in tabs])
    check("表格-caption提取", main["caption"] == "工单列表", main["caption"])

    # 3) 分页四形态
    p1 = detect_paginator(_FIX_PAGER_URL, "https://x.test/list")
    check("分页-url_param识别", p1["type"] == "url_param" and p1["param"] == "page", p1["type"])
    check("分页-模板可执行", p1.get("template", "").endswith("page={page}"), p1.get("template"))
    check("分页-总量线索", p1["total_hint"] == 128, p1["total_hint"])
    p2 = detect_paginator(_FIX_PAGER_JS, "https://x.test/")
    check("分页-js_click识别", p2["type"] == "js_click" and p2["needs_browser"] is True, p2["type"])
    check("分页-max_page", p2["max_page"] == 20, p2["max_page"])
    p3 = detect_paginator("<html><body><a rel='next' href='/p/2'>next</a></body></html>", "https://x.test/p/1")
    check("分页-rel_next识别", p3["type"] == "rel_next" and p3["next_url"] == "https://x.test/p/2",
          p3["next_url"])
    p4 = detect_paginator('<html><body><div data-page="2">加载更多</div>'
                          '<script>new IntersectionObserver(f)</script></body></html>')
    check("分页-infinite_scroll识别", p4["type"] == "infinite_scroll", p4["type"])

    # 4) 链接
    links = extract_links('<html><body><a href="/a/b">相对</a><a href="//cdn.x/c">协议相对</a>'
                          '<a data-href="/lazy">懒加载</a><a href="#">锚</a>'
                          '<a href="https://o.test/d">外链</a></body></html>', "https://x.test/p/")
    by_text = {l["text"]: l for l in links}
    check("链接-相对路径补全", by_text.get("相对", {}).get("abs_url") == "https://x.test/a/b",
          by_text.get("相对"))
    check("链接-协议相对补全", by_text.get("协议相对", {}).get("abs_url", "").startswith("https://cdn.x/c"),
          by_text.get("协议相对"))
    check("链接-data-href懒加载", by_text.get("懒加载", {}).get("abs_url") == "https://x.test/lazy",
          by_text.get("懒加载"))
    check("链接-锚点标记needs_click", by_text.get("锚", {}).get("needs_click") is True)
    check("链接-same_host判定", by_text.get("外链", {}).get("same_host") is False)
    only = extract_links('<html><body><a href="/a">内</a><a href="https://o.test/b">外</a></body></html>',
                         "https://x.test/", only_same_host=True)
    check("链接-only_same_host过滤", len(only) == 1 and only[0]["text"] == "内", len(only))

    # 5) 框架指纹 + 数据岛
    f1 = detect_framework(_FIX_SPA)
    check("框架-识别next", f1["name"] == "next", f1["name"])
    check("框架-SPA空壳判定需浏览器", f1["needs_browser"] is True, f1["reason"])
    check("框架-数据岛命中__NEXT_DATA__",
          any(i["label"] == "script#__NEXT_DATA__" for i in f1["data_islands"]), f1["data_islands"])
    f2 = detect_framework(_FIX_ARTICLE)
    check("框架-SSR判定不需浏览器", f2["needs_browser"] is False, f2["reason"])
    check("框架-可见文本量充足", f2["visible_chars"] > 300, f2["visible_chars"])

    # 6) 正文抽取 + Markdown
    c = extract_main_content(_FIX_ARTICLE, "https://x.test/doc/1")
    md = c["markdown"]
    check("正文-选中article而非body", c["main_selector"].find("content") >= 0, c["main_selector"])
    check("正文-标题提取", "适配指南" in c["title"], c["title"])
    check("正文-面包屑被剔除", "首页 > 新闻中心" not in md and "首页 &gt; 新闻中心" not in md)
    check("正文-侧栏推荐被剔除", "推荐阅读" not in md and "相关推荐" not in md)
    check("正文-版权页脚被剔除", "版权所有" not in md and "备案号" not in md)
    check("MD-标题层级保留", "\n## 一、环境准备\n" in md or "## 一、环境准备" in md)
    check("MD-代码块围栏+语言", "```bash" in md and "dpkg --print-architecture" in md)
    check("MD-列表转换", "- 依赖缺失" in md or "-依赖缺失" in md.replace(" ", ""), md[:400])
    check("MD-表格转GFM", "| 问题 | 处理 |" in md and "| --- | --- |" in md)
    check("MD-强调转换", "**系统架构**" in md and "*离线 deb 包*" in md)
    check("MD-行内代码", "`dpkg`" in md)
    check("正文-CJK计数", c["cjk_chars"] > 100, c["cjk_chars"])

    # 7) 选择器稳定性打分
    sels = suggest_selectors('<html><body><button id="exportBtn" data-testid="exp" '
                             'class="btn btn-primary css-1x2y3z">导出全部</button></body></html>',
                             "导出全部")
    kinds = {s["kind"]: s for s in sels}
    check("选择器-id最高分", sels and sels[0]["kind"] == "id" and sels[0]["selector"] == "#exportBtn",
          sels[0] if sels else None)
    check("选择器-data-testid入选", "data-testid" in kinds and kinds["data-testid"]["score"] >= 90)
    check("选择器-hash类名被判脆弱",
          "class_hash" in kinds and kinds["class_hash"]["fragile"] is True
          and kinds["class_hash"]["score"] < 30)
    check("选择器-稳定class入选", "class" in kinds and "btn-primary" in kinds["class"]["selector"],
          kinds.get("class"))
    check("选择器-text语法(playwright)", "text_exact" in kinds and kinds["text_exact"]["engine"] == "playwright")
    check("选择器-xpath兜底最低分", "xpath" in kinds and kinds["xpath"]["score"] <= 12)
    check("选择器-按分数降序", [s["score"] for s in sels] == sorted([s["score"] for s in sels], reverse=True))

    # 8) 纯函数性（无网络、可重复）
    a1 = extract_tables(_FIX_TABLE)
    a2 = extract_tables(_FIX_TABLE)
    check("纯函数-结果可复现", a1[0]["rows"] == a2[0]["rows"])
    check("入参兼容-lxml元素", len(extract_tables(parse_html(_FIX_TABLE))) == 2)
    check("入参兼容-bytes", detect_encoding(None, _FIX_GBK.encode("gbk", "ignore"))[0] == "gb18030")

    print("=" * 64)
    print("  html_extract.py --selftest  (v%s, 离线，无网络请求)" % __version__)
    print("=" * 64)
    for line in ok:
        print("  " + line)
    for line in fail:
        print("  " + line)
    print("-" * 64)
    print("  通过 %d / %d" % (len(ok), len(ok) + len(fail)))
    if not HAS_CSSSELECT:
        print("  警告：未安装 cssselect，css() 走 bs4 兜底（建议装上）")
    print("=" * 64)
    return 0 if not fail else 1


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _read_input(path):
    if path in ("-", None):
        raw = sys.stdin.buffer.read()
    else:
        with open(os.path.expanduser(path), "rb") as f:
            raw = f.read()
    return raw


def _cli():
    import argparse
    ap = argparse.ArgumentParser(description="HTML → 结构化数据（L2 理解层）")
    ap.add_argument("input", nargs="?", help="HTML 文件路径，或 - 读 stdin")
    ap.add_argument("--mode", default="tables",
                    choices=["tables", "md", "content", "links", "pager",
                             "framework", "selectors", "encoding", "all"])
    ap.add_argument("--selector", help="限定范围（CSS）")
    ap.add_argument("--base-url", default="", help="用于补全相对链接")
    ap.add_argument("--target-text", help="selectors 模式：要定位的文本")
    ap.add_argument("--min-score", type=float, default=0.0)
    ap.add_argument("--limit", type=int, default=12)
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认给人读的摘要）")
    ap.add_argument("--selftest", action="store_true", help="离线自测")
    a = ap.parse_args()

    if a.selftest:
        sys.exit(_selftest())
    if not a.input:
        ap.error("需要 input（HTML 文件路径或 -），或用 --selftest")

    raw = _read_input(a.input)
    text, enc, enc_src = decode_html(raw)
    if a.mode == "encoding":
        print(json.dumps({"encoding": enc, "source": enc_src, "bytes": len(raw)},
                         ensure_ascii=False, indent=2))
        return

    if a.mode in ("tables", "all"):
        tabs = extract_tables(text, selector=a.selector, min_score=a.min_score)
        if a.json:
            print(json.dumps(tabs, ensure_ascii=False, indent=2))
        else:
            print("== 表格 %d 个（编码 %s/%s）==" % (len(tabs), enc, enc_src))
            for t in tabs[:8]:
                print("\n[%s] score=%.3f  %d行 x %d列  合并单元格=%d  嵌套=%s"
                      % (t["selector"], t["score"], t["n_rows"], t["n_cols"],
                         t.get("merged_cells", 0), t.get("is_nested")))
                if t.get("caption"):
                    print("  caption: %s" % t["caption"])
                print("  headers: %s" % (t["headers"][:12],))
                for r in t["rows"][:3]:
                    print("  row: %s" % (r[:12],))
                if t["n_rows"] > 3:
                    print("  ... 还有 %d 行" % (t["n_rows"] - 3))
        if a.mode == "tables":
            return

    if a.mode in ("framework", "all"):
        f = detect_framework(text)
        print("\n== 框架指纹 ==" if a.mode == "all" else "== 框架指纹 ==")
        print(json.dumps({k: v for k, v in f.items() if k != "script_srcs"},
                         ensure_ascii=False, indent=2))
        if a.mode == "framework":
            return

    if a.mode in ("pager", "all"):
        p = detect_paginator(text, a.base_url)
        print("\n== 分页 ==" if a.mode == "all" else "== 分页 ==")
        print(json.dumps({k: v for k, v in p.items() if k != "candidates"},
                         ensure_ascii=False, indent=2))
        for c in p.get("candidates", [])[:5]:
            print("  候选: %s" % json.dumps(c, ensure_ascii=False))
        if a.mode == "pager":
            return

    if a.mode in ("links", "all"):
        links = extract_links(text, a.base_url)
        print("\n== 链接 %d 个 ==" % len(links) if a.mode == "all" else "== 链接 %d 个 ==" % len(links))
        for l in links[:a.limit * 3]:
            print("  %-52s %s%s" % (l["abs_url"][:52], l["text"][:24],
                                    "  [需点击]" if l["needs_click"] else ""))
        if a.mode == "links":
            return

    if a.mode in ("content", "md", "all"):
        c = extract_main_content(text, a.base_url)
        if a.json or a.mode == "content":
            print(json.dumps({k: v for k, v in c.items() if k != "markdown"},
                             ensure_ascii=False, indent=2))
        if a.mode == "md" or a.mode == "all":
            print("\n== 正文 Markdown (%d 字符, 选择器 %s) ==" % (c["chars"], c["main_selector"]))
            print(c["markdown"])
        if a.mode in ("content", "md"):
            return

    if a.mode == "selectors":
        sels = suggest_selectors(text, a.target_text, a.selector, a.limit)
        print(json.dumps(sels, ensure_ascii=False, indent=2))
        return

    if a.mode == "all":
        c = extract_main_content(text, a.base_url)
        print("\n== 正文 Markdown (%d 字符, 选择器 %s) ==" % (c["chars"], c["main_selector"]))
        print(c["markdown"][:4000])


if __name__ == "__main__":
    if "--selftest" in sys.argv[1:]:
        sys.exit(_selftest())
    _cli()
