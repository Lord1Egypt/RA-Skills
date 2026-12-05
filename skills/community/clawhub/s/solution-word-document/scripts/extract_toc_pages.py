#!/usr/bin/env python3
"""
从渲染出的 PDF 中提取书签对应的正文页码，输出 {书签ID: 页码} 映射。

配合 create_it_solution.js 的两阶段生成流程使用：
  阶段一：createItSolution() 生成带书签的 docx（此时目录页码为 PAGEREF 域）
  阶段二：本脚本读取 docx 对应的 PDF，按标题/题注文本定位其所在正文页码
  阶段三：把映射写回 content 结构的 page 字段，重新生成 docx，目录即为静态页码

用法：
  python3 extract_toc_pages.py <文档.pdf> [--docx <文档.docx>]

  --docx 可选；提供后从 docx 中读取书签与其锚定文本，定位更精确；
  不提供时退化为按标题文本在 PDF 中搜索匹配。

输出：
  JSON 对象，形如 {"bm_ch_0": 1, "bm_sec_0_0": 1, "bm_tab_1": 2}
  写到 stdout，同时在同目录写入 <pdf名>.pages.json

依赖：
  pypdf（pip install pypdf）
  PDF 需由 LibreOffice headless 从 docx 转换得到
"""

import argparse
import json
import os
import re
import sys
import zipfile

# 正文页脚形如「第 1 页 / 共  页」；不同渲染器空格数量可能不同
BODY_PAGE_PATTERN = re.compile(r"第\s*1\s*页\s*/\s*共")


def extract_bookmarks_from_docx(docx_path):
    """从 docx 的 document.xml 中提取 {书签名: 锚定文本}。

    书签以 <w:bookmarkStart w:name="..."> 出现，紧随其后的文本即为标题/题注内容。
    """
    try:
        with zipfile.ZipFile(docx_path) as zf:
            xml = zf.read("word/document.xml").decode("utf-8")
    except (OSError, KeyError) as exc:
        print(f"[warn] 读取 docx 失败：{exc}", file=sys.stderr)
        return {}

    bookmarks = {}
    # 逐个 bookmarkStart 标签切分，取出标签到下一个标签之间的文本
    for match in re.finditer(
        r'<w:bookmarkStart[^>]*w:name="([^"]+)"[^>]*/?>', xml
    ):
        name = match.group(1)
        tail = xml[match.end(): match.end() + 3000]
        text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", tail))
        text = re.sub(r"\s+", " ", text).strip()
        if name and text:
            bookmarks[name] = text
    return bookmarks


def normalize(text):
    """归一化文本用于匹配：去除空白与全角/半角差异。"""
    if not text:
        return ""
    text = text.replace("　", " ")
    text = re.sub(r"\s+", "", text)
    # 统一标点宽度
    for src, dst in (("：", ":"), ("（", "("), ("）", ")"), ("，", ","),
                     ("。", "."), ("；", ";")):
        text = text.replace(src, dst)
    return text


def page_texts(pdf_path):
    """返回 PDF 每一页的原始文本列表。"""
    try:
        from pypdf import PdfReader
    except ImportError:
        print("[error] 缺少依赖 pypdf，请执行：pip install pypdf", file=sys.stderr)
        sys.exit(2)

    reader = PdfReader(pdf_path)
    return [(page.extract_text() or "") for page in reader.pages]


def find_body_start(pages):
    """定位正文起始页索引（0 基）。

    正文页脚出现「第1页 / 共」的那一页即正文首页；封面与目录不编页码。
    找不到时返回 0（退化为整本文档页序）。
    """
    for idx, text in enumerate(pages):
        if BODY_PAGE_PATTERN.search(text):
            return idx
    return 0


def locate_bookmarks(pages, body_start, bookmarks):
    """为每个书签定位正文页码（1 基）。"""
    norm_pages = [normalize(t) for t in pages]
    # 正文页候选：正文起始页及其之后
    candidates = list(range(body_start, len(pages)))
    result = {}

    for name, raw_text in bookmarks.items():
        needle = normalize(raw_text)
        if not needle:
            continue
        hit = None
        for idx in candidates:
            if needle in norm_pages[idx]:
                hit = idx
                break
        if hit is None:
            # 退化：取标题中最长的非空片段（部分渲染会插入不可见字符）
            parts = [p for p in re.split(r"[\s　]+", raw_text) if len(p) >= 2]
            for part in sorted(parts, key=len, reverse=True):
                npart = normalize(part)
                if not npart:
                    continue
                for idx in candidates:
                    if npart in norm_pages[idx]:
                        hit = idx
                        break
                if hit is not None:
                    break
        if hit is not None:
            result[name] = hit - body_start + 1
    return result


def main():
    parser = argparse.ArgumentParser(
        description="从 PDF 中提取书签对应的正文页码映射")
    parser.add_argument("pdf", help="由 docx 转换得到的 PDF 路径")
    parser.add_argument(
        "--docx", help="可选，配套的 docx 路径，用于读取书签锚定文本")
    parser.add_argument(
        "-o", "--output", help="输出 JSON 路径，默认与 PDF 同名 .pages.json")
    args = parser.parse_args()

    if not os.path.isfile(args.pdf):
        print(f"[error] 找不到 PDF：{args.pdf}", file=sys.stderr)
        return 2

    pages = page_texts(args.pdf)
    body_start = find_body_start(pages)

    bookmarks = {}
    if args.docx and os.path.isfile(args.docx):
        bookmarks = extract_bookmarks_from_docx(args.docx)
    if not bookmarks:
        print("[warn] 未提供 --docx 或未解析到书签，无法生成映射",
              file=sys.stderr)
        return 1

    mapping = locate_bookmarks(pages, body_start, bookmarks)

    out_path = args.output or os.path.splitext(args.pdf)[0] + ".pages.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, ensure_ascii=False, indent=2)
    with open(out_path, "r", encoding="utf-8") as fh:
        sys.stdout.write(fh.read())

    print(f"\n[info] 正文起始页索引={body_start}，共定位 {len(mapping)}/{len(bookmarks)} 个书签",
          file=sys.stderr)
    print(f"[info] 结果已写入 {out_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
