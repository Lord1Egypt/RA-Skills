#!/usr/bin/env python3
"""
AI Agent Context-Compaction & Multi-Agent Memory Planner
Zero-dependency, 100% offline Python 3.10+ LLM systems architecture planner using exact Decimal math.
Simulates multi-agent context growth, compaction triggers, and prompt-caching USD savings,
audits architectures against 6 deterministic rules (MEM-001 to MEM-006), and outputs Markdown/JSON reports.
"""

from __future__ import annotations

import argparse
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import pathlib
import sys
import tempfile
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
MILLION = Decimal("1000000")
THOUSAND = Decimal("1000")
CENT = Decimal("0.01")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_architecture() -> Dict[str, Any]:
    return {
        "architecture_name": "Vexora Multi-Agent Autonomous Engineering Swarm",
        "model_context_window_tokens": 128000,
        "compaction_trigger_pct": "90.0",
        "price_per_1m_input_tokens_usd": "3.00",
        "cached_input_discount_pct": "90.0",
        "system_prompt_tokens": 3500,
        "tool_definitions_tokens": 4500,
        "prompt_caching_enabled": False,
        "memory_tiers": {
            "working_memory_max_tokens": 32000,
            "episodic_summary_tokens": 4000,
            "semantic_vector_top_k": 6,
            "semantic_chunk_tokens": 400,
            "ttl_eviction_enabled": False,
            "pii_redaction_before_persist": False,
        },
        "agents": [
            {
                "agent_id": "coordinator",
                "role": "Lead Orchestrator",
                "turns_per_session": 35,
                "avg_turn_tokens": 1400,
                "tool_output_tokens_per_turn": 2800,
                "shares_raw_history_with_peers": True,
            },
            {
                "agent_id": "coder_worker",
                "role": "Implementation Agent",
                "turns_per_session": 20,
                "avg_turn_tokens": 1200,
                "tool_output_tokens_per_turn": 2200,
                "shares_raw_history_with_peers": False,
            },
        ],
    }


