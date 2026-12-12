#!/usr/bin/env python3
"""深度搜索产物转换层：深度搜索原始形态 → 可信搜索同构形态（1.5.1，1.8.5 适配 V2）。

输入：deep_query.py --json-only 落盘的原始产物
  V2（1.8.5 起，当前口径）：
    {"data": {"检索文章": [文章…（官方合并结果，已含 common_articles）],
              "searches": [{"query", "areas", "result": [文章…]}], "common_articles": […]}}
  v3（历史产物，回落兼容）：
    {"data": {"searches": [{"query", "areas", "result": [文章…]}], "common_articles": [文章…]}}
输出：与 trusted_search.py 产物同构、可直接进 merge_search_results.py 的通用形态
  {"content": {"data": {"检索文章": [文章…（含 搜索条件 分组 + 检索通道=深知深度搜索）], "policyFiles": […]}}}

**V2 统计口径（重要）**：`检索文章` 是官方最终材料，已包含 `common_articles`，
**不得**再与 searches/common 相加；`检索文章` 内部允许同 URL 重复（同一文章在不同
子查询被提取属官方设计），本层按 文章Id → 源网址 → 标题 去重，分组归属从
searches/common 反查（V2 最终列表本身不带分组信息）。

设计取向（2026-10-15，接口适配走独立转换层）：
- 深度搜索接口若调整，改动面收敛在本文件；merge/渲染等下游只处理通用形态；
- 原始与转换两份产物并存，可对账、可 diff；
- 外部复用方（如豆包配套 skill 移植）只依赖通用形态，无需理解深搜嵌套结构。
注意：字段原样透传（含段落内 <table> 等 HTML 标签——渲染层白名单清洗负责展示，
本层不做任何剥标签处理）。

用法：
  python3 scripts/deep_convert.py <deep_query 产物.json> [-o 转换产物名.json]
"""

from __future__ import annotations


# --- 1.6.4：渲染内核单副本（common/trace-report/scripts），统一从目录注入 ---
import sys as _sys
from pathlib import Path as _Path
_KERNEL_SCRIPTS = _Path(__file__).resolve().parents[2] / "common" / "trace-report" / "scripts"
if str(_KERNEL_SCRIPTS) not in _sys.path:
    _sys.path.insert(0, str(_KERNEL_SCRIPTS))

import argparse
import json
import sys
from pathlib import Path

from run_paths import RunPathError, resolve_input_path, resolve_output_path, resolve_run_dir

DEEP_CHANNEL = "深知深度搜索"


def _paragraphs(article: dict) -> list:
    """取文章段落文本列表（兼容 段落[].内容 / 内容 / content 等形态）。"""
    paragraphs = article.get("段落") or article.get("paragraphs") or []
    chunks = []
    if isinstance(paragraphs, list):
        for p in paragraphs:
            if isinstance(p, dict):
                chunks.append(str(p.get("内容") or p.get("text") or p.get("content") or ""))
            else:
                chunks.append(str(p or ""))
    if not chunks:
        chunks.append(str(article.get("内容") or article.get("content") or ""))
    return [c for c in chunks if c.strip()]


def _paragraph_text(article: dict) -> str:
    return "\n".join(_paragraphs(article)).strip()


def _is_version_index_text(text: str) -> bool:
    """判断是否为政策库版本索引元数据段（不是法规正文）。

    与渲染层 clean_paragraph_noise 的口径一致：段首为“生效时间：”且含“所属地域：”，
    或仅有“修订说明：……相关文件有下面这些版本”的版本清单。
    """
    value = (text or "").strip()
    if value.startswith("生效时间：") and "所属地域：" in value:
        return True
    if value.startswith("修订说明") and "相关文件有下面这些版本" in value:
        return True
    return False


