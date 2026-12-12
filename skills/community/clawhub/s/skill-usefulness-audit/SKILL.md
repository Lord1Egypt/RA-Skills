---
name: skill-usefulness-audit
slug: skill-usefulness-audit
description: Audit installed skills for real usage, entry token cost, overlap, and hygiene. Use only when asked.
version: 2.0.1
tags: ["audit","skills","openclaw"]
user-invocable: true
disable-model-invocation: true
homepage: https://github.com/gongyu0918-debug/skill-usefulness-audit
metadata: {"openclaw":{"skillKey":"skill-usefulness-audit","requires":{"bins":["python3"]},"homepage":"https://github.com/gongyu0918-debug/skill-usefulness-audit"}}
---
# Skill Usefulness Audit

Audit installed agent skills to tell the user how much always-on context they cost, which ones are actually used, which ones overlap, and what to keep, trim, merge, or consider removing.

## Rules

- **Read-only**: Never delete, disable, or edit installed skills. Give recommendations only.
- **Local privacy**: Only use aggregated counts and dates from the script output; never quote private session text.
- **Protect tool/API skills**: Specialized capability skills (e.g., PDF/DOCX/Excel, Gmail/Drive, browser automation, MCP/API wrappers) are not removable just because recent call frequency is low.

## Workflow

### 1. Run the collector

Run `scripts/audit.py` from this skill's directory (prefer its absolute path):

```bash
python3 "{baseDir}/scripts/audit.py" --json
```

Pass `--skills-root PATH` if the user specifies custom directories, `--include-builtin` if they want host built-ins included, `--no-logs` for static-only inspection, or `--usage-file PATH` if they supply manual usage data.

### 2. Analyze the data

Read the JSON output (`summary` and `skills`) and evaluate:
- **Entry token cost**: Total always-on `description_tokens` loaded every turn, especially high-token skills with `0` recent sessions.
- **Real usage**: Lead with `sessions_30d`, `sessions_window`, and `last_used`. Check `last_modified` too—don't treat newly installed skills (< 14 days old) as stale just because they have `0` sessions yet. If `log_files_scanned == 0` and no manual usage file was given, say usage is unknown and avoid recommending deletion on static metrics alone.
- **Semantic overlap**: Group overlapping skills across languages by comparing descriptions; read full `SKILL.md` files only for overlapping or suspect candidates to verify.
- **Hygiene**: Note real problems from `hygiene_flags` (broken reference links, unlinked references, Python syntax errors, leaked secrets, empty descriptions).

### 3. Deliver a natural-language report

Reply directly in the **user's language** using plain, natural language—no raw JSON, no sprawling score tables, and no unexplained internal codes:
- Start with one short paragraph: how many skills were audited, how many always-on entry tokens they cost each turn, and how many local session logs were scanned.
- Follow with concise prose or short bullets grouped into **Keep**, **Trim / Fix**, **Merge**, and **Remove candidate** (omit empty groups), giving concrete reasons (real sessions, token cost, overlap, or hygiene issue).
- Only show a full table or write a report file if the user asks. For a borderline pure-prompt skill, offer a quick 2–3 task side-by-side (`with_skill` vs `without_skill`) check if the user wants stronger evidence.
