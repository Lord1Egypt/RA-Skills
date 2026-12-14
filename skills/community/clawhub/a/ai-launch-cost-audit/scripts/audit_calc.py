#!/usr/bin/env python3
"""
AI 工程上线前 10 项验收与 Token/返工总成本算账 CLI（零外部依赖）。

输入 JSON 结构参见 examples/case_01_agent_routing.json。
支持输出稳定 JSON（便于 CI/Agent 编排）或中文 Markdown 审计报告。
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CHECKLIST_SPEC = [
    ("destructive_confirm_gate", "不可逆操作硬确认门禁", 15, True),
    ("least_privilege_and_secret_isolation", "最小权限与密钥脱敏隔离", 15, True),
    ("golden_eval_set_20", "≥20 条真实业务回归验收集", 10, True),
    ("rollback_and_fallback_tested", "故障降级与回滚恢复实测", 10, True),
    ("readback_verification", "外部写入后强制状态读回核对", 10, False),
    ("budget_hard_cap", "单日/单用户预算硬熔断上限", 10, False),
    ("no_redundant_agent_layers", "已清理无增益中间审核与冗余提示词", 8, False),
    ("observability_trace", "延迟 P95 / Token / 失败分类可观测日志", 8, False),
    ("prompt_and_contract_git", "Prompt 与工具契约纳入 Git 版本受控", 7, False),
    ("exit_migration_drill", "模型/平台可替换与退出成本演练", 7, False),
]


def evaluate_project(cfg: dict[str, Any]) -> dict[str, Any]:
    """执行确定性成本核算与 10 项上线门禁评分。"""
    name = str(cfg.get("project_name", "未命名 AI 项目"))
    currency = str(cfg.get("currency", "CNY"))

    daily_req = max(0.0, float(cfg["daily_requests"]))
    avg_in = max(0.0, float(cfg["avg_input_tokens"]))
    avg_out = max(0.0, float(cfg["avg_output_tokens"]))
    cache_hit = min(1.0, max(0.0, float(cfg.get("cache_hit_rate", 0.0))))
    retry_mult = max(1.0, float(cfg.get("retry_multiplier", 1.0)))

    in_price = max(0.0, float(cfg["input_price_per_1m"]))
    out_price = max(0.0, float(cfg["output_price_per_1m"]))
    cached_price = max(0.0, float(cfg.get("cached_input_price_per_1m", in_price * 0.25)))

    pass_rate = min(1.0, max(0.0001, float(cfg.get("pass_rate", 1.0))))
    rework_cost_fail = max(0.0, float(cfg.get("human_rework_cost_per_fail", 0.0)))

    # 1. 单次请求显性 Token 成本（含缓存命中折算与重试倍率）
    uncached_in_cost = (avg_in * (1.0 - cache_hit) / 1_000_000.0) * in_price
    cached_in_cost = (avg_in * cache_hit / 1_000_000.0) * cached_price
    out_cost = (avg_out / 1_000_000.0) * out_price
    token_cost_per_req = (uncached_in_cost + cached_in_cost + out_cost) * retry_mult

    # 无缓存基线成本（用于展示缓存节省）
    baseline_no_cache_per_req = ((avg_in / 1_000_000.0) * in_price + out_cost) * retry_mult
    monthly_cache_savings = max(0.0, (baseline_no_cache_per_req - token_cost_per_req) * daily_req * 30.0)

    # 2. 月度显性与隐性返工总账
    monthly_requests = daily_req * 30.0
    monthly_token_cost = token_cost_per_req * monthly_requests
    monthly_failed = monthly_requests * (1.0 - pass_rate)
    monthly_passed = monthly_requests * pass_rate
    monthly_rework_cost = monthly_failed * rework_cost_fail
    monthly_total_cost = monthly_token_cost + monthly_rework_cost

    cost_per_verified_output = (monthly_total_cost / monthly_passed) if monthly_passed > 0 else 0.0
    rework_share_pct = (monthly_rework_cost / monthly_total_cost * 100.0) if monthly_total_cost > 0 else 0.0

    # 3. 10 项验收评分与红线检查
    checks_input = cfg.get("checklist", {})
    total_score = 0
    blockers_failed: list[str] = []
    non_blockers_failed: list[str] = []
    item_results = []

    for key, label, weight, is_blocker in CHECKLIST_SPEC:
        passed = bool(checks_input.get(key, False))
        if passed:
            total_score += weight
        else:
            if is_blocker:
                blockers_failed.append(label)
            else:
                non_blockers_failed.append(label)
        item_results.append({
            "key": key,
            "label": label,
            "weight": weight,
            "is_blocker": is_blocker,
            "passed": passed,
        })

    if blockers_failed:
        verdict = "BLOCKED"
        verdict_zh = "禁止上线（存在一票否决红线未通过）"
    elif total_score < 80 or rework_share_pct > 40.0:
        verdict = "CONDITIONAL"
        verdict_zh = "限流灰度（仅允许 mode: observe 观察模式或小流量对照）"
    else:
        verdict = "READY"
        verdict_zh = "允许放量（持续监控 72h 合格单价与停扩线）"

    return {
        "project_name": name,
        "currency": currency,
        "cost_summary": {
            "monthly_requests": round(monthly_requests, 2),
            "token_cost_per_request": round(token_cost_per_req, 6),
            "monthly_token_cost": round(monthly_token_cost, 2),
            "monthly_cache_savings": round(monthly_cache_savings, 2),
            "monthly_rework_cost": round(monthly_rework_cost, 2),
            "monthly_total_cost": round(monthly_total_cost, 2),
            "cost_per_verified_output": round(cost_per_verified_output, 4),
            "rework_share_pct": round(rework_share_pct, 2),
            "pass_rate_pct": round(pass_rate * 100.0, 2),
        },
        "audit_summary": {
            "score": total_score,
            "max_score": 100,
            "verdict": verdict,
            "verdict_zh": verdict_zh,
            "blockers_failed": blockers_failed,
            "non_blockers_failed": non_blockers_failed,
            "items": item_results,
        },
    }


def render_markdown(res: dict[str, Any]) -> str:
    c = res["cost_summary"]
    a = res["audit_summary"]
    cur = res["currency"]
    lines = [
        f"# AI 工程上线审计与总成本报告：{res['project_name']}",
        "",
        f"- **最终裁定**：`{a['verdict']}` — {a['verdict_zh']}",
        f"- **上线验收得分**：`{a['score']} / {a['max_score']}`",
        "",
        "## 一、显性 Token 账单 vs 隐性返工总账（30 天）",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 月度总调用量 | {c['monthly_requests']:,.0f} 次 |",
        f"| 单次显性 Token 成本 | {cur} {c['token_cost_per_request']:.6f} |",
        f"| 月度显性 Token 费用 | {cur} {c['monthly_token_cost']:,.2f} |",
        f"| 缓存命中每月节省 | {cur} {c['monthly_cache_savings']:,.2f} |",
        f"| 月度人工复核/返工隐性成本 | {cur} {c['monthly_rework_cost']:,.2f}（占比 **{c['rework_share_pct']:.1f}%**） |",
        f"| **月度全链路总成本** | **{cur} {c['monthly_total_cost']:,.2f}** |",
        f"| **每合格产出真实单价（合格率 {c['pass_rate_pct']:.1f}%）** | **{cur} {c['cost_per_verified_output']:.4f}** |",
        "",
        "## 二、10 项上线硬护栏核查明细",
        "",
        "| 检查项 | 权重 | 一票否决 | 状态 |",
        "|---|---:|:---:|:---:|",
    ]
    for it in a["items"]:
        mark = "通过" if it["passed"] else ("**阻断未过**" if it["is_blocker"] else "待补齐")
        blk = "是" if it["is_blocker"] else "否"
        lines.append(f"| {it['label']} | {it['weight']} | {blk} | {mark} |")

    if a["blockers_failed"]:
        lines.extend(["", "### 必须立即修复的阻断红线", ""])
        for b in a["blockers_failed"]:
            lines.append(f"- [ ] {b}")
    if c["rework_share_pct"] > 40.0:
        lines.extend([
            "",
            "### 隐性返工预警",
            f"- 当前人工返工成本占总成本 **{c['rework_share_pct']:.1f}%**（已超过 40% 警戒线），优先提升首轮合格率与自动化验收，而非盲目更换更低价模型。",
        ])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="AI 工程上线前 10 项验收与 Token 成本算账工具")
    parser.add_argument("--input", required=True, help="项目配置 JSON 路径")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="输出格式")
    args = parser.parse_args()

    cfg = json.loads(Path(args.input).read_text(encoding="utf-8"))
    res = evaluate_project(cfg)
    if args.format == "markdown":
        print(render_markdown(res))
    else:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
