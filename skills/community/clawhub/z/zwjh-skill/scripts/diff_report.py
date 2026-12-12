# -*- coding: utf-8 -*-
"""
记忆 diff 报告（v2.7）—— 任意两个时间点之间的新增/修改/遗忘清单。

数据源：versions 快照链（按 ts 索引区间扫描）
输出：HTML 单文件（内联 CSS，无外部依赖），落盘到用户目录
      ~/.workbuddy/memory/zwjh_store/output/，不进 skill 仓库（死规则13）
按实体过滤：evidence_json / raw_text LIKE 过滤
"""

from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path

from . import config, store

OP_LABELS = {
    "deposit": "新增",
    "modify": "修改",
    "conflict": "修改",
    "forget": "遗忘",
    "rollback": "回滚",
}


def _to_ts(value: str, end: bool = False) -> str:
    """把 YYYY-MM-DD 补全为可比较的 ISO 时间戳。"""
    if not value:
        return "" if not end else "9999-12-31T23:59:59"
    if len(value) == 10:
        return value + ("T23:59:59" if end else "T00:00:00")
    return value


def compute_diff(from_ts: str, to_ts: str,
                 entity_name: str | None = None) -> dict:
    """
    扫描版本链区间，归类为新增/修改/遗忘三类。
    同一 memory_id 取区间内最后一个操作作为其最终状态。
    """
    lo, hi = _to_ts(from_ts), _to_ts(to_ts, end=True)
    rows = store.scan_versions(lo, hi, entity_name=entity_name)

    # 每个记忆在区间内的快照（按版本升序）
    by_mem: dict[int, list[dict]] = {}
    for r in rows:
        by_mem.setdefault(r["memory_id"], []).append(r)

    # 一次性查出区间开始前已存在的记忆（避免逐条查询，保障万条规模性能）
    conn = store.get_conn()
    existed_before = {
        r["memory_id"] for r in conn.execute(
            "SELECT DISTINCT memory_id FROM versions WHERE ts<?", (lo,)
        ).fetchall()
    }

    added, modified, forgotten = [], [], []
    for mid, snaps in by_mem.items():
        snaps.sort(key=lambda x: x["version"])
        last = snaps[-1]
        item = {
            "memory_id": mid,
            "version": last["version"],
            "ts": last["ts"],
            "op": last["op"],
            "actor": last.get("actor"),
            "namespace": last.get("namespace"),
            "raw_text": last.get("raw_text") or "",
            "evidence": _parse_evidence(last.get("evidence_json")),
            "operations_in_range": [s["op"] for s in snaps],
        }
        if last["op"] == "forget":
            # 最终状态为遗忘 → 删
            item["op"] = "forget"
            forgotten.append(item)
        elif mid not in existed_before and any(s["op"] == "deposit" for s in snaps):
            # 区间内新建（即便后续又改过）→ 增
            item["op"] = "deposit"
            added.append(item)
        else:
            # 区间前已存在，区间内被改 → 改
            modified.append(item)

    return {
        "meta": {
            "from": from_ts or "起始",
            "to": to_ts or "现在",
            "entity": entity_name or "全部实体",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "total_snapshots_scanned": len(rows),
        },
        "added": added,
        "modified": modified,
        "forgotten": forgotten,
        "summary": {
            "added": len(added),
            "modified": len(modified),
            "forgotten": len(forgotten),
            "total": len(added) + len(modified) + len(forgotten),
        },
    }


