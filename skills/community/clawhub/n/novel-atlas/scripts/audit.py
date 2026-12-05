#!/usr/bin/env python3
"""audit.py — novel-atlas 审计流程：疑点查看、复核、误报标记与联网线索核对。

不重新分析小说；只读 anomalies.json，复核结果写到 anomalies-verdicts.json。

用法：
    python <SKILL_DIR>/scripts/audit.py --book output/example-book stats
    python <SKILL_DIR>/scripts/audit.py --book output/example-book list --severity warning
    python <SKILL_DIR>/scripts/audit.py --book output/example-book show --id an_fs_xxx
    python <SKILL_DIR>/scripts/audit.py --book output/example-book mark --id an_fs_xxx --status verified --note "第73章已回收"

联网核对模式（可选，默认关闭）：
    python <SKILL_DIR>/scripts/audit.py --book output/example-book web-plan
        生成 review/web-questions.json/.md（已有线索文件时也可先看清单）
    python <SKILL_DIR>/scripts/audit.py --book output/example-book web-report
        校验 review/web-leads.json 并汇总成 review/web-leads.md
    python <SKILL_DIR>/scripts/audit.py --book output/example-book web-report --leads review/web-leads.json

--book 写在子命令前面；每个子命令只接受自己那几个参数（看 <子命令> --help）。
--json 时 stdout 只有一个 JSON（外壳 ok/status/command/book），人读输出改走 stderr。

外部线索只是参考，不是原文证据，脚本绝不修改 data.json。

疑点文件默认取 <book>/anomalies.json，由 <SKILL_DIR>/scripts/anomalies.py 生成。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import (add_book, add_json, anomalies_file, book_of,  # noqa: E402
                              data_file, emit_json)

VERDICT_FILE = "anomalies-verdicts.json"


def load_report(data_path: Path, anomalies_path: Path | None) -> tuple[dict, Path]:
    ap = anomalies_path or (data_path.parent / "anomalies.json")
    if not ap.exists():
        raise SystemExit(f"找不到疑点文件：{ap}\n先运行 scripts/anomalies.py --book {data_path.parent}\n"
                         f"（anomalies.py 与本脚本同目录）")
    return json.loads(ap.read_text(encoding="utf-8")), ap


def load_verdicts(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"version": "1.0", "updated_at": None, "verdicts": {}}


def save_verdicts(path: Path, state: dict) -> None:
    state["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def evidence_text(a: dict) -> str:
    ev = a.get("evidence") or []
    return "；".join(f"{e.get('coordinate', '?')} {e.get('quote', '')[:50]}" for e in ev) or "无证据"


# ================= 联网核对（可选） =================
# 只允许核验「非剧情」字段：别名、类型、上级、术语、写法。
# 死亡/退场/结局/伏笔回收/战力终值一律不看，避免把外部资料的剧透带进档案。
WEB_ALLOWED_FIELDS = {"aliases", "type", "parent", "terminology", "spelling"}
WEB_RISK_LEVELS = {"none", "low", "medium", "high"}
WEB_POLICY = {
    "allowed_fields": sorted(WEB_ALLOWED_FIELDS),
    "blocked": "死亡、退场、结局、伏笔回收、战力终值等剧情字段",
    "evidence_rule": "外部线索不是原文证据，禁止自动写入 data.json",
    "source_rule": "每条线索至少 1 个 http(s) 来源，并带 retrieved_at",
    "spoiler_rule": "spoiler_risk=high 的线索会被隔离，不进入可参考区",
}

WEB_LEADS_SCHEMA = {
    "version": "1.0",
    "title": "书名",
    "searched_at": "2026-11-28T00:00:00+00:00",
    "leads": [{
        "id": "wl_001",
        "field": "aliases",
        "target_id": "e_xxx",
        "claim": "外部资料怎么说（只写非剧情信息）",
        "sources": [{"url": "https://example.com/wiki", "title": "站点名", "retrieved_at": "2026-11-28"}],
        "confidence": "low",
        "spoiler_risk": "none",
        "suggestion": "建议人工核对第 N 章的写法，再决定是否补 alias",
    }],
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _index_records(data: dict) -> dict:
    idx = {}
    for key in ("entities", "places", "concepts", "foreshadows"):
        for item in data.get(key) or []:
            rid = item.get("id")
            if rid:
                idx[rid] = (key, item)
    return idx


def _rel_degree(data: dict) -> Counter:
    deg = Counter()
    for r in data.get("relations") or []:
        if r.get("s"):
            deg[r["s"]] += 1
        if r.get("t"):
            deg[r["t"]] += 1
    return deg


def build_web_questions(data: dict, anomalies: list[dict] | None = None, limit: int = 24) -> list[dict]:
    """从数据缺口生成「值得联网核对」的问题。只碰非剧情字段。"""
    title = (data.get("meta") or {}).get("title") or "这本书"
    idx = _index_records(data)
    deg = _rel_degree(data)
    out: list[dict] = []
    seen: set[str] = set()

    def add(field: str, target_id: str, question: str, query: str, why: str,
            risk: str = "none", related: list[str] | None = None):
        if target_id in seen or len(out) >= limit:
            return
        rec = idx.get(target_id)
        if not rec:
            return
        seen.add(target_id)
        out.append({
            "id": f"wq_{len(out) + 1:03d}",
            "field": field,
            "target": {"kind": rec[0], "id": target_id, "name": rec[1].get("name") or rec[1].get("content") or target_id},
            "related": related or [],
            "question": question,
            "search_query": query,
            "why": why,
            "spoiler_risk": risk,
        })

    # 1) 高连接、但没有别名的角色/势力：别名缺失会直接影响搜索与合并
    chars = [e for e in data.get("entities") or []
             if e.get("type") in ("character", "org") and not (e.get("aliases") or [])]
    # 人物优先：势力别名对搜索的帮助通常小于人物称号
    chars.sort(key=lambda e: (0 if e.get("type") == "character" else 1,
                              -deg.get(e["id"], 0), e.get("first_ch") or 99999, e.get("name") or ""))
    for e in chars[:8]:
        add("aliases", e["id"],
            f"《{title}》里的「{e['name']}」在通行资料中还有哪些别名/称号？档案目前没有记录。",
            f"{title} {e['name']} 别名 称号",
            "关系多但别名缺失，会漏搜、漏合并",
            "none")

    # 2) 已有的低置信别名候选：让外部资料帮忙确认是不是同一个人
    for a in anomalies or []:
        if a.get("kind") != "alias_candidate" or len(out) >= limit:
            continue
        ids = [i for i in (a.get("entities") or []) if i in idx]
        if len(ids) < 2:
            continue
        names = [idx[i][1].get("name") for i in ids]
        add("aliases", ids[0],
            f"《{title}》里 {' / '.join(names)} 是不是同一角色或势力？规则引擎只是候选，需要外部资料旁证。",
            f"{title} {' '.join(names)} 是同一人吗",
            "低置信别名候选，误合并会污染关系网",
            "low", related=names[1:])

    # 3) 无归属的根地点：只问早期出现的，避免外部资料带出后期版图变化
    roots = [p for p in data.get("places") or []
             if not p.get("parent") and not any(k in (p.get("attrs") or {})
                                               for k in ("所属", "门派", "势力", "所属势力"))]
    roots.sort(key=lambda p: (p.get("first_ch") or 99999, p.get("name") or ""))
    for p in roots[:6]:
        if (p.get("first_ch") or 99999) > 120:
            continue
        add("parent", p["id"],
            f"《{title}》第 {p.get('first_ch')} 章出现的「{p['name']}」属于哪个势力或上级地区？档案里没有归属。",
            f"{title} {p['name']} 属于 势力",
            "根地点没有归属，版图会留缺口",
            "low")

    # 4) 术语归类：只挑「功法/品阶」两类，确认不是把法宝写成功法
    concepts = [c for c in data.get("concepts") or [] if c.get("kind") in ("technique", "item_grade")]
    concepts.sort(key=lambda c: (c.get("first_ch") or 99999, c.get("name") or ""))
    for c in concepts[:6]:
        add("terminology", c["id"],
            f"《{title}》里的「{c['name']}」在通行资料里算{('功法' if c.get('kind') == 'technique' else '法宝/丹药/材料')}吗？档案当前归类是 {c.get('kind')}。",
            f"{title} {c['name']} 功法 法宝",
            "术语归类错了会影响百科与战力体系",
            "low")

    return out


def cmd_web_plan(data: dict, anomalies: list[dict], review_dir: Path,
                 limit: int) -> tuple[int, dict]:
    title = (data.get("meta") or {}).get("title") or "这本书"
    questions = build_web_questions(data, anomalies, limit)
    review_dir.mkdir(parents=True, exist_ok=True)
    plan = {
        "version": "1.0",
        "title": title,
        "generated_at": _now(),
        "policy": WEB_POLICY,
        "leads_schema": WEB_LEADS_SCHEMA,
        "questions": questions,
    }
    jpath = review_dir / "web-questions.json"
    jpath.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    rows = "\n".join(
        f"| {q['id']} | {q['target']['name']} | {q['field']} | {q['question']} | `{q['search_query']}` | {q['spoiler_risk']} |"
        for q in questions) or "| — | — | — | 没有需要外部核对的字段 | — | — |"
    md = f"""# 《{title}》联网核对清单

