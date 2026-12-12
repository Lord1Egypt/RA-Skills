---
name: local-cpa-agent
description: Zero-screen AI-agent bookkeeping & local QuickBooks alternative via LocalCPA MCP (stdio or Streamable HTTP for Claude Code, Cursor, Codex, Grok Bot, OpenClaw, Ollama). Reconciles bank/card/Stripe feeds to $0.00, matches email receipts, resolves LLC/S-Corp/Schedule C exceptions in chat, and exports live-formula Excel (.xlsx), QBO/IIF, POSITIONS.md, and a CPA .zip binder.
---

# LocalCPA Zero-Screen Agent Skill (Grok Bot / Claude Code / Codex / OpenWorker)

Use this skill when a business owner or CPA wants a **zero-screen bookkeeping and close workflow**: no accounting UI, no QuickBooks clicks — the agent orchestrates feeds, email receipts, and exception Q&A in chat while LocalCPA enforces deterministic double-entry math, exact `$0.00` tie-outs, guardrails, and an immutable audit trail that keeps the CPA happy.

## Non-Negotiable Guardrails

1. **IRC § 7216 Privacy Boundary:**
   - **Self-employed / business owner closing their own books:** LocalCPA runs locally on `127.0.0.1` with isolated `0600` SQLite vaults. Still be mindful of which LLM processes your bank data (use a local Ollama / `llama.cpp` model for zero cloud egress).
   - **Paid tax preparer / CPA firm working on client books:** Under `Treas. Reg. § 301.7216-1(b)(5)`, sending identifiable client Tax Return Information to any cloud LLM (including cloud Grok Bot, Claude, or ChatGPT) triggers standalone written taxpayer consent (`Rev. Proc. 2013-14`). Use local models on `127.0.0.1` for zero-consent local compliance.
2. **Never Do Ledger or Tax Math in Your Head:**
   - Always call LocalCPA MCP tools (`smb_import_feed`, `smb_reconcile_preview`, `smb_reports`, `smb_workspace_status`) — every balance is exact integer cents / `Decimal`.
3. **Draft First, Confirm Before Posting:**
   - By default, LocalCPA MCP blocks irreversible GL posting (`smb_post_ready`), reconciliation finalization (`smb_finalize_reconciliation`), and period locks (`smb_lock_period`) unless launched with `--allow-direct-post`.
   - Even with `--allow-direct-post` enabled, **ALWAYS summarize staged transactions & exceptions in chat and get explicit human approval** before calling `smb_post_ready`, `smb_finalize_reconciliation`, or `smb_lock_period`.
4. **Never Plug a Variance or Auto-Approve Blocked Payees:**
   - LocalCPA deterministically blocks auto-approve on payroll, loans, tax authorities, payment processors (Stripe/Square/PayPal), Amazon/Costco/Walmart, and Venmo/Zelle/checks, and refuses to finalize any reconciliation unless `variance_cents == 0` with zero unposted rows.

---

## Connecting to LocalCPA MCP (Zero-Screen Mode)

### Grok Bot / Grok Build CLI (Streamable HTTP on `127.0.0.1`)
Start the local Streamable HTTP MCP server (auto-generates a per-session 256-bit Bearer token by default):
```bash
localcpa mcp --transport http --port 8743 --profile smb-agent
# Optional: add --allow-direct-post only when ready for human-confirmed GL posting/reconciliation
# Optional: add --inbox-dir ~/AccountingInbox to allow importing local CSV/JSON/PDF/receipt files from that confined folder
```
Register with Grok CLI using the printed Bearer token (or add to `~/.grok/config.toml`):
```bash
grok mcp add --transport http --header "Authorization: Bearer <token>" localcpa http://127.0.0.1:8743/mcp
```
```toml
[mcp_servers.localcpa]
url = "http://127.0.0.1:8743/mcp"
# Pass the generated token in Authorization: Bearer <token>
```

