#!/usr/bin/env python3
"""多平台 24h / 72h 内容与轻量商品 RSI 幂等复盘与自动裁定引擎（rsi_72h_judge.py）。

100% 本地离线、零外部依赖：
- 支持标准 CSV 或 JSONL 回流数据导入；
- 支持按 (channel, content_id, window_hours) 自动幂等去重持久化本地账本；
- 按可自定义的分轨平台阈值自动输出 SCALE / ITERATE / OBSERVING_24H / KILL / INSUFFICIENT_DATA 五级裁定与按钩子类型（hook_type）归因权重建议。
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def normalize_channel(raw: str, aliases: dict[str, str]) -> str:
    key = raw.strip().lower()
    return aliases.get(key, key)


def parse_int(val: Any, default: int = 0) -> int:
    try:
        if val is None or str(val).strip() == "":
            return default
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return default


def load_input_rows(input_path: Path) -> list[dict[str, Any]]:
    """读取 CSV 或 JSONL 格式的多端数据回流记录。"""
    suffix = input_path.suffix.lower()
    rows: list[dict[str, Any]] = []
    if suffix == ".csv":
        with input_path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                if not any(str(v or "").strip() for v in row.values()):
                    continue
                rows.append(dict(row))
    elif suffix in {".jsonl", ".ndjson"}:
        for line in input_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s:
                rows.append(json.loads(s))
    elif suffix == ".json":
        data = json.loads(input_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            rows.extend(data)
        elif isinstance(data, dict) and isinstance(data.get("records"), list):
            rows.extend(data["records"])
    else:
        raise ValueError(f"不支持的输入格式（仅支持 .csv / .jsonl / .json）：{input_path}")
    return rows


def normalize_row(raw: dict[str, Any], aliases: dict[str, str]) -> dict[str, Any]:
    """统一字段命名，兼容扁平 CSV 与嵌套 metrics JSONL。"""
    m = raw.get("metrics") if isinstance(raw.get("metrics"), dict) else raw
    ch = normalize_channel(str(raw.get("channel") or raw.get("platform") or "unknown"), aliases)
    cid = str(raw.get("content_id") or raw.get("id") or raw.get("hook_id") or raw.get("title") or "").strip()
    win = parse_int(raw.get("window_hours"), 72)
    return {
        "channel": ch,
        "content_id": cid,
        "title": str(raw.get("title") or cid).strip(),
        "hook_type": str(raw.get("hook_type") or "unspecified").strip(),
        "published_at": str(raw.get("published_at") or "").strip(),
        "window_hours": win,
        "impressions": parse_int(m.get("impressions") or m.get("plays") or m.get("views"), 0),
        "saves_or_shares": parse_int(m.get("saves_or_shares") or m.get("bookmarks_or_shares") or m.get("saves"), 0),
        "likes": parse_int(m.get("likes"), 0),
        "leads": parse_int(m.get("leads") or m.get("dm_or_comment_leads"), 0),
        "paid_orders": parse_int(m.get("paid_orders") or m.get("paid_intents"), 0),
    }


def merge_ledger_idempotent(
    existing_rows: list[dict[str, Any]],
    incoming_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int, int]:
    """按 (channel, content_id, window_hours) 幂等去重合并，返回 (全量列表, 新增条数, 跳过重复条数)。"""
    seen: set[tuple[str, str, int]] = set()
    merged: list[dict[str, Any]] = []
    for r in existing_rows:
        k = (r["channel"], r["content_id"], int(r["window_hours"]))
        if k not in seen:
            seen.add(k)
            merged.append(r)

    added = 0
    skipped = 0
    for r in incoming_rows:
        k = (r["channel"], r["content_id"], int(r["window_hours"]))
        if k in seen:
            skipped += 1
            continue
        seen.add(k)
        merged.append(r)
        added += 1
    return merged, added, skipped


def judge_row(row: dict[str, Any], thresholds_cfg: dict[str, Any]) -> dict[str, Any]:
    """按平台专属阈值执行确定性 5 级 RSI 裁定。"""
    channels = thresholds_cfg.get("channels", {})
    ch = row["channel"]
    cfg = channels.get(ch)

    imp = row["impressions"]
    saves = row["saves_or_shares"]
    leads = row["leads"]
    paid = row["paid_orders"]
    win = row["window_hours"]

    if cfg is None:
        # 通用保底规则
        mature_h = 72
        if leads >= 3 or (imp >= 1000 and saves >= 15):
            verdict = "SCALE"
            reason = f"通用渠道达标（曝光 {imp}，赞藏转发 {saves}，线索 {leads}）"
            action = "复制同母题切口放大分发"
        elif win < mature_h:
            verdict = "OBSERVING_24H"
            reason = f"观测窗 {win}h 未满 {mature_h}h（曝光 {imp}）"
            action = "等待满 72h 后复跑终裁"
        elif imp >= 500 and saves <= 2 and leads == 0:
            verdict = "KILL"
            reason = f"满 {win}h 曝光 {imp} 但互动与线索归零，判定切口无效"
            action = "停追同方向，切换高反差实测母题"
        else:
            verdict = "ITERATE"
            reason = f"满 {win}h 有初步反馈但未破放量线（曝光 {imp}，赞藏 {saves}）"
            action = "保留痛点仅换标题与首帧钩子复测 1 轮"
    elif ch == "skill_store":
        mature_h = int(cfg.get("mature_hours", 168))
        conv = round(paid / imp, 4) if imp > 0 else 0.0
        if paid >= int(cfg.get("scale_min_paid", 8)) or (
            imp >= int(cfg.get("scale_min_uv", 300)) and conv >= float(cfg.get("scale_min_conv_rate", 0.025))
        ):
            verdict = "SCALE"
            reason = f"Skill 商店达放量线（UV {imp}，转化 {paid} 单，转化率 {conv:.1%}）"
            action = "扩充规则库并联动高流量内容矩阵持续放大导流"
        elif win >= mature_h and imp >= int(cfg.get("kill_min_uv", 300)) and paid <= int(cfg.get("kill_max_paid", 1)):
            verdict = "KILL"
            reason = f"满 {win}h UV 达 {imp} 但转化仅 {paid} 单，转化不足止损"
            action = "停止额外推广，脚本转内部自用并切换下一 SKU"
        elif win < 72 and paid < 3:
            verdict = "OBSERVING_24H"
            reason = f"商店早期观测窗（{win}h，UV {imp}，成交 {paid} 单），待满 7 天终裁"
            action = "持续记录自然搜索与内容引流成交"
        else:
            verdict = "ITERATE"
            reason = f"商店已有初步买单/浏览信号（{win}h，UV {imp}，成交 {paid} 单）"
            action = "优化首图终端对比图与卖点卡片复测 1 周"
    else:
        mature_h = int(cfg.get("mature_hours", 72))
        scale_imp = int(cfg.get("scale_min_impressions", 500))
        scale_saves = int(cfg.get("scale_min_saves_or_shares", 10))
        scale_leads = int(cfg.get("scale_min_leads", 3))

        if leads >= scale_leads or (imp >= scale_imp and saves >= scale_saves):
            verdict = "SCALE"
            reason = f"{cfg['label']} 达放量线（曝光 {imp}，收藏/转发 {saves}，线索 {leads}）"
            action = "提高该钩子权重，下周连追同类硬数据实测或挂工具转化"
        elif win < mature_h:
            verdict = "OBSERVING_24H"
            reason = f"{cfg['label']} 观测窗 {win}h 未满 {mature_h}h（曝光 {imp}，收藏/转发 {saves}）"
            action = f"禁止提前误杀，满 {mature_h}h 回填最新数据再复跑裁定"
        else:
            # 区分冷启低曝光淘汰型（如抖音/B站）与高曝光低互动淘汰型（如小红书/X/公众号）
            kill_max_imp = cfg.get("kill_max_impressions")
            kill_min_imp = cfg.get("kill_min_impressions")
            kill_max_saves = int(cfg.get("kill_max_saves_or_shares", 0))
            kill_max_leads = int(cfg.get("kill_max_leads", 0))

            is_kill = False
            if kill_max_imp is not None and imp <= int(kill_max_imp) and saves <= kill_max_saves and leads <= kill_max_leads:
                is_kill = True
                reason = f"{cfg['label']} 满 {win}h 仍未破基础冷启池且零互动（曝光 {imp}，收藏/转发 {saves}，线索 {leads}）"
            elif kill_min_imp is not None and imp >= int(kill_min_imp) and saves <= kill_max_saves and leads <= kill_max_leads:
                is_kill = True
                reason = f"{cfg['label']} 满 {win}h 曝光已达 {imp}，但收藏/转发仅 {saves} 且 0 线索，判定痛点不成立"

            if is_kill:
                verdict = "KILL"
                action = "立即淘汰该选题/切口，记录反例避免下周重复内耗"
            elif kill_min_imp is not None and imp < int(kill_min_imp) and saves == 0 and leads == 0:
                verdict = "INSUFFICIENT_DATA"
                reason = f"{cfg['label']} 曝光仅 {imp}（不足最低判断样本 {kill_min_imp}），防误杀"
                action = "核查封面/发布时间或做一次二次分发补足样本量"
            else:
                verdict = "ITERATE"
                reason = f"{cfg['label']} 满 {win}h 有正向互动但未破放量线（曝光 {imp}，收藏/转发 {saves}，线索 {leads}）"
                action = "保留核心母题，单变量优化首图对比或标题钩子复测 1 轮"

    return {
        **row,
        "channel_label": cfg["label"] if cfg else ch,
        "verdict": verdict,
        "reason": reason,
        "next_action": action,
    }


def summarize_by_hook(judged: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按钩子类型汇总表现，输出下周选题权重建议。"""
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in judged:
        groups.setdefault(item["hook_type"], []).append(item)

    summary: list[dict[str, Any]] = []
    for hook, items in sorted(groups.items()):
        n = len(items)
        scale_n = sum(1 for x in items if x["verdict"] == "SCALE")
        kill_n = sum(1 for x in items if x["verdict"] == "KILL")
        avg_imp = round(sum(x["impressions"] for x in items) / n, 1)
        total_leads = sum(x["leads"] for x in items)
        total_paid = sum(x["paid_orders"] for x in items)

        if scale_n > 0 and kill_n == 0:
            weight_advice = "加权放量（+20% 排期占比）"
        elif kill_n >= max(1, n // 2) and scale_n == 0:
            weight_advice = "降权止损（暂停该方向新选题）"
        else:
            weight_advice = "保持观察 / 单变量微调钩子"

        summary.append(
            {
                "hook_type": hook,
                "count": n,
                "scale_count": scale_n,
                "kill_count": kill_n,
                "avg_impressions": avg_imp,
                "total_leads": total_leads,
                "total_paid_orders": total_paid,
                "weight_advice": weight_advice,
            }
        )
    summary.sort(key=lambda x: (-x["scale_count"], x["kill_count"], -x["avg_impressions"]))
    return summary


def render_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        "# 多平台 72h RSI 自动复盘与裁定报告（`rsi_72h_judge`）",
        "",
        f"- **生成时间**：`{report['generated_at']}` | **阈值配置**：`{report['ruleset']}`",
        f"- **台账统计**：本次导入新增 `{s['added_rows']}` 条 / 幂等去重跳过 `{s['skipped_duplicates']}` 条 | 有效裁定总计 **`{s['total_records']}`** 条",
        f"- **裁定分布**：🟢 `SCALE` **`{s['scale']}`** | 🟡 `ITERATE` **`{s['iterate']}`** | 🔵 `OBSERVING_24H` **`{s['observing']}`** | 🔴 `KILL` **`{s['kill']}`** | ⚪ `INSUFFICIENT_DATA` **`{s['insufficient']}`**",
        "",
        "## 一、逐条作品/商品 RSI 裁定表",
        "",
        "| 渠道 | 标题 / 标的 | 窗口 | 曝光/UV | 收藏/转发 | 线索 | 买单 | 裁定 | 依据与下一步动作 |",
        "|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    badge_map = {
        "SCALE": "🟢 SCALE",
        "ITERATE": "🟡 ITERATE",
        "OBSERVING_24H": "🔵 OBSERVING_24H",
        "KILL": "🔴 KILL",
        "INSUFFICIENT_DATA": "⚪ INSUFFICIENT_DATA",
    }
    for r in report["judged_records"]:
        lines.append(
            f"| {r['channel_label']} | {r['title']} | {r['window_hours']}h | {r['impressions']} | {r['saves_or_shares']} | {r['leads']} | {r['paid_orders']} | **{badge_map[r['verdict']]}** | {r['reason']}；建议：{r['next_action']} |"
        )

    lines.extend(
        [
            "",
            "## 二、按钩子类型（`hook_type`）归因与下周排期权重处方",
            "",
            "| 钩子类型 | 样本数 | SCALE | KILL | 均曝光 | 线索 | 买单 | 下周权重建议 |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for h in report["by_hook_type"]:
        lines.append(
            f"| `{h['hook_type']}` | {h['count']} | {h['scale_count']} | {h['kill_count']} | {h['avg_impressions']} | {h['total_leads']} | {h['total_paid_orders']} | {h['weight_advice']} |"
        )

    lines.extend(
        [
            "",
            "---",
            f"> **合规免责声明**：{report['disclaimer']}",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    base_rules = Path(__file__).resolve().parent.parent / "rules"
    parser = argparse.ArgumentParser(
        prog="rsi_72h_judge.py",
        description="多平台 24h / 72h 幂等数据回流台账与 SCALE/ITERATE/KILL 自动裁定 CLI。",
    )
    parser.add_argument("--input", required=True, help="回流数据文件路径（支持 .csv / .jsonl / .json）")
    parser.add_argument("--thresholds", default=str(base_rules / "platform_thresholds_default.json"))
    parser.add_argument("--ledger", default=None, help="可选：持久化本地幂等 JSONL 账本路径")
    parser.add_argument("--format", choices=["markdown", "md", "json"], default="markdown")
    parser.add_argument("--output", default=None, help="可选：报告落盘路径")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        print(f"错误：输入回流文件不存在：{input_path}", file=sys.stderr)
        return 1

    thresholds_cfg = load_json(Path(args.thresholds).resolve())
    aliases = thresholds_cfg.get("channel_aliases", {})

    incoming = [normalize_row(r, aliases) for r in load_input_rows(input_path)]
    existing: list[dict[str, Any]] = []
    ledger_path = Path(args.ledger).resolve() if args.ledger else None
    if ledger_path and ledger_path.is_file():
        for ln in ledger_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                existing.append(normalize_row(json.loads(ln), aliases))

    merged, added, skipped = merge_ledger_idempotent(existing, incoming)
    if ledger_path:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in merged) + ("\n" if merged else ""),
            encoding="utf-8",
        )

    judged = [judge_row(r, thresholds_cfg) for r in merged]
    verdict_order = {"SCALE": 0, "ITERATE": 1, "OBSERVING_24H": 2, "INSUFFICIENT_DATA": 3, "KILL": 4}
    judged.sort(key=lambda x: (verdict_order.get(x["verdict"], 9), -x["impressions"]))

    report = {
        "schema_version": "1.0.0",
        "tool": "multiplatform-rsi-sanitize-kit/rsi_72h_judge",
        "ruleset": thresholds_cfg.get("ruleset_name", "platform-thresholds-default-v1"),
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "summary": {
            "added_rows": added,
            "skipped_duplicates": skipped,
            "total_records": len(judged),
            "scale": sum(1 for x in judged if x["verdict"] == "SCALE"),
            "iterate": sum(1 for x in judged if x["verdict"] == "ITERATE"),
            "observing": sum(1 for x in judged if x["verdict"] == "OBSERVING_24H"),
            "kill": sum(1 for x in judged if x["verdict"] == "KILL"),
            "insufficient": sum(1 for x in judged if x["verdict"] == "INSUFFICIENT_DATA"),
        },
        "judged_records": judged,
        "by_hook_type": summarize_by_hook(judged),
        "disclaimer": "本工具为纯本地离线复盘数据分析工具，不自动抓取或登录任何第三方平台，默认平台阈值仅供起步参考，不承诺内容爆款或流量增长。",
    }

    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report)
    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(rendered + "\n", encoding="utf-8")

    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
