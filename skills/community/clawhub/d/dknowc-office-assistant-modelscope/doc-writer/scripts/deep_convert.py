#!/usr/bin/env python3
"""把深知可信搜索 deep-query/v3（深度搜索）的返回转换成与 dkag_search.py --clean 同构的形态，
供本 Skill 全部下游流程复用（素材分类、研究资料、溯源 JSON、核验报告）。

背景：首轮检索改用深度搜索做广度召回——分 3 路（政策依据型/数据支撑型/参考案例型），
每路一次深度搜索，query 用「对象+关注方向」句式（不列举具体信息需求）；拿到材料后，
政策原文/快照等缺口由可信搜索按需补搜；文号已由深搜自带（2026-10-23 起文章级 writtenText，映射为「发文字号」），不再为拿文号而必补。

为什么转 clean 形态：深度搜索返回的文章字段（文章标题/数据源/发布日期/办理地域/源网址/段落）
与脚本通道 `--clean` 同构。真实 deep-query/v3 返回含快照（screenShotPath）、段落
标题（标题链数据源）、发布日期可信度，本脚本如实保留；文章级文号字段为 **writtenText**（接口已返回文章级 writtenText，本脚本映射为「发文字号」；部分文章携带，含少量公告类编号）。
本脚本把 `data.searches[].result` 与 `data.common_articles` 按源网址/标题去重摊平，
段落重新编号（id 全局自增与 `--clean` 一致），段落内容去 HTML 标签后保留。

字段映射：
  data.searches[].result[] + data.common_articles[] → 顶层 articles
    （searches 为服务端按地域拆的子查询分组，摊平时不丢失：每篇附带 deep_group 字段，
     值为所属子查询的 query，供溯源 JSON 整理时参考）
  文章标题 / 数据源 / 发布日期 / 办理地域 / 源网址 / 段落 原样保留
  段落[{id, 标题, 内容, ...}] → 段落[{id, 标题, 内容}]（内容去 HTML 标签；标题保留为标题链数据源）

用法：
  python3 scripts/deep_convert.py official-docs/search-results/deep_<路名>.json \
      --area 北京市 --purpose "政策依据型" \
      --output official-docs/search-results/result_deep_<路名>.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SEARCH_RESULTS_DIR = SKILL_ROOT / "official-docs" / "search-results"


HTML_ENTITIES = (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"), ("&quot;", '"'),
                 ("&nbsp;", " "), ("&#39;", "'"))


def clean_text(text) -> str:
    """去首尾空白并压缩内部空白。"""
    return " ".join(str(text or "").split())


_TABLE_TAG_RE = re.compile(r"<\s*(/?)\s*(table|thead|tbody|tr|td|th|br)\b[^>]*>", re.IGNORECASE)


def strip_html(text) -> str:
    """去掉深度搜索段落内容里的 HTML 标签并反转义实体（真实返回含表格等标签）。

    表格标签（table/thead/tbody/tr/td/th/br）原样保留：深度返回的
    标准限值表/名单表曾被整体拍平成空格分隔文本，知识专库与引文胶囊无法按表格
    形态展示（渲染端 sanitize_table_html / render_excerpt_html 对表格做白名单清洗与
    展示，可信搜索通道 dkag_search 亦原样保留表格，两通道口径一致）。"""
    raw = str(text or "")
    holders: list = []

    def _protect(match) -> str:
        holders.append(match.group(0))
        return f"\x00TBL{len(holders) - 1}\x00"

    protected = _TABLE_TAG_RE.sub(_protect, raw)
    out = re.sub(r"<[^>]+>", " ", protected)
    for a, b in HTML_ENTITIES:
        out = out.replace(a, b)
    out = " ".join(out.split())
    for i, tag in enumerate(holders):
        out = out.replace(f"\x00TBL{i}\x00", tag)
    return out.strip()


def first_value(item: dict, *keys: str) -> str:
    for key in keys:
        value = item.get(key)
        if value not in (None, "", [], {}):
            return str(value)
    return ""


def extract_articles(data) -> list:
    """从深度搜索返回中取出文章列表。

    兼容两种结构：
    - v3：searches[].result + common_articles 去重摊平（每篇带 deep_group 分组）；
    - V2：data.检索文章 已是去重后的最终集，直接使用（不与 searches/common_articles 相加，
      否则会重复计数——官方文档明确要求统计只读检索文章）。
    """
    body = data.get("data") if isinstance(data, dict) and isinstance(data.get("data"), dict) else {}
    seen = set()
    out: list = []

    def add(article, group: str = "") -> None:
        if not isinstance(article, dict):
            return
        title = clean_text(first_value(article, "文章标题", "title"))
        url = clean_text(first_value(article, "源网址", "url"))
        key = url or title
        if not key or key in seen:
            return
        seen.add(key)
        item = dict(article)
        if group:
            item["deep_group"] = group
        out.append(item)

    final = body.get("检索文章")
    if isinstance(final, list) and final:
        # V2：检索文章即最终集，官方无子查询分组字段，故不写 deep_group
        # （deep_group 语义是"服务端子查询"，被 build_trace_json 当 search_key 兜底用；
        #  在这里塞文章类型会让溯源的"搜索条件"列显示成 policy/QA，属语义错配）。
        # 材料类型由 deep_group_type 单独携带，供下游需要时区分。
        for article in final:
            if not isinstance(article, dict):
                continue
            before = len(out)
            add(article)
            if len(out) > before:
                kind = clean_text(first_value(article, "文章类型"))
                if kind:
                    out[-1]["deep_group_type"] = kind
        return out

    for search in body.get("searches") or []:
        if not isinstance(search, dict):
            continue
        group = clean_text(search.get("query") or "")
        for article in search.get("result") or []:
            add(article, group)
    for article in body.get("common_articles") or []:
        add(article)
    return out


def convert(data, area: str, purpose: str) -> dict:
    raw_articles = extract_articles(data)
    articles: list = []
    para_id = 1

    for raw in raw_articles:
        title = clean_text(first_value(raw, "文章标题"))
        if not title:
            continue
        source_url = clean_text(first_value(raw, "源网址", "url"))
        paragraphs: list = []
        for para in raw.get("段落") or []:
            if not isinstance(para, dict):
                continue
            # 真实 deep-query/v3 返回的段落内容含 HTML 标签（表格等），清洗为纯文本
            content = strip_html(para.get("内容") or para.get("content"))
            if not content:
                continue
            paragraphs.append({"id": para_id, "标题": clean_text(para.get("标题") or para.get("title") or ""),
                               "内容": content})
            para_id += 1

        article = {
            "文章标题": title,
            "发布日期": clean_text(first_value(raw, "发布日期", "date")),
            "数据源": clean_text(first_value(raw, "数据源", "source")) or "未知来源",
            "段落": paragraphs,
            # 检索通道标记：本产物来自深知深度搜索（deep-query/v3）。
            # 溯源报告据此区分"深度搜索 / 可信搜索"两个接口来源与各自路数，
            # 一路透传：merge → build_trace_json → source_note_html → render_trace_html。
            "检索通道": "深知深度搜索",
        }
        if source_url:
            article["源网址"] = source_url
            article["原文链接"] = source_url
        # 发文机构原样透传（来源卡只展示该字段；不回退数据源/站点名称）
        agency = clean_text(first_value(raw, "发布或实施机构", "发布机关"))
        if agency:
            article["发布或实施机构"] = agency
        region = clean_text(first_value(raw, "办理地域", "area"))
        if region:
            article["办理地域"] = region
        # deep-query/v3 已在文章级返回 writtenText（文号），本脚本映射为下游统一键「发文字号」，
        # 一路透传 merge → build_trace_json → 卡片 meta / G6 文号闸门——政策路不再"为拿文号而必补"。
        doc_number = clean_text(first_value(raw, "writtenText", "发文字号", "文号"))
        if doc_number:
            article["发文字号"] = doc_number
        # 真实返回含发布日期可信度与快照（screenShotPath）——如实保留
        confidence = clean_text(first_value(raw, "发布日期可信度"))
        if confidence:
            article["发布日期可信度"] = confidence
        snapshot = clean_text(first_value(raw, "screenShotPath", "快照链接"))
        if snapshot:
            article["快照链接"] = snapshot
        if raw.get("deep_group"):
            article["deep_group"] = raw["deep_group"]
        # V2 特有：材料类型（policy/govSite/affair/QA）。仅作附加信息，不参与分组键语义。
        if raw.get("deep_group_type"):
            article["deep_group_type"] = raw["deep_group_type"]
        articles.append(article)

    knowledge_base = first_value(data, "knowledgeBase", "knowledge_base_url") if isinstance(data, dict) else ""
    raw_query = first_value(data, "query") if isinstance(data, dict) else ""
    search_meta = {
        "query": raw_query,
        # purpose 兜底--purpose 为空时用该路 query 兜底——
        # 留空会导致合并产物文章"搜索目的"缺失，溯源分组键退化成地域碎片。
        "purpose": purpose or raw_query,
        "area": area,
        "time": "",
        "requested_time": "",
        "time_ignored": False,
        "policy": True,
        "full": False,
        "clean": True,
        "segmentCount": 0,
        "simplified": False,
        "MaterialLength": "",
        "searchType": [],
        "searchChannel": [],
        "knowledgeBase": knowledge_base,
    }

    return {
        "cleaned": True,
        "articles": articles,
        "total_articles": len(articles),
        "total_paragraphs": para_id - 1,
        "knowledgeBase": knowledge_base,
        "knowledgeBasePath": "content.knowledgeBase",
        "knowledgeBase_note": "深度搜索返回，knowledgeBase 若有则复制；多数深度搜索不返回该字段。",
        "policyFiles": [],
        "search_meta": search_meta,
        "channel": "deep",
        "deep_note": ("深度搜索首轮召回产物：含快照/段落标题/发布日期可信度与文章级文号（writtenText→发文字号，部分政策类文章携带），"
                      "补搜一律按缺口驱动：政策原文/关键文件缺了才补，不再为拿文号而必补。"),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="深度搜索（deep-query/v3）返回 → 与 dkag_search.py --clean 同构的形态")
    parser.add_argument("input", help="深度搜索完整返回 JSON 文件（deep-query/v3 形态）")
    parser.add_argument("--area", default="", help="本次检索地域（写入 search_meta.area）")
    parser.add_argument("--purpose", default="", help="搜索方案中的搜索目的（内部字段，不向用户展示）")
    parser.add_argument("--output", "-o", help="输出文件名，默认写入 official-docs/search-results/")
    args = parser.parse_args()

    raw = Path(args.input).expanduser()
    if not raw.is_absolute():
        raw = (SEARCH_RESULTS_DIR / raw.name).resolve()
    if not raw.is_file():
        raise SystemExit(f"错误：输入文件不存在: {raw}")
    try:
        data = json.loads(raw.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"错误：{raw.name} 不是合法 JSON（{exc}）。请把深度搜索返回**完整原样**保存为文件。") from None

    converted = convert(data, args.area, args.purpose)
    articles = converted["articles"]
    if not articles:
        raise SystemExit(
            f"错误：从 {raw.name} 中解析出 0 篇材料，已停止（不写空结果）。"
            "请确认保存的是 deep-query/v3 的完整返回（data.searches[].result 或 data.common_articles 至少其一非空）。")

    out_name = args.output or (raw.stem + "_converted.json")
    out = Path(out_name).expanduser()
    if not out.is_absolute():
        out = (SEARCH_RESULTS_DIR / out.name).resolve()
    try:
        out.relative_to(SEARCH_RESULTS_DIR.resolve())
    except ValueError:
        raise SystemExit(f"错误：输出文件必须位于 {SEARCH_RESULTS_DIR}") from None

    out.write_text(json.dumps(converted, ensure_ascii=False, indent=2), encoding="utf-8")
    with_doc = sum(1 for a in articles if a["段落"])
    print(f"✓ 深度搜索转换完成：{len(articles)} 篇材料（{with_doc} 篇带段落）→ {out}")
    print("  产物与 dkag_search.py --clean 同构；含快照/段落标题与文章级文号（writtenText→发文字号）；"
          "补搜按缺口驱动，不再为拿文号而必补。")


if __name__ == "__main__":
    main()