def _parse_evidence(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": str(raw)[:200]}


def render_html(diff: dict) -> str:
    """渲染为 HTML 单文件（内联样式，零外部依赖）。"""
    m = diff["meta"]
    s = diff["summary"]

    def section(title: str, items: list[dict], cls: str) -> str:
        if not items:
            return f'<section class="{cls}"><h2>{title} <span class="cnt">0</span></h2><p class="empty">无</p></section>'
        cards = []
        for it in items:
            ev = it.get("evidence") or {}
            ev_html = ""
            if ev:
                ev_html = '<div class="ev">' + html.escape(
                    json.dumps(ev, ensure_ascii=False))[:500] + '</div>'
            cards.append(
                f'<div class="card">'
                f'<div class="meta">#{it["memory_id"]} · v{it["version"]} · '
                f'{html.escape(str(it["ts"]))} · {html.escape(str(it.get("actor") or "self"))}</div>'
                f'<div class="txt">{html.escape(it["raw_text"][:400])}</div>'
                f'{ev_html}</div>'
            )
        return (f'<section class="{cls}"><h2>{title} '
                f'<span class="cnt">{len(items)}</span></h2>'
                + "".join(cards) + '</section>')

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>记忆 diff 报告 {html.escape(m['from'])} → {html.escape(m['to'])}</title>
<style>
body{{font-family:-apple-system,'Segoe UI','Microsoft YaHei',sans-serif;background:#f6f7fb;color:#222;margin:0;padding:32px}}
.wrap{{max-width:960px;margin:0 auto}}
h1{{font-size:24px;margin:0 0 8px}}
.sub{{color:#667;margin-bottom:24px;font-size:14px}}
.summary{{display:flex;gap:12px;margin-bottom:28px}}
.box{{flex:1;background:#fff;border-radius:10px;padding:16px;box-shadow:0 1px 4px #0001;text-align:center}}
.box b{{font-size:28px;display:block}}
.box.add b{{color:#2a9d5b}} .box.mod b{{color:#e08e0b}} .box.del b{{color:#d64545}}
section{{background:#fff;border-radius:10px;padding:20px;margin-bottom:18px;box-shadow:0 1px 4px #0001}}
h2{{font-size:18px;margin:0 0 14px;border-left:4px solid #557;padding-left:10px}}
.cnt{{color:#889;font-size:14px;font-weight:normal}}
.add h2{{border-color:#2a9d5b}} .mod h2{{border-color:#e08e0b}} .del h2{{border-color:#d64545}}
.card{{border:1px solid #e8e8ee;border-radius:8px;padding:12px 14px;margin-bottom:10px}}
.meta{{color:#889;font-size:12px;margin-bottom:6px}}
.txt{{font-size:14px;line-height:1.6;white-space:pre-wrap;word-break:break-word}}
.ev{{margin-top:8px;background:#f8f8fb;border-radius:6px;padding:8px;font-size:12px;color:#556}}
.empty{{color:#99a;font-size:14px}}
footer{{text-align:center;color:#99a;font-size:12px;margin-top:24px}}
</style></head><body><div class="wrap">
<h1>记忆 diff 报告</h1>
<div class="sub">区间：{html.escape(str(m['from']))} → {html.escape(str(m['to']))} · 实体：{html.escape(str(m['entity']))} · 扫描快照 {m['total_snapshots_scanned']} 条 · 生成于 {html.escape(m['generated_at'])}</div>
<div class="summary">
<div class="box add"><b>{s['added']}</b>新增</div>
<div class="box mod"><b>{s['modified']}</b>修改</div>
<div class="box del"><b>{s['forgotten']}</b>遗忘</div>
</div>
{section('新增记忆', diff['added'], 'add')}
{section('修改记忆', diff['modified'], 'mod')}
{section('遗忘记忆', diff['forgotten'], 'del')}
<footer>zwjh-skill 记忆时间机器 · 本地生成 · 数据不出本机</footer>
</div></body></html>"""


def generate_report(from_ts: str = "", to_ts: str = "",
                    entity_name: str | None = None,
                    output_path: str | None = None) -> dict:
    """生成 diff 报告并写入 HTML 文件（默认落用户目录，不进仓库）。"""
    diff = compute_diff(from_ts, to_ts, entity_name=entity_name)
    html_text = render_html(diff)
    if output_path:
        p = Path(output_path).expanduser()
    else:
        out_dir = config.ZWJH_DIR / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        p = out_dir / f"memory_diff_{stamp}.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html_text, encoding="utf-8")
    return {
        "ok": True,
        "path": str(p),
        "summary": diff["summary"],
        "meta": diff["meta"],
    }


if __name__ == "__main__":
    r = generate_report()
    print(json.dumps(r, ensure_ascii=False, indent=2))
