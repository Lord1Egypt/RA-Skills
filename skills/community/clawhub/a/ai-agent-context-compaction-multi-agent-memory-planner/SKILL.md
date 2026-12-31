---
name: ai-agent-context-compaction-multi-agent-memory-planner
description: Zero-dependency offline AI agent context-window compaction, token-budget, and 3-tier multi-agent memory architecture planner using exact Decimal math. Simulates turn-by-turn context growth, prompt-caching USD savings, and compaction triggers, audits configs against 6 rules (MEM-001 to MEM-006), and exports Mermaid architecture diagrams with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# AI Agent Context-Compaction & Multi-Agent Memory Planner

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ LLM systems architecture planner for single-agent and multi-agent swarms. Uses exact `decimal.Decimal` arithmetic to simulate turn-by-turn context growth, calculate compaction trigger thresholds, quantify prompt-caching + compaction USD savings per 1,000 sessions, and audit memory architectures against 6 deterministic reliability rules (`MEM-001` to `MEM-006`).

## Capabilities
1. **Turn-by-Turn Context Growth & Overflow Simulator:** Calculates static prefix overhead (`system_prompt + tool_definitions`), peak uncompacted token usage, exact overflow turn, and compacted token reduction percentage.
2. **Exact `Decimal` Prompt-Caching & Compaction Cost Modeler:** Compares uncompacted raw-history spend vs. compacted + prompt-cached spend per 1,000 agent sessions.
3. **3-Tier Multi-Agent Memory Blueprint + Mermaid Diagram:** Designs token budgets across Tier 1 Working Memory, Tier 2 Episodic Rolling Summaries, and Tier 3 Semantic Retrieval Store.
4. **6 Deterministic Context & Memory Rules (`MEM-001` to `MEM-006`):**
   - `MEM-001` (**CRITICAL**, `-25` pts): Peak uncompacted context exceeds `model_context_window_tokens` without a safe compaction trigger (`<= 80%`).
   - `MEM-002` (**HIGH**, `-15` pts): Raw conversation history broadcast across peer subagents (quadratic token explosion & context pollution).
   - `MEM-003` (**HIGH**, `-15` pts): Missing PII redaction before persisting episodic or semantic memory.
   - `MEM-004` (**MEDIUM**, `-10` pts): Prompt caching disabled on heavy static prefix (`>= 2,000` tokens).
   - `MEM-005` (**MEDIUM**, `-10` pts): Tool-output context bloat (`> 2,500` tokens/turn) or static prefix overhead `> 25%` of context window.
   - `MEM-006` (**LOW**, `-5` pts): Missing TTL/eviction policy on long-term memory store.
5. **Dual Executive Exports:** Generates `context_memory_plan.md` (with Mermaid architecture diagram) and `context_memory_plan.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Multi-Agent Architecture JSON
```bash
python3 app.py --init-sample agent_memory.json
```

### Plan Context Compaction & Audit Memory Architecture
```bash
python3 app.py --input agent_memory.json --output-md context_memory_plan.md --output-json context_memory_plan.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects API keys, environment variables, or files outside the explicitly supplied paths.