### Claude Code / Cursor / Codex / OpenClaw (stdio MCP)
```json
{
  "mcpServers": {
    "localcpa": {
      "command": "uvx",
      "args": ["localcpa", "mcp", "--profile", "full"]
    }
  }
}
```
*(Or use `"args": ["localcpa", "mcp", "--profile", "smb-agent"]` to expose only the 25 SMB bookkeeping/close tools.)*

---

## The 5-Step Zero-Screen Close Loop

### Step 1 — Check Workspace & Close Readiness
Call `smb_list_workspaces` then `smb_workspace_status(slug=...)` (or `smb_create_workspace` for a new business / `seed_demo: true` to try the built-in 12-month sample business).
Always inspect `close_readiness.blockers` and `close_readiness.next_steps` first.

### Step 2 — Ingest Bank & Payment Feeds (`$0.00` Tie-Out)
Pull raw bank/card/Stripe transactions via your bank API connector (Plaid, Teller, Mercury, Relay, Stripe, etc.) or bank CSV export, and push them directly into LocalCPA:
- Call `smb_import_feed(slug=..., bank_account_id=..., transactions=[...], opening_balance_cents=..., closing_balance_cents=..., period_start=..., period_end=...)` (or pass `csv_text`).
- Pass exact integer `signed_cents` or exact string `"amount"` — never floats.
- Verify `tie_out.variance_cents == 0` and `continuity_status` is `"continuous"` or `"first_statement"`. If there is a variance, stop and tell the user which period/statement doesn't tie out.

### Step 3 — Grab Email Receipts & Match to Exact Cents
Search the user's email/drive for invoices and receipts (PDF/PNG/JPEG), then call:
- `smb_attach_receipt(slug=..., file_base64=..., filename=..., amount_cents=..., receipt_date=..., vendor_hint=..., auto_match=true, link_if_unique=true)`
- Or inspect `smb_match_receipts(slug=...)` to see candidate transactions within `±7` days matching to the exact cent, and link them once confirmed.

### Step 4 — Triage Exceptions in Chat (Keep the Human in Control)
Call `smb_review_queue(slug=..., status_filter="needs_review", compact=true)`.
Group the open items into **one concise chat message** for the user — highlight:
- **Over `$2,500` de minimis** (`Treas. Reg. § 1.263(a)-1(f)`): expense vs. capitalize?
- **Net processor payouts** (Stripe/Square/PayPal `1099-K`): confirm gross sales + merchant fee split.
- **Paired transfers / card payments & personal draws**: confirm non-deductible treatment.
- **Ambiguous retailers / P2P** (Amazon, Costco, Venmo, Zelle): confirm business purpose & category.

Once the user replies in chat, apply decisions via `smb_triage_transactions` (`approve`, `owner_draw`, `transfer`, `split`, `ask_client`, `resolve_answer`, `exclude_duplicate`).

### Step 5 — Reconcile to `$0.00` & Export CPA Binder
1. Run `smb_reconcile_preview(slug=..., bank_account_id=..., period_start=..., period_end=..., opening_cents=..., closing_cents=...)`.
2. Show the user the exact `$0.00` tie-out summary and ask for confirmation to post & finalize.
3. After explicit approval (when `--allow-direct-post` is enabled):
   - `smb_post_ready(slug=...)`
   - `smb_finalize_reconciliation(...)`
   - Optional: `smb_lock_period(slug=..., event_type="hard_lock", lock_through_date="YYYY-MM-DD", reason=...)`
4. Run `smb_export_packet(slug=..., tax_year=2026, require_ready=true)` to generate the SHA-256-manifested `.zip` CPA workpaper binder containing:
   - Tax Lead Sheet (Schedule C / 1120-S / 1065 / Schedule E) + M-1 Book-to-Tax bridge
   - Book vs. Tax P&L, Balance Sheet, Direct Cash Flow (ASC 230), Trial Balance, full GL CSV
   - `1099-NEC` & W-9 chase list, `1040-ES` safe-harbor estimate
   - Attached receipts + `09_LEDGER.beancount` + `MANIFEST.json` (SHA-256 of every file + verified ledger hash chain)

Hand that `.zip` directly to the CPA — zero screens, `$0.00` variance, full audit trail.
