---
name: agents-md-claude-md-cursorrules-auto-architect
description: Zero-dependency, 100% offline codebase analyzer and multi-agent rules generator that scans local repositories (strictly excluding .env and secrets) to detect stacks, package managers, and commands, generating synchronized AGENTS.md, CLAUDE.md, and .cursorrules files.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - agents-md
  - claude-code
  - cursorrules
  - developer-tools
  - coding-agents
  - architecture
author: Mohammad Nazir / Vexora AI
---

# AGENTS.md, CLAUDE.md & .cursorrules Auto-Architect

## 1. Global Rules vs Dynamic Skills Architecture Guide
Separating persistent repository rules from on-demand skill packages keeps agent context lean and deterministic:
- **Global Rules (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`):** Loaded at session start — exact detected build/test/lint commands, directory map, safety boundaries, and style conventions.
- **Dynamic Skills (`SKILL.md`):** Loaded only when executing a specific procedural workflow (debugging, security audit, release packaging).

---

## 2. 6-Section Rule Blueprint
Every generated rule file adheres to this 6-section grounded blueprint:
1. **Tech Stack & Environment:** Detected languages, frameworks, and package managers.
2. **Deterministic Commands:** Exact verified commands from `package.json`, `pyproject.toml`, `Makefile`, or `requirements.txt` (zero invented scripts).
3. **Architecture & Directory Map:** Top-level repository structure and module boundaries.
4. **Safety & Security Boundaries:** Protected paths, `.env` exclusion rules, and secret-handling guardrails.
5. **Verification & Testing Gates:** Mandatory syntax, unit test, and build checks before handoff.
6. **Coding Style & Conventions:** Formatting, typing, and error-handling standards.

---

## 3. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Scan any local repository (read-only, strictly skips `.env` & private keys):**
   `python app.py scan-repo /path/to/repo --json`
2. **Generate synchronized `AGENTS.md`, `CLAUDE.md`, and `.cursorrules` files:**
   `python app.py generate /path/to/repo --output-dir /path/to/repo --targets agents,claude,cursor`
3. **Audit existing rule files for completeness, drift, and safety (0–100 Rules Health Score):**
   `python app.py audit-rules /path/to/repo --json`
4. **Run the built-in 5-case isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline local static repository analysis).
- **Strict Secret Exclusion:** `is_excluded_path()` automatically skips `.env*`, `.pem`, `.key`, `.p12`, `.pfx`, `id_rsa`, `id_ed25519`, `.git`, `node_modules`, and `.venv` during traversal so secrets are never read or echoed into generated rule files.
- **Isolated Self-Tests:** All self-test fixtures run inside `tempfile.TemporaryDirectory()`.
