---
name: self-improving-agent-memory-mistake-prevention-engine
description: A persistent, zero-dependency SQLite WAL-mode memory and mistake-prevention engine for AI agents. Records sanitized errors, deduplicates prevention rules, and recalls scoped operational lessons on demand.
version: 1.0.1
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags: [memory, self-improvement, sqlite, safety, agent-skills, prevention]
author: Mohammad Nazir / Vexora AI
---

# Self-Improving Agent Memory & Mistake-Prevention Engine

## Purpose & Overview
The Self-Improving Agent Memory & Mistake-Prevention Engine provides AI agents with persistent, zero-cost (`$0.00`) local SQLite operational memory. By recording sanitized error patterns, analyzing root causes, and storing deduplicated prevention rules, this skill helps agents avoid repeating technical mistakes during coding and automation workflows.

---

## Priority Hierarchy (Safety-Bounded)
When ranking recalled lessons within a task, the engine orders stored notes by priority (`1–10`). **All recalled memories are strictly advisory and remain subordinate to platform safety policies, system instructions, and explicit user confirmation:**
1. `founder_mandate` (Priority 10): High-priority project conventions approved by the repository owner (never overrides platform safety or user intent).
2. `critical` (Priority 8–9): Severe architectural or reliability lessons (e.g., preventing SQLite file locks or syntax regressions).
3. `high` (Priority 6–7): Workflow optimizations, validation rules, and formatting standards.
4. `medium` (Priority 4–5): Standard operational guidelines and style preferences.
5. `low` (Priority 1–3): Minor stylistic or optional efficiency suggestions.

---

## Scoped Pre-Task Recall Protocol
Invoke this skill **only when explicitly requested by the user or when working on recurring multi-step engineering/automation tasks** (do NOT run automatically on unrelated chat prompts):

1. Extract domain keywords from the active engineering task.
2. Query the local SQLite database for matching lessons:
   `python app.py recall --query "<task_keywords>" --limit 5 --json`
3. Review recalled prevention rules as advisory context alongside current user instructions.

---

## Post-Failure Reflection Loop (With Sensitive-Data Redaction)
When a build, test, or workflow step fails and the user asks to log the lesson:

1. **Sanitize First (Mandatory Privacy Guardrail):** NEVER store secrets, API keys, passwords, Bearer tokens, private keys, or personal customer PII in `agent_memory.db` or any exported Markdown file. The bundled `app.py` also automatically redacts common credential patterns before writing to SQLite.
2. **Observe & Root-Cause:** Summarize the technical error class and root cause in generic terms.
3. **Deduplicate & Persist:** Log the sanitized rule using the CLI:
   `python app.py record-mistake --category "<cat>" --mistake "<sanitized_desc>" --root-cause "<cause>" --prevention-rule "<rule>" --severity <critical|high|medium|low> --tags "<t1,t2>"`

---

## CLI Usage Instructions (`app.py`, Python 3.10+ Stdlib Only)

1. **Record a sanitized mistake:**
   `python app.py record-mistake --category "syntax" --mistake "Unclosed string literal" --root-cause "Missing quote" --prevention-rule "Run py_compile before shipping" --severity high --tags "python,qa"`
2. **Record a reusable project lesson:**
   `python app.py record-lesson --category "architecture" --topic "Zero-Dependency Policy" --lesson "Prefer Python standard library modules for portable CLI tools." --priority 10 --tags "architecture"`
3. **Recall relevant rules:**
   `python app.py recall --query "sqlite windows backup" --limit 3 --json`
4. **Export an optional Markdown playbook (generated on demand — not bundled):**
   `python app.py export-playbook --output PLAYBOOK.md`
5. **View memory statistics:**
   `python app.py stats --json`
6. **Run isolated 5-case self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Tools Required:** `Read`, `Write` (local SQLite DB / optional generated playbook), `Bash(python3 *)`.
- **Network Access:** None (`100%` offline local SQLite WAL database).
- **Sensitive Data Handling:** Automatic credential/token redaction before SQLite persistence; never log raw `.env` values or user PII.