> 这是**外部线索**清单，不是原文证据，也不会自动写入 `data.json`。
> 只核验非剧情字段：{', '.join(WEB_POLICY['allowed_fields'])}；禁止核验：{WEB_POLICY['blocked']}。
> 网页资料容易剧透，搜索时只看词条首段，不要把结局、死亡、伏笔回收写进线索。

- 生成时间：{plan['generated_at']}
- 问题数：{len(questions)}（上限 {limit}）
- 下一步：逐条搜索后写入 `{review_dir.as_posix()}/web-leads.json`（schema 见 `web-questions.json` 的 `leads_schema`），
  再运行 `audit.py --book <书目录> web-report --leads ...` 汇总。

| # | 目标 | 字段 | 问题 | 建议检索词 | 剧透风险 |
|---|---|---|---|---|---|
{rows}
"""
    mpath = review_dir / "web-questions.md"
    mpath.write_text(md, encoding="utf-8")

    print(f"标题      {title}")
    print(f"问题      {len(questions)} 条（上限 {limit}）")
    print(f"清单      {jpath}")
    print(f"说明      {mpath}")
    print("下一步    由 agent 联网搜索，写 review/web-leads.json，再跑 web-report 汇总")
    payload = {
        "title": title,
        "questions_total": len(questions),
        "limit": limit,
        "questions": [{
            "id": q.get("id"),
            "target_id": (q.get("target") or {}).get("id"),
            "target_name": (q.get("target") or {}).get("name"),
            "field": q.get("field"),
            "question": q.get("question"),
            "search_query": q.get("search_query"),
            "spoiler_risk": q.get("spoiler_risk"),
        } for q in questions],
        "plan_file": str(jpath),
        "explain_file": str(mpath),
    }
    return 0, payload


def _valid_time(value) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate_web_leads(data: dict, payload: dict) -> tuple[list[dict], list[dict]]:
    """校验外部线索：来源、目标、字段、剧透风险。返回 (可参考, 已隔离)。"""
    idx = _index_records(data)
    accepted, rejected = [], []
    for i, lead in enumerate(payload.get("leads") or [], 1):
        lid = lead.get("id") or f"wl_{i:03d}"
        errors: list[str] = []
        field = str(lead.get("field") or "")
        if field not in WEB_ALLOWED_FIELDS:
            errors.append(f"字段 {field or '（空）'} 不在允许列表 {sorted(WEB_ALLOWED_FIELDS)}")
        target_id = str(lead.get("target_id") or "")
        if target_id not in idx:
            errors.append(f"目标 {target_id or '（空）'} 不在 data.json 里")
        claim = str(lead.get("claim") or "").strip()
        if not claim:
            errors.append("缺少 claim（外部资料的说法）")
        elif len(claim) > 600:
            errors.append("claim 超过 600 字，像是整段复制，请压缩")
        sources = lead.get("sources") or []
        if not isinstance(sources, list) or not sources:
            errors.append("至少需要 1 个来源")
            sources = []
        for s in sources:
            if not isinstance(s, dict):
                errors.append("来源必须是对象")
                continue
            url = str(s.get("url") or "")
            if not re.match(r"^https?://", url):
                errors.append(f"来源 URL 不合法：{url or '（空）'}")
            if not _valid_time(s.get("retrieved_at")):
                errors.append("来源缺少合法的 retrieved_at（ISO 日期）")
        risk = str(lead.get("spoiler_risk") or "none").lower()
        if risk not in WEB_RISK_LEVELS:
            errors.append(f"spoiler_risk 不合法：{risk}")
        elif risk == "high":
            errors.append("剧透风险 high，按规则隔离")
        if errors:
            rejected.append({"id": lid, "target_id": target_id, "errors": errors})
        else:
            accepted.append(lead)
    return accepted, rejected


def cmd_web_report(data: dict, leads_path: Path, review_dir: Path) -> tuple[int, dict]:
    if not leads_path.exists():
        raise SystemExit(f"找不到外部线索文件：{leads_path}\n先跑 web-plan 生成问题清单，再由 agent 联网补全。")
    try:
        payload = json.loads(leads_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit(f"{leads_path} 不是合法 JSON：{e}")
    accepted, rejected = validate_web_leads(data, payload)
    title = (data.get("meta") or {}).get("title") or payload.get("title") or "这本书"
    idx = _index_records(data)

    def fmt(lead: dict) -> str:
        target = lead.get("target_id")
        rec = idx.get(target)
        tname = (rec[1].get("name") if rec else "") or str(target)
        sources = "\n".join(
            f"    - [{s.get('title') or s.get('url')}]({s.get('url')}) · {s.get('retrieved_at')}"
            for s in lead.get("sources") or [])
        lines = [f"- **[{lead.get('field')}] {tname}**（`{target}` · {lead.get('confidence') or 'low'} · 剧透 {lead.get('spoiler_risk') or 'none'}）",
                 f"  - 外部说法：{lead.get('claim')}"]
        if lead.get("suggestion"):
            lines.append(f"  - 建议：{lead.get('suggestion')}")
        lines.append("  - 来源：\n" + sources)
        return "\n".join(lines)

    body = "\n\n".join(fmt(x) for x in accepted) or "（没有可参考的线索）"
    blocked = "\n".join(
        f"- {r['id']} → {r['target_id'] or '?'}：{'；'.join(r['errors'])}"
        for r in rejected) or "（无）"
    md = f"""# 《{title}》外部线索（联网核对）

