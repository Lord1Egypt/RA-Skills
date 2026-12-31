---
name: ai-agent-tool-call-trace-latency-hallucination-auditor
description: Zero-dependency offline AI agent execution-trace, tool-call retry loop, p95 latency, and numeric hallucination root-cause auditor using exact Decimal math. Audits JSON agent traces against 6 reliability rules (TRACE-001 to TRACE-006) catching runaway tool loops, ungrounded currency/percent claims, SLA breaches, tool timeouts, and token bloat with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# AI Agent Tool-Call Trace, Latency & Hallucination Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ AI Agent Observability and Root-Cause Analysis (RCA) debugger powered by exact `decimal.Decimal` arithmetic. Evaluates multi-step LLM and tool-call execution traces to pinpoint runaway retry loops, ungrounded numeric hallucinations in final responses, latency SLA bottlenecks, and token bloat against 6 deterministic reliability rules (`TRACE-001` to `TRACE-006`).

## Capabilities
1. **Exact `Decimal` Latency & Token Breakdown:** Computes total end-to-end latency (`ms`), p95 span latency (`ms`), LLM vs. Tool time share (`%`), error rate (`%`), and total token usage.
2. **Deterministic Groundedness / Hallucination Audit:** Cross-checks currency and percentage claims in `final_answer` against tool outputs and verified `grounded_facts` to flag fabricated numbers with zero external LLM calls.
3. **6 Deterministic Agent Reliability Rules (`TRACE-001` to `TRACE-006`):**
   - `TRACE-001` (**CRITICAL**, `-25` pts): Runaway tool-call retry loop (`>= 3` consecutive identical tool calls or exceeding `max_tool_retries`).
   - `TRACE-002` (**HIGH**, `-15` pts): Ungrounded numeric hallucination (`$` or `%` figure in final answer absent from tool outputs/facts).
   - `TRACE-003` (**HIGH**, `-15` pts): End-to-end latency SLA breach (`total_latency_ms > latency_sla_ms`).
   - `TRACE-004` (**MEDIUM**, `-10` pts): Tool timeout or unhandled execution error (`status in ("error", "timeout")`).
   - `TRACE-005` (**MEDIUM**, `-10` pts): Single-span bottleneck consuming `> 60%` of total trace latency.
   - `TRACE-006` (**LOW**, `-5` pts): Excessive token spend (`total_tokens > 40,000` in a single trace).
4. **Dual Executive Exports:** Generates `agent_trace_audit.md` and `agent_trace_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Agent Execution Trace JSON
```bash
python3 app.py --init-sample agent_trace.json
```

### Audit Agent Trace & Export Root-Cause Reports
```bash
python3 app.py --input agent_trace.json --output-md agent_trace_audit.md --output-json agent_trace_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `math`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses API keys, environment variables, or files outside the explicitly supplied paths.