def plan_context_memory(data: Dict[str, Any]) -> Dict[str, Any]:
    arch_name = str(data.get("architecture_name", "Unnamed Multi-Agent System"))
    ctx_window = max(4096, int(data.get("model_context_window_tokens") or 128000))
    trigger_pct = to_dec(data.get("compaction_trigger_pct", "75.0"))
    price_1m = to_dec(data.get("price_per_1m_input_tokens_usd", "3.00"))
    cache_disc_pct = to_dec(data.get("cached_input_discount_pct", "90.0"))
    sys_tokens = max(0, int(data.get("system_prompt_tokens") or 0))
    tool_def_tokens = max(0, int(data.get("tool_definitions_tokens") or 0))
    caching_enabled = bool(data.get("prompt_caching_enabled", False))

    tiers = data.get("memory_tiers", {})
    working_max = max(2000, int(tiers.get("working_memory_max_tokens") or 24000))
    episodic_tokens = max(500, int(tiers.get("episodic_summary_tokens") or 3000))
    sem_top_k = max(0, int(tiers.get("semantic_vector_top_k") or 5))
    sem_chunk_tok = max(0, int(tiers.get("semantic_chunk_tokens") or 400))
    ttl_enabled = bool(tiers.get("ttl_eviction_enabled", False))
    pii_redact = bool(tiers.get("pii_redaction_before_persist", False))

    agents: List[Dict[str, Any]] = data.get("agents", [])

    static_prefix = sys_tokens + tool_def_tokens
    semantic_budget = sem_top_k * sem_chunk_tok
    static_overhead_pct = q2((Decimal(static_prefix) / Decimal(ctx_window)) * HUNDRED)
    compaction_threshold_tokens = int((Decimal(ctx_window) * (trigger_pct / HUNDRED)).to_integral_value())

    # Simulate each agent's uncompacted vs compacted+cached session token spend
    agent_reports: List[Dict[str, Any]] = []
    total_uncompacted_input_tokens = 0
    total_optimized_input_tokens = 0
    total_uncompacted_cost_1k = ZERO
    total_optimized_cost_1k = ZERO

    raw_share_agents: List[str] = []
    bloated_tool_agents: List[str] = []
    overflow_agents: List[str] = []

    for ag in agents:
        aid = str(ag.get("agent_id", "agent"))
        role = str(ag.get("role", "Worker"))
        turns = max(1, int(ag.get("turns_per_session") or 10))
        avg_turn = max(100, int(ag.get("avg_turn_tokens") or 800))
        tool_out = max(0, int(ag.get("tool_output_tokens_per_turn") or 500))
        shares_raw = bool(ag.get("shares_raw_history_with_peers", False))

        if shares_raw:
            raw_share_agents.append(aid)
        if tool_out > 2500:
            bloated_tool_agents.append(f"{aid} ({tool_out} tok/turn)")

        step_tokens = avg_turn + tool_out
        # Uncompacted turn-by-turn cumulative input tokens
        uncomp_session_tokens = 0
        peak_uncomp = static_prefix
        overflow_turn: Optional[int] = None

        for t in range(1, turns + 1):
            curr = static_prefix + semantic_budget + (t * step_tokens)
            uncomp_session_tokens += curr
            if curr > peak_uncomp:
                peak_uncomp = curr
            if overflow_turn is None and curr > ctx_window:
                overflow_turn = t

        if peak_uncomp > ctx_window and trigger_pct > Decimal("80.00"):
            overflow_agents.append(f"{aid} (peak {peak_uncomp:,} > {ctx_window:,})")

        # Optimized (Compacted working memory + rolling episodic summary + 90% cached prefix)
        comp_session_billable_equiv = ZERO
        comp_session_raw_tokens = 0
        comp_events = 0
        rolling_working = 0
        cap_working = min(working_max, max(4000, int(ctx_window * 0.45)))

        for t in range(1, turns + 1):
            # Cap per-turn tool output at 1500 tokens in optimized plan
            opt_step = avg_turn + min(tool_out, 1500)
            rolling_working += opt_step
            if rolling_working > cap_working:
                comp_events += 1
                rolling_working = int(cap_working * 0.35)
            dynamic_tok = semantic_budget + episodic_tokens + rolling_working
            comp_session_raw_tokens += static_prefix + dynamic_tok
            # Prefix billed at discounted cache rate (turn 1 full, turns 2..N cached)
            if t == 1:
                prefix_equiv = Decimal(static_prefix)
            else:
                prefix_equiv = Decimal(static_prefix) * ((HUNDRED - cache_disc_pct) / HUNDRED)
            comp_session_billable_equiv += prefix_equiv + Decimal(dynamic_tok)

        uncomp_cost_1k = q2((Decimal(uncomp_session_tokens) / MILLION) * price_1m * THOUSAND)
        opt_cost_1k = q2((comp_session_billable_equiv / MILLION) * price_1m * THOUSAND)

        total_uncompacted_input_tokens += uncomp_session_tokens
        total_optimized_input_tokens += comp_session_raw_tokens
        total_uncompacted_cost_1k += uncomp_cost_1k
        total_optimized_cost_1k += opt_cost_1k

        agent_reports.append(
            {
                "agent_id": aid,
                "role": role,
                "turns_per_session": turns,
                "peak_uncompacted_tokens": peak_uncomp,
                "overflow_turn": overflow_turn,
                "compaction_events_needed": comp_events,
                "uncompacted_cost_per_1k_sessions_usd": str(uncomp_cost_1k),
                "optimized_cost_per_1k_sessions_usd": str(opt_cost_1k),
            }
        )

    savings_1k = q2(max(ZERO, total_uncompacted_cost_1k - total_optimized_cost_1k))
    savings_pct = (
        q2((savings_1k / total_uncompacted_cost_1k) * HUNDRED)
        if total_uncompacted_cost_1k > ZERO
        else ZERO
    )

    # 6 Context & Memory Architecture Rules (MEM-001 to MEM-006)
    findings: List[Finding] = []

    if overflow_agents:
        findings.append(
            Finding(
                rule_id="MEM-001",
                severity="CRITICAL",
                penalty=25,
                title="Uncompacted Context-Window Overflow Risk",
                detail=f"Agents exceed {ctx_window:,}-token window with unsafe compaction trigger ({q2(trigger_pct)}%): {', '.join(overflow_agents)}.",
                recommendation="Lower compaction_trigger_pct to 65-75% and summarize older turns into Tier 2 episodic memory before hitting 80%.",
            )
        )

    if raw_share_agents:
        findings.append(
            Finding(
                rule_id="MEM-002",
                severity="HIGH",
                penalty=15,
                title="Raw History Broadcast Across Peer Subagents",
                detail=f"Agents broadcast full raw transcripts to peers: {', '.join(raw_share_agents)}.",
                recommendation="Pass only structured task briefs + compact artifact pointers between subagents instead of raw message histories.",
            )
        )

    if not pii_redact:
        findings.append(
            Finding(
                rule_id="MEM-003",
                severity="HIGH",
                penalty=15,
                title="Missing PII Redaction Before Memory Persistence",
                detail="pii_redaction_before_persist is False; sensitive user/customer data may leak into long-term episodic or vector stores.",
                recommendation="Run deterministic regex/NER PII scrubbing before writing any summary or embedding to persistent memory.",
            )
        )

    if not caching_enabled and static_prefix >= 2000:
        findings.append(
            Finding(
                rule_id="MEM-004",
                severity="MEDIUM",
                penalty=10,
                title="Prompt Caching Disabled on Heavy Static Prefix",
                detail=f"Static prefix ({static_prefix:,} tokens) is re-billed at full rate every turn because prompt_caching_enabled is False.",
                recommendation="Enable provider prompt caching with stable system + tool prefix ordering to cut static-token spend by up to 90%.",
            )
        )

    bloat_notes: List[str] = []
    if bloated_tool_agents:
        bloat_notes.append(f"high tool outputs (>2,500 tok/turn): {', '.join(bloated_tool_agents)}")
    if static_overhead_pct > Decimal("25.00"):
        bloat_notes.append(f"static prefix consumes {static_overhead_pct}% of context window (>25% cap)")
    if bloat_notes:
        findings.append(
            Finding(
                rule_id="MEM-005",
                severity="MEDIUM",
                penalty=10,
                title="Tool-Output or Static-Prefix Context Bloat",
                detail="; ".join(bloat_notes).capitalize() + ".",
                recommendation="Truncate/spill large tool outputs to scratch files with head/tail summaries and lazy-load rarely used tool schemas.",
            )
        )

    if not ttl_enabled:
        findings.append(
            Finding(
                rule_id="MEM-006",
                severity="LOW",
                penalty=5,
                title="Missing Long-Term Memory TTL / Eviction Policy",
                detail="ttl_eviction_enabled is False; stale facts accumulate indefinitely and degrade retrieval relevance.",
                recommendation="Configure time-decay TTL (e.g., 30-90 days) and contradiction-based memory consolidation jobs.",
            )
        )

    arch_score = max(0, 100 - sum(f.penalty for f in findings))
    if arch_score >= 90:
        grade = "A (Production-Grade Multi-Agent Memory)"
    elif arch_score >= 75:
        grade = "B (Solid Architecture — Minor FinOps Tuning)"
    elif arch_score >= 55:
        grade = "C (Context Bloat & Cost Leakage Risks)"
    else:
        grade = "D (Critical Overflow & Memory Governance Gaps)"

    mermaid_diagram = (
        "flowchart LR\n"
        f'    Prefix["Static Cached Prefix ({static_prefix:,} tok)"] --> Active["Active LLM Context ({ctx_window:,} tok max)"]\n'
        f'    T1["Tier 1: Working Memory (<= {working_max:,} tok)"] --> Active\n'
        f'    T1 -->|"Trigger @ {q2(trigger_pct)}% ({compaction_threshold_tokens:,} tok)"| Compact["Compaction + PII Scrubber"]\n'
        f'    Compact --> T2["Tier 2: Episodic Summary ({episodic_tokens:,} tok)"]\n'
        f'    T2 --> Active\n'
        f'    Compact --> T3["Tier 3: Semantic Store (Top-{sem_top_k} = {semantic_budget:,} tok)"]\n'
        f'    T3 --> Active'
    )

    return {
        "architecture_name": arch_name,
        "architecture_score": arch_score,
        "grade": grade,
        "summary": {
            "model_context_window_tokens": ctx_window,
            "static_prefix_tokens": static_prefix,
            "static_overhead_pct": str(static_overhead_pct),
            "compaction_trigger_pct": str(q2(trigger_pct)),
            "compaction_threshold_tokens": compaction_threshold_tokens,
            "uncompacted_cost_per_1k_sessions_usd": str(q2(total_uncompacted_cost_1k)),
            "optimized_cost_per_1k_sessions_usd": str(q2(total_optimized_cost_1k)),
            "savings_per_1k_sessions_usd": str(savings_1k),
            "savings_pct": str(savings_pct),
        },
        "agents": agent_reports,
        "mermaid_architecture": mermaid_diagram,
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines: List[str] = [
        f"# AI Agent Context-Compaction & Multi-Agent Memory Plan — {report['architecture_name']}",
        "",
        f"**Context Architecture Score:** `{report['architecture_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Token Budget & Cost-Savings Summary (Per 1,000 Sessions)",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Model Context Window | {s['model_context_window_tokens']:,} tokens |",
        f"| Static Prefix (System + Tools) | {s['static_prefix_tokens']:,} tokens ({s['static_overhead_pct']}%) |",
        f"| Compaction Trigger Threshold | {s['compaction_trigger_pct']}% ({s['compaction_threshold_tokens']:,} tokens) |",
        f"| Uncompacted Raw Cost / 1k Sessions | ${s['uncompacted_cost_per_1k_sessions_usd']} |",
        f"| Compacted + Cached Cost / 1k Sessions | ${s['optimized_cost_per_1k_sessions_usd']} |",
        f"| **Projected Savings / 1k Sessions** | **+${s['savings_per_1k_sessions_usd']} ({s['savings_pct']}%)** |",
        "",
        "## 2. Per-Agent Simulation Breakdown",
        "| Agent | Role | Turns | Peak Uncompacted | Overflow Turn | Compactions | Raw / 1k | Optimized / 1k |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for ag in report["agents"]:
        ov = str(ag["overflow_turn"]) if ag["overflow_turn"] is not None else "None"
        lines.append(
            f"| `{ag['agent_id']}` | {ag['role']} | {ag['turns_per_session']} | "
            f"{ag['peak_uncompacted_tokens']:,} | {ov} | {ag['compaction_events_needed']} | "
            f"${ag['uncompacted_cost_per_1k_sessions_usd']} | ${ag['optimized_cost_per_1k_sessions_usd']} |"
        )

    lines.extend(
        [
            "",
            "## 3. 3-Tier Multi-Agent Memory Architecture",
            "```mermaid",
            report["mermaid_architecture"],
            "```",
            "",
            "## 4. Governance Audit Findings (`MEM-001` to `MEM-006`)",
        ]
    )
    if not report["findings"]:
        lines.append("- **PASS:** Zero context-compaction or multi-agent memory issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for AI Agent Context-Compaction & Multi-Agent Memory Planner...")
    passed = 0

    # Test 1: Well-architected multi-agent memory plan -> 100/100
    t1 = {
        "architecture_name": "Hardened Production Swarm",
        "model_context_window_tokens": 128000,
        "compaction_trigger_pct": "70.0",
        "price_per_1m_input_tokens_usd": "3.00",
        "cached_input_discount_pct": "90.0",
        "system_prompt_tokens": 2500,
        "tool_definitions_tokens": 3500,
        "prompt_caching_enabled": True,
        "memory_tiers": {
            "working_memory_max_tokens": 28000,
            "episodic_summary_tokens": 3000,
            "semantic_vector_top_k": 5,
            "semantic_chunk_tokens": 400,
            "ttl_eviction_enabled": True,
            "pii_redaction_before_persist": True,
        },
        "agents": [
            {"agent_id": "orchestrator", "role": "Planner", "turns_per_session": 25, "avg_turn_tokens": 1000, "tool_output_tokens_per_turn": 1200, "shares_raw_history_with_peers": False},
        ],
    }
    r1 = plan_context_memory(t1)
    assert r1["architecture_score"] == 100, f"Expected 100, got {r1['architecture_score']} ({r1['findings']})"
    assert Decimal(r1["summary"]["savings_per_1k_sessions_usd"]) > ZERO
    passed += 1
    print("  [PASS] Test 1: Hardened multi-agent memory architecture scores 100/100 with positive USD savings")

    # Test 2: Sample architecture triggers all 6 rules (MEM-001 to MEM-006)
    r2 = plan_context_memory(build_sample_architecture())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"MEM-001", "MEM-002", "MEM-003", "MEM-004", "MEM-005", "MEM-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["architecture_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 context & memory rules (MEM-001 to MEM-006) caught on unoptimized sample")

    # Test 3: Exact overflow turn detection on coordinator agent
    coord = next(a for a in r2["agents"] if a["agent_id"] == "coordinator")
    assert coord["overflow_turn"] is not None and coord["overflow_turn"] <= 30
    assert coord["compaction_events_needed"] >= 1
    passed += 1
    print("  [PASS] Test 3: Turn-by-turn context overflow detection & compaction count verified")

    # Test 4: Mermaid 3-tier memory diagram contains all 3 tiers
    assert "flowchart LR" in r2["mermaid_architecture"]
    assert "Tier 1: Working Memory" in r2["mermaid_architecture"]
    assert "Tier 2: Episodic Summary" in r2["mermaid_architecture"]
    assert "Tier 3: Semantic Store" in r2["mermaid_architecture"]
    passed += 1
    print("  [PASS] Test 4: 3-tier Mermaid architecture diagram verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "context_memory_plan.md"
        js_p = tmp / "context_memory_plan.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "```mermaid" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["architecture_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON architecture plan exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="AI Agent Context-Compaction & Multi-Agent Memory Planner (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input multi-agent architecture JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample multi-agent architecture JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_architecture(), indent=2), encoding="utf-8")
        print(f"Sample multi-agent architecture written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = plan_context_memory(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Context architecture plan complete: {report['architecture_name']} | Score: {report['architecture_score']}/100 | Savings/1k: ${report['summary']['savings_per_1k_sessions_usd']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
