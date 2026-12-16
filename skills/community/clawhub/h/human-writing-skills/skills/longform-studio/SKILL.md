---
name: longform-studio
description: Plan and audit book-length manuscripts (10,000+ words/chars) across bounded chunks with continuity ledgers. Uses human-writing MCP/CLI task queues when present, or a standalone chunked workflow.
---

# Long-Form Writing & Whole-Book Audit

Activate **only** for requested long-form generation (10,000+ words/characters), explicit multi-agent book drafting, or whole-book / multi-chapter continuity audits. Do not load for single-scene edits.

## Mode Selection

Choose the mode matching the tools actually available in your environment (never fail if MCP/CLI is absent):

### Mode A: With `human-writing` MCP or CLI (Verified Task Queue)
1. **Plan**:
   - Drafting from outline: call `plan_long_form_writing` (or `human-writing-skills plan-writing ...`), keeping sequential dependencies by default unless independent entry/exit contracts justify `execution_mode='contract'`.
   - Whole-book audit: call `plan_long_form_audit` (or `human-writing-skills chunk-audit ...`).
2. **Execute with strict claims & tokens**:
   - List ready tasks (`list_writing_tasks` / `list_audit_tasks`).
   - Claim a task (`claim_writing_task` / `claim_audit_task`) with a distinct `agent_id`.
   - If delegating to a subagent, forward the full returned `content`, `result_schema`, and `claim_token` unchanged. A child-start receipt is not completion.
   - If no native subagent runner is available, execute sequential distinct role passes and disclose that honestly.
   - Submit the structured result (`submit_writing_result` / `submit_audit_report`) with complete paragraph coverage and the active `claim_token`.
3. **Gate & Assemble**:
   - Run `verify_writing_project` / `verify_audit_coverage` before `assemble_writing_project` / `get_reconciliation_task`.
   - Call `open_writing_studio` if the user wants to inspect the live task board, leases, or ledger in the UI.

### Mode B: Standalone Skill Fallback (No MCP / CLI Installed)
Follow [Chunked Workflow](./references/chunked-workflow.md) and [Ledger Protocol](./references/ledger-protocol.md) using normal workspace files so long manuscripts never get stuffed into a single context window.
