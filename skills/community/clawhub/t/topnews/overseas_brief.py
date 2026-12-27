# -*- coding: utf-8 -*-
"""外围环境研判 · 双层数据编排器

在现有 topnews 硬数据之上，叠加 last30days 的海外软情绪层，产出一份结构化的
「外围环境研判材料」，供 LLM 做融合 judgement（脚本只采集，不推理）。

两层数据：
  - layer1 硬数据：topnews 采集器（美股 / 期货 / 财联社 / 宏观国际 / 资金面）
  - layer2 软情绪：last30days 引擎（聚焦 AI 硬件 / 芯片 / PCB，免费源）

设计约束：
  * 零 API Key，全部走免费路径；不读浏览器 cookie。
  * last30days 不可用时优雅降级，只输出 layer1 + 明确的警告字段。
  * 引擎路径 / Python 解释器自动探测，可用环境变量覆盖，便于跨机更新。

用法：
  py -3 overseas_brief.py --json              # 输出结构化研判材料（推荐，供 LLM 融合）
  py -3 overseas_brief.py --md                # 输出人类可读的 Markdown 材料
  py -3 overseas_brief.py --skip-social       # 跳过 last30days（快速自测 layer1）
  py -3 overseas_brief.py --json --no-save    # 不落盘存档

环境变量：
  LAST30DAYS_ENGINE     last30days.py 绝对路径（覆盖自动探测）
  LAST30DAYS_PYTHON     运行引擎的 Python 解释器（默认取当前解释器）
  LAST30DAYS_TIMEOUT    引擎超时秒数（默认 240）
  OVERSEAS_FOCUS        自定义聚焦主题（默认 AI 硬件/芯片/PCB）
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

SKILL_ROOT = os.path.dirname(os.path.abspath(__file__))
if SKILL_ROOT not in sys.path:
    sys.path.insert(0, SKILL_ROOT)

# ---- 聚焦主题（与用户六维框架对齐：AI 硬件 / 芯片 / PCB 主线） ----
DEFAULT_FOCUS = "AI hardware semiconductors GPUs HBM PCB advanced packaging compute optical modules"

# last30days 的 plan：只走免费源（hackernews / reddit / devto / github），
# 显式禁用任何需要 key 或付费额度的来源。
SOCIAL_PLAN = {
    "intent": "opinion",
    "freshness_mode": "strict_recent",
    "cluster_mode": "debate",
    "subqueries": [
        {
            "label": "ai_hw_primary",
            "search_query": "{focus}",
            "ranking_query": "What are developers and traders saying about AI hardware, semiconductors, GPUs, HBM and PCB supply chain in the last 30 days?",
            "sources": ["hackernews", "reddit", "github"],
            "weight": 1.0,
        },
        {
            "label": "capex_demand",
            "search_query": "AI datacenter capex GPU demand supply chain earnings",
            "ranking_query": "How is AI datacenter capex and chip demand being discussed, and are there signs of acceleration or a bubble?",
            "sources": ["hackernews", "reddit", "polymarket"],
            "weight": 0.7,
        },
        {
            "label": "pcb_packaging",
            "search_query": "advanced packaging HBM CoWoS PCB substrate shortage",
            "ranking_query": "What is the discussion around advanced packaging, HBM and PCB/substrate capacity constraints?",
            "sources": ["hackernews", "reddit"],
            "weight": 0.6,
        },
    ],
}

# 免费源白名单：即使 plan 里写了 polymarket 等，也确保不引入付费源
_FREE_SOURCES = {"reddit", "hackernews", "polymarket", "github", "devto", "youtube"}


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


async def _collect_hard() -> tuple[dict, dict]:
    """采集 layer1 外围硬数据，复用 topnews 的免费采集器。"""
    from collectors import (
        CapitalFlowCollector,
        CLSNewsCollector,
        FuturesCollector,
        MacroNewsCollector,
        USStockCollector,
    )

    collectors = [
        USStockCollector(),
        FuturesCollector(),
        CLSNewsCollector(),
        MacroNewsCollector(),
        CapitalFlowCollector(),
    ]
    results = await asyncio.gather(*(c.collect() for c in collectors), return_exceptions=True)
    data: dict = {}
    errors: dict = {}
    for collector, result in zip(collectors, results):
        key = collector.category
        if isinstance(result, Exception):
            data[key] = []
            errors[key] = str(result)
        else:
            data[key] = [item.to_dict() for item in result.items]
            if result.error:
                errors[key] = result.error
    for collector in collectors:
        await collector.close()
    return data, errors


def _find_engine() -> str | None:
    """按优先级探测 last30days.py：环境变量 > 常见用户级路径 > 技能同级目录。"""
    env = os.getenv("LAST30DAYS_ENGINE")
    if env and os.path.isfile(env):
        return env
    home = Path.home()
    candidates = [
        home / ".workbuddy" / "skills" / "last30days" / "scripts" / "last30days.py",
        Path(SKILL_ROOT).parent / "last30days" / "scripts" / "last30days.py",
        Path(SKILL_ROOT).parent / "@user_last30days" / "last30days" / "scripts" / "last30days.py",
    ]
    # glob 匹配 ~/.workbuddy/skills/@user_*/last30days/
    skills_root = home / ".workbuddy" / "skills"
    if skills_root.is_dir():
        for d in skills_root.glob("@user_*"):
            candidates.append(d / "last30days" / "scripts" / "last30days.py")
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def _find_python() -> str:
    env = os.getenv("LAST30DAYS_PYTHON")
    if env and os.path.isfile(env):
        return env
    return sys.executable


def _collect_social(focus: str) -> dict:
    """调用 last30days 引擎采集 layer2 海外软情绪，失败返回带 error 的空结构。"""
    empty = {
        "available": False,
        "query": focus,
        "source_status": {},
        "clusters": [],
        "results": [],
        "error": None,
        "engine": None,
    }
    engine = _find_engine()
    if not engine:
        empty["error"] = "last30days 引擎未找到（可用环境变量 LAST30DAYS_ENGINE 指定路径）"
        return empty

    plan = json.loads(json.dumps(SOCIAL_PLAN).replace("{focus}", focus))
    # 强制只保留免费源
    for sub in plan["subqueries"]:
        sub["sources"] = [s for s in sub["sources"] if s in _FREE_SOURCES]

    py = _find_python()
    timeout = int(os.getenv("LAST30DAYS_TIMEOUT", "240"))
    cmd = [
        py, engine, focus,
        "--emit=json",
        "--json-profile=agent",
        "--plan", "-",
        "--no-browser-cookies",
    ]
    env = os.environ.copy()
    env["LAST30DAYS_NATIVE_SEARCH"] = "1"
    env["FROM_BROWSER"] = "off"
    # 关闭 freshness 复核（省一轮联网），免费模式下也不需要
    env["LAST30DAYS_VERIFY_FRESHNESS"] = "0"

    try:
        proc = subprocess.run(
            cmd,
            input=json.dumps(plan, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        empty["error"] = f"last30days 引擎超时（>{timeout}s），已跳过社交层"
        empty["engine"] = engine
        return empty
    except Exception as exc:  # noqa: BLE001
        empty["error"] = f"last30days 引擎调用失败: {exc}"
        empty["engine"] = engine
        return empty

    empty["engine"] = engine
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip().splitlines()[-8:]
        empty["error"] = f"last30days 退出码 {proc.returncode}: " + " | ".join(tail)
        return empty

    # stdout 应为纯 JSON（agent export）；兜底从首个 { 开始截取
    raw = (proc.stdout or "").strip()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        if start < 0:
            empty["error"] = "last30days 未返回可解析的 JSON"
            return empty
        try:
            payload = json.loads(raw[start:])
        except json.JSONDecodeError as exc:
            empty["error"] = f"last30days JSON 解析失败: {exc}"
            return empty

    empty["available"] = True
    empty["query"] = payload.get("query", focus)
    empty["source_status"] = payload.get("source_status", {}) or {}
    empty["clusters"] = payload.get("clusters", []) or []
    empty["results"] = payload.get("results", []) or []
    empty["generated_at"] = payload.get("generated_at")
    empty["window_days"] = payload.get("window_days")
    return empty


def _trim(items: list, limit: int) -> list:
    """JSON 保留全量；Markdown 展示时截断，避免简报过长。"""
    return items if limit <= 0 else items[:limit]


def _build_material(material: dict, md_limit: int = 12) -> str:
    """把结构化材料渲染成人类可读的 Markdown。"""
    lines: list[str] = []
    ts = material["generated_at"]
    focus = material["focus"]
    lines.append(f"# 外围环境研判材料（生成于 {ts}）")
    lines.append("")
    lines.append(f"> 聚焦主线：**{focus}**")
    lines.append("> 本材料由脚本采集，分两层呈现；融合 judgement 由 LLM 完成。")
    lines.append("")

    # ---- layer1 ----
    lines.append("## 第一层 · 外围硬数据（topnews 免费源）")
    lines.append("")
    hard = material["layer1_hard"]
    for key in ["美股行情", "期货市场", "资金面", "财联社新闻", "宏观与国际"]:
        items = hard.get(key, [])
        if not items:
            continue
        lines.append(f"### {key}（{len(items)} 条）")
        for it in _trim(items, md_limit):
            title = (it.get("title") or "").strip().replace("\n", " ")
            content = (it.get("content") or "").strip().replace("\n", " ")
            src = it.get("source") or ""
            metrics = it.get("metrics") or {}
            metric_str = ""
            if metrics:
                metric_str = " · " + " ".join(f"{k}={v}" for k, v in list(metrics.items())[:4])
            line = f"- {title}"
            if content and content != title:
                line += f" — {content[:120]}"
            if src:
                line += f" 〔{src}〕"
            line += metric_str
            lines.append(line)
        if len(items) > md_limit:
            lines.append(f"- …另有 {len(items) - md_limit} 条（详见 --json 输出）")
        lines.append("")

    for key, err in (material.get("layer1_errors") or {}).items():
        lines.append(f"> ⚠️ {key} 采集失败：{err}")
    lines.append("")

    # ---- layer2 ----
    lines.append("## 第二层 · 海外软情绪（last30days 免费源）")
    lines.append("")
    social = material["layer2_social"]
    if social.get("available"):
        ss = social.get("source_status", {})
        ok = [k for k, v in ss.items() if str(v).lower() in ("ok", "success", "available", "true")]
        lines.append(f"> 联网源状态：{', '.join(f'{k}={v}' for k, v in ss.items()) or '无记录'}")
        lines.append("")
        lines.append(f"### 热门讨论簇（{len(social['clusters'])} 个）")
        for c in _trim(social["clusters"], md_limit):
            lines.append(f"- **{c.get('title', '')}** 〔互动 {c.get('engagement_total', 0)} · {', '.join(c.get('sources', []))}〕")
            summary = (c.get("summary") or "").strip().replace("\n", " ")
            if summary:
                lines.append(f"    {summary[:200]}")
        lines.append("")
        lines.append(f"### 高相关条目（{len(social['results'])} 条）")
        for r in _trim(social["results"], md_limit):
            score = r.get("relevance_score", 0)
            lines.append(
                f"- {r.get('title', '')} 〔{r.get('source', '')} · 相关度 {score} · 互动 {r.get('engagement', 0)}〕"
            )
        lines.append("")
    else:
        lines.append(f"> ⚠️ 社交层不可用：{social.get('error', '未知原因')}")
        lines.append("> 第一层硬数据仍完整，可直接据此做外围判断；此情形不算整体失败。")
        lines.append("")

    # ---- 融合指引 ----
    lines.append("## 融合研判指引（供 LLM 执行）")
    lines.append("")
    lines.append(
        "基于以上两层材料，输出一段**外围环境研判**，要求："
    )
    lines.append(
        "1. 先给定性：外围偏多 / 偏空 / 震荡，一句话结论；"
    )
    lines.append(
        "2. 硬数据侧：美股隔夜方向、大宗商品（金/油/铜）、资金面、隔夜要闻的多空含义；"
    )
    lines.append(
        "3. 软情绪侧：海外对 AI 硬件/芯片/PCB 的讨论倾向（乐观/分歧/恐慌）、是否有叙事转向；"
    )
    lines.append(
        "4. 映射提示：外围信号对 A 股 AI 硬件/芯片/PCB 主线的潜在影响方向（仅作旁证，非买卖建议）；"
    )
    lines.append(
        "5. 数据时效：若社交层缺失或数据为 T-1，须显式标注局限，不得当作实时信号。"
    )
    lines.append("")
    return "\n".join(lines)


def build_material(skip_social: bool = False, focus: str | None = None) -> dict:
    focus = (focus or os.getenv("OVERSEAS_FOCUS") or DEFAULT_FOCUS).strip()
    hard, errors = _run_async(_collect_hard())
    if skip_social:
        social = {
            "available": False,
            "query": focus,
            "source_status": {},
            "clusters": [],
            "results": [],
            "error": "已按 --skip-social 跳过社交层",
            "engine": None,
        }
    else:
        social = _collect_social(focus)

    material = {
        "success": True,
        "action": "overseas_brief",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "focus": focus,
        "architecture": "脚本采集 / LLM 融合推理",
        "paid_sources_enabled": False,
        "layer1_hard": hard,
        "layer1_errors": errors,
        "layer2_social": social,
    }
    return material


def _save_material(md: str) -> tuple[str | None, str | None]:
    """写入 reports/ 存档，失败时返回错误信息而不拖垮已生成的研判材料。"""
    try:
        save_dir = Path(SKILL_ROOT) / "reports"
        save_dir.mkdir(parents=True, exist_ok=True)
        path = save_dir / f"{datetime.now().strftime('%Y-%m-%d')}_overseas_material.md"
        path.write_text(md, encoding="utf-8")
        return str(path), None
    except Exception as exc:  # noqa: BLE001
        return None, f"存档写入失败: {exc}"


def skill_handler(params: dict) -> dict:
    """与 news_skill_handler 一致的可调用入口。"""
    skip = bool(params.get("skip_social", False))
    focus = params.get("focus")
    material = build_material(skip_social=skip, focus=focus)
    md = _build_material(material, md_limit=int(params.get("md_limit", 12)))
    material["material_md"] = md

    # 存档（可选）：写失败仅回传 save_error，不影响已生成的材料
    if params.get("save", True):
        saved, save_error = _save_material(md)
        if saved:
            material["saved_to"] = saved
        else:
            material["save_error"] = save_error
            print(f"[warn] {save_error}", file=sys.stderr)
    return material


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="外围环境研判 · 双层数据编排器")
    parser.add_argument("--json", action="store_true", help="输出结构化研判材料 JSON")
    parser.add_argument("--md", action="store_true", help="输出 Markdown 研判材料")
    parser.add_argument("--skip-social", action="store_true", help="跳过 last30days 社交层")
    parser.add_argument("--focus", type=str, default=None, help="覆盖聚焦主题")
    parser.add_argument("--no-save", action="store_true", help="不写入 reports/ 存档")
    parser.add_argument("--md-limit", type=int, default=12, help="Markdown 每区块最多展示条数")
    args = parser.parse_args(argv)

    material = build_material(skip_social=args.skip_social, focus=args.focus)
    md = _build_material(material, md_limit=args.md_limit)

    if args.json:
        material["material_md"] = md
        if not args.no_save:
            saved, save_error = _save_material(md)
            if saved:
                material["saved_to"] = saved
            else:
                material["save_error"] = save_error
                print(f"[warn] {save_error}", file=sys.stderr)
        print(json.dumps(material, ensure_ascii=False, indent=2))
    else:
        # 默认（含 --md）输出 Markdown 材料
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
