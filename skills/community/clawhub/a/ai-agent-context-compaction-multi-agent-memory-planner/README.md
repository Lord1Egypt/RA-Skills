# AI Agent Context-Compaction & Multi-Agent Memory Planner

A **zero-dependency, 100% offline** Python 3.10+ LLM systems architecture planner using exact `decimal.Decimal` math to simulate context-window growth, design 3-tier multi-agent memory budgets, and quantify prompt-caching + compaction USD savings.

## Key Features
- **Turn-by-Turn Context Overflow Simulator:** Detects exact overflow turns, static prefix overhead (`%`), and required compaction counts per agent.
- **Exact `Decimal` FinOps Modeling:** Compares raw uncompacted token spend against compacted + prompt-cached spend per 1,000 sessions.
- **6 Memory Governance Rules (`MEM-001` to `MEM-006`):** Catches context overflows, quadratic raw-history broadcasts between subagents, missing PII redaction, disabled prompt caching, tool-output bloat, and missing memory TTL eviction.
- **Mermaid 3-Tier Memory Diagram:** Exports visual architecture blueprints in Markdown and JSON.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter multi-agent architecture JSON
python3 app.py --init-sample agent_memory.json

# 3. Run simulation and export reports
python3 app.py --input agent_memory.json --output-md context_memory_plan.md --output-json context_memory_plan.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
