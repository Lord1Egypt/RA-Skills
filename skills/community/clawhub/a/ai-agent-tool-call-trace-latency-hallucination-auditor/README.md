# AI Agent Tool-Call Trace, Latency & Hallucination Auditor

A **zero-dependency, 100% offline** Python 3.10+ multi-step AI agent observability and root-cause analysis (RCA) engine using exact `decimal.Decimal` metrics.

## Key Features
- **Latency & Token Telemetry:** Computes total latency, p95 span latency, LLM vs. Tool time share, error rate, and total token spend.
- **Deterministic Hallucination Detection:** Flags ungrounded `$` and `%` claims in final responses absent from tool outputs or verified facts.
- **6 Reliability Rules (`TRACE-001` to `TRACE-006`):** Catches runaway retry loops, ungrounded claims, SLA breaches, tool timeouts/errors, dominant single-span bottlenecks, and token bloat.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter agent execution trace JSON
python3 app.py --init-sample agent_trace.json

# 3. Audit trace and export reports
python3 app.py --input agent_trace.json --output-md agent_trace_audit.md --output-json agent_trace_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