def _mark_citability(article: dict) -> None:
    """给文章补“可引用”判断（1.7.3）。

    政策库对多版本法规常返回 policy 版本索引记录：标题命中，但段落只有
    生效时间/失效日期/修订说明，没有条文正文。此类记录只能当版本线索，
    不能作为正文依据；在此显式标记，供 Agent 与渲染层统一识别。
    """
    texts = _paragraphs(article)
    # 逐段判断：只要有一段不是版本索引元数据，就视为有正文（多段材料不能因首段是元数据而误杀）
    substantive = any(not _is_version_index_text(t) for t in texts)
    if substantive:
        article["可引用"] = True
        return
    article["可引用"] = False
    if str(article.get("文章类型") or "").strip() == "policy" or any(
            _is_version_index_text(t) for t in texts):
        article["材料性质"] = "版本索引"
        article["不可引用原因"] = "policy 版本索引记录，仅含生效时间/修订说明，无正文段落"
    else:
        article["材料性质"] = "无正文"
        article["不可引用原因"] = "接口未返回可引用的正文段落"


def _group_lookup(data: dict) -> dict:
    """从 searches / common_articles 反查每篇文章的分组标签。

    V2 的 `检索文章` 是官方合并后的最终材料，本身**不带分组信息**；
    但报告的知识专库要按检索分组做 tab，所以需要按 文章Id（首选）/源网址/标题
    回查到它出现在哪个子查询，或是否属于「多查询公共」。
    """
    lookup: dict = {}

    def key_of(article) -> str:
        if not isinstance(article, dict):
            return ""
        return str(article.get("文章Id") or article.get("源网址") or article.get("文章标题") or "")

    for search in [s for s in (data.get("searches") or []) if isinstance(s, dict)]:
        area_list = [str(a).strip() for a in (search.get("areas") or []) if str(a).strip()]
        areas = "、".join(area_list)
        query = str(search.get("query") or "").strip()
        area_in_query = bool(area_list) and all(a in query for a in area_list)
        label = f"{areas}·{query[:14]}" if areas and not area_in_query else query[:18]
        for article in search.get("result") or []:
            k = key_of(article)
            if k and k not in lookup:
                lookup[k] = label
    for article in data.get("common_articles") or []:
        k = key_of(article)
        if k:
            lookup[k] = "多查询公共"
    return lookup


def _convert_v2(data: dict, searches: list) -> list:
    """V2 路径：以官方 `检索文章` 为唯一材料来源。

    口径（1.8.5）：`检索文章` 已包含 `common_articles`，**不得**再与 searches/common 相加。
    同时 `检索文章` 内部可能对同一 URL 重复出现（同一文章在不同子查询被提取属官方设计），
    这里按「文章Id → 源网址 → 标题」去重，保留先入，分组归属走 _group_lookup 反查。
    """
    lookup = _group_lookup(data)
    articles: list = []
    seen: set = set()

    def key_of(article: dict) -> str:
        return str(article.get("文章Id") or article.get("源网址") or article.get("文章标题") or "")

    for article in data.get("检索文章") or []:
        if not isinstance(article, dict):
            continue
        k = key_of(article)
        if k and k in seen:
            continue
        if k:
            seen.add(k)
        out = dict(article)
        label = lookup.get(k) or "本次检索"
        if not out.get("搜索条件"):
            out["搜索条件"] = label
        if not out.get("检索通道"):
            out["检索通道"] = DEEP_CHANNEL
        _mark_citability(out)
        articles.append(out)
    return articles


def convert(payload: dict) -> dict:
    """摊平深度搜索结果为通用检索文章列表（附分组与通道标记）。

    1.8.5：优先走 V2 口径（读 `data.检索文章`）；无该字段时回落 v3 口径
    （searches[].result + common_articles），保证历史产物仍可转换。
    """
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    searches = [s for s in (data.get("searches") or []) if isinstance(s, dict)]

    if isinstance(data.get("检索文章"), list) and data.get("检索文章"):
        articles = _convert_v2(data, searches)
    else:
        articles = _convert_v3(data, searches)

    policy_files = [p for p in (data.get("policyFiles") or []) if isinstance(p, dict)]
    return {
        "search_meta": {
            "deep_converted": True,
            "sub_queries": len(searches),
            "articles": len(articles),
        },
        "content": {"data": {"检索文章": articles, "policyFiles": policy_files}},
    }