> **这些是外部资料的说法，不是原文证据；不会自动写入 `data.json`。**
> 确认后请手工改 `data.json`（别名/归属/术语），再跑 `merge.py` 与 `validate.py`。
> 本报告只覆盖非剧情字段：{', '.join(WEB_POLICY['allowed_fields'])}。

- 生成时间：{_now()}
- 线索：{len(accepted)} 条可参考 · {len(rejected)} 条已隔离
- 原始文件：`{leads_path.name}`

## 可参考（仍需人工核对）

{body}

## 已隔离（剧透风险 / 字段违规 / 来源不全）

{blocked}
"""
    review_dir.mkdir(parents=True, exist_ok=True)
    out = review_dir / "web-leads.md"
    out.write_text(md, encoding="utf-8")

    print(f"标题      {title}")
    print(f"线索      {len(accepted)} 条可参考 · {len(rejected)} 条已隔离")
    print(f"报告      {out}")
    print("提醒      外部线索不是原文证据；确认后手工改 data.json，再跑 validate")
    payload = {
        "title": title,
        "accepted": len(accepted),
        "rejected": len(rejected),
        "leads": [{
            "id": x.get("id"),
            "field": x.get("field"),
            "target_id": x.get("target_id"),
            "confidence": x.get("confidence") or "low",
            "spoiler_risk": x.get("spoiler_risk") or "none",
            "claim": x.get("claim"),
        } for x in accepted],
        # 被隔离的条目原样带出，程序才知道「为什么没用上」
        "blocked": rejected,
        "report_file": str(out),
    }
    return 0, payload


def cmd_stats(report: dict, verdicts: dict) -> tuple[int, dict]:
    items = report.get("anomalies") or []
    sev = Counter(a.get("severity") for a in items)
    conf = Counter(a.get("confidence") for a in items)
    verdict_counts = Counter(v.get("status") for v in verdicts.get("verdicts", {}).values())
    by_kind = {k: n for k, n in
               sorted((report.get("counts") or {}).items(), key=lambda x: (-x[1], x[0]))}
    print(f"标题      {report.get('source_title')}")
    print(f"覆盖      {report.get('coverage')}")
    print(f"当前章    {report.get('live_ch')}  阈值 {report.get('threshold')}")
    print(f"疑点      {len(items)} 条")
    print(f"严重度    high={sev.get('high', 0)} warning={sev.get('warning', 0)} info={sev.get('info', 0)}")
    print(f"置信度    high={conf.get('high', 0)} medium={conf.get('medium', 0)} low={conf.get('low', 0)}")
    print(f"复核      verified={verdict_counts.get('verified', 0)} rejected={verdict_counts.get('rejected', 0)}")
    print("规则")
    for kind, n in by_kind.items():
        print(f"  {kind:24s} {n}")
    payload = {
        "title": report.get("source_title"),
        "coverage": report.get("coverage"),
        "live_ch": report.get("live_ch"),
        "threshold": report.get("threshold"),
        "total": len(items),
        "by_severity": {k: sev.get(k, 0) for k in ("high", "warning", "info")},
        "by_confidence": {k: conf.get(k, 0) for k in ("high", "medium", "low")},
        "by_kind": by_kind,
        "verdicts": {k: verdict_counts.get(k, 0) for k in ("verified", "rejected", "pending")},
        "unmarked": len(items) - sum(verdict_counts.values()),
    }
    return 0, payload


def cmd_list(report: dict, verdicts: dict, args) -> tuple[int, dict]:
    items = report.get("anomalies") or []
    if args.kind:
        items = [a for a in items if a.get("kind") == args.kind]
    if args.severity:
        items = [a for a in items if a.get("severity") == args.severity]
    if args.confidence:
        items = [a for a in items if a.get("confidence") == args.confidence]
    if args.limit:
        items = items[: args.limit]
    rows = []
    for a in items:
        verdict = (verdicts.get("verdicts") or {}).get(a.get("id"), {})
        state = verdict.get("status") or "-"
        print(f"[{a.get('severity'):7s}/{a.get('confidence'):6s}/{state:9s}] {a.get('kind'):24s} {a.get('title')}")
        print(f"  id={a.get('id')} range={a.get('chapter_range')} {evidence_text(a)}")
        rows.append({
            "id": a.get("id"),
            "kind": a.get("kind"),
            "severity": a.get("severity"),
            "confidence": a.get("confidence"),
            "title": a.get("title"),
            "chapter_range": a.get("chapter_range"),
            "verdict": state,
            "evidence": a.get("evidence") or [],
        })
    print(f"\n{len(items)} 条")
    payload = {
        "total": len(rows),
        "filters": {"kind": args.kind, "severity": args.severity,
                    "confidence": args.confidence, "limit": args.limit},
        "items": rows,
    }
    return 0, payload


def cmd_show(report: dict, verdicts: dict, args) -> tuple[int, dict]:
    for a in report.get("anomalies") or []:
        if a.get("id") == args.id:
            print(json.dumps(a, ensure_ascii=False, indent=2))
            v = (verdicts.get("verdicts") or {}).get(args.id)
            if v:
                print("\n人工复核：")
                print(json.dumps(v, ensure_ascii=False, indent=2))
            return 0, {"anomaly": a, "verdict": v or {}}
    raise SystemExit(f"找不到疑点：{args.id}")


def cmd_mark(report: dict, verdicts: dict, args, verdict_path: Path) -> tuple[int, dict]:
    if not any(a.get("id") == args.id for a in report.get("anomalies") or []):
        raise SystemExit(f"找不到疑点：{args.id}")
    verdicts.setdefault("verdicts", {})[args.id] = {
        "status": args.status,
        "note": args.note or "",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_verdicts(verdict_path, verdicts)
    print(f"已标记 {args.id} → {args.status}（{verdict_path}）")
    payload = {
        "id": args.id,
        # 不能叫 status：会和外壳的 status（ok/needs_attention）撞名
        "verdict": args.status,
        "note": args.note or "",
        "verdicts_file": str(verdict_path),
        "marked_total": len(verdicts.get("verdicts") or {}),
    }
    return 0, payload


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(
        description="疑点复核：标记已核实 / 误报，可选联网核对",
        epilog="不带子命令时等同 stats（只读）。每个子命令只接受自己那几个参数，"
               "看 audit.py <子命令> --help。")
    add_book(ap)
    sub = ap.add_subparsers(dest="command", metavar="{stats,list,show,mark,web-plan,web-report}")

    sub.add_parser("stats", help="按严重度 / 置信度 / 规则汇总（默认，只读）")

    p_list = sub.add_parser("list", help="逐条列出疑点，可筛选")
    p_list.add_argument("--kind", default="", help="只看某条规则，如 timeline / name_conflict")
    p_list.add_argument("--severity", choices=["high", "warning", "info"], default="",
                        help="只看该严重度")
    p_list.add_argument("--confidence", choices=["high", "medium", "low"], default="",
                        help="只看该置信度")
    p_list.add_argument("--limit", type=int, default=0, help="最多列 N 条（默认全部）")

    p_show = sub.add_parser("show", help="打印单条疑点的完整 JSON 与复核记录")
    p_show.add_argument("--id", required=True, help="疑点 id，如 an_0007")

    p_mark = sub.add_parser("mark", help="标记疑点（写入 <book>/review/，不改 data.json）")
    p_mark.add_argument("--id", required=True, help="疑点 id")
    p_mark.add_argument("--status", choices=["verified", "rejected", "pending"], default="verified",
                        help="核实结果（默认 verified）")
    p_mark.add_argument("--note", default="", help="复核备注")

    p_plan = sub.add_parser("web-plan", help="生成待联网核对的问题清单")
    p_plan.add_argument("--leads", default="",
                        help="已有线索 JSON（默认 <book>/review/web-leads.json）")
    p_plan.add_argument("--limit", type=int, default=24, help="清单一共提多少个问题（默认 24）")

    p_report = sub.add_parser("web-report", help="把外部线索汇总成 review/web-leads.md")
    p_report.add_argument("--leads", default="",
                          help="外部线索 JSON（默认 <book>/review/web-leads.json）")

    add_json(ap)
    for _p in sub.choices.values():
        add_json(_p, hidden=True)
    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    if not args.command:
        args.command = "stats"

    # --json 时人读输出改走 stderr，stdout 只留最后那一个 JSON。
    _saved_stdout = sys.stdout
    if args.json:
        sys.stdout = sys.stderr

    book = book_of(args.book)
    data_path = data_file(book)
    anomalies_path = anomalies_file(book)
    review_dir = anomalies_path.parent / "review"

    # ---- 联网核对模式：只读写 review/，不碰 data.json ----
    if args.command in ("web-plan", "web-report"):
        data = json.loads(data_path.read_text(encoding="utf-8"))
        anomalies = []
        if anomalies_path.exists():
            anomalies = json.loads(anomalies_path.read_text(encoding="utf-8")).get("anomalies") or []
        leads_path = Path(args.leads) if args.leads else review_dir / "web-leads.json"
        if args.command == "web-report":
            code, payload = cmd_web_report(data, leads_path, review_dir)
        else:
            code, payload = cmd_web_plan(data, anomalies, review_dir, args.limit)
    else:
        report, apath = load_report(data_path, anomalies_path)
        verdict_path = apath.parent / VERDICT_FILE
        verdicts = load_verdicts(verdict_path)
        if args.command == "list":
            code, payload = cmd_list(report, verdicts, args)
        elif args.command == "show":
            code, payload = cmd_show(report, verdicts, args)
        elif args.command == "mark":
            code, payload = cmd_mark(report, verdicts, args, verdict_path)
        else:
            code, payload = cmd_stats(report, verdicts)

    if args.json:
        sys.stdout = _saved_stdout
        emit_json(f"audit {args.command}", book, code, **payload)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