def _convert_v3(data: dict, searches: list) -> list:
    """回落口径（历史 v3 产物）：searches[].result + common_articles 去重摊平。"""
    articles: list = []
    seen: set = set()

    def _add(article, search_key: str) -> None:
        if not isinstance(article, dict):
            return
        # 按源网址（次选标题）去重：多子查询重复召回只保留先入（merge 侧仍有二次去重）
        key = str(article.get("源网址") or article.get("文章标题") or "")
        if key and key in seen:
            return
        if key:
            seen.add(key)
        out = dict(article)  # 字段原样透传
        if search_key and not out.get("搜索条件"):
            out["搜索条件"] = search_key
        if not out.get("检索通道"):
            out["检索通道"] = DEEP_CHANNEL
        _mark_citability(out)
        articles.append(out)

    for search in searches:
        area_list = [str(a).strip() for a in (search.get("areas") or []) if str(a).strip()]
        areas = "、".join(area_list)
        query = str(search.get("query") or "").strip()
        # 地域已写进 query 时不再重复前缀（原会显示成"成都·成都 人才落户…"）
        area_in_query = bool(area_list) and all(a in query for a in area_list)
        label = f"{areas}·{query[:14]}" if areas and not area_in_query else query[:18]
        for article in search.get("result") or []:
            _add(article, label)
    for article in data.get("common_articles") or []:
        # 多查询公共文章给独立分组名（空 key 落不进任何分组 tab）
        _add(article, "多查询公共")
    return articles


def resolve_output(name: str, run_dir: Path | None) -> Path:
    if not Path(name).expanduser().is_absolute() and run_dir is None:
        raise RunPathError("相对 -o/--output 必须同时用 --run 指定运行目录")
    return resolve_output_path(name, run_dir, {".json"}, ".json", "deep_converted.json")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="深度搜索产物转换（v3 原始 → 可信同构通用形态）")
    parser.add_argument("input", help="deep_query.py --json-only 的落盘 JSON（run 目录内文件名或绝对路径）")
    parser.add_argument("--run", help="本次运行的独立目录（必须在 Skill 安装目录之外）")
    parser.add_argument("-o", "--output", default="deep_converted.json", help="输出文件名；相对名落在 --run 目录")
    args = parser.parse_args()

    try:
        run_dir = resolve_run_dir(args.run) if args.run else None
        src = resolve_input_path(args.input, run_dir, {".json"})
    except RunPathError as exc:
        raise SystemExit(f"错误：{exc}") from None
    payload = json.loads(src.read_text(encoding="utf-8"))
    _data = payload.get("data") if isinstance(payload.get("data"), dict) else None
    # 1.8.5：V2 产物以 `检索文章` 为准（searches 可能缺省）；v3 历史产物走 searches。
    _ok_v2 = isinstance(_data, dict) and isinstance(_data.get("检索文章"), list)
    _ok_v3 = isinstance(_data, dict) and isinstance(_data.get("searches"), list)
    if not (_ok_v2 or _ok_v3):
        raise SystemExit("错误：输入不是深度搜索原始产物（缺 data.检索文章 / data.searches）——若已是通用形态无需转换，直接进 merge。")

    result = convert(payload)
    try:
        out = resolve_output(args.output, run_dir)
    except RunPathError as exc:
        raise SystemExit(f"错误：{exc}") from None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    meta = result["search_meta"]
    print(f"已转换：{src.name} → {out}")
    print(f"子查询 {meta['sub_queries']} 路 · 输出文章 {meta['articles']} 篇（通用形态，可直接进 merge_search_results.py）")


if __name__ == "__main__":
    main()
