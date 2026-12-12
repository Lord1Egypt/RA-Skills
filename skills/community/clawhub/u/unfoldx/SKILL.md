---
slug: unfoldx
name: unfoldx
displayName: UnfoldX — AI Explainer Video Generator (PDF, Docs & URLs to Video)
version: 0.11.2
description: Delegate AI explainer video production to UnfoldX from a topic, PDF, Markdown/doc file, or web URL. Tracks runs with resumable cursors, handles interactive route/storyboard/budget cards, downloads finished MP4 videos, covers, and ZIP exports, manages materials/voices/covers/credits/brand preferences, and supports on-demand installation of the `unfoldx` CLI and `unfoldx-mcp` server. Use when the user asks to turn a document, paper, article, or idea into an explainer video, check UnfoldX run progress or remaining credits, revise an existing video, or export finished assets.
---

# UnfoldX — AI Explainer Video Agent Skill

[UnfoldX](https://www.xiaokaiwu.com/) turns a topic, local file (PDF, Markdown, slides, notes), or URL into a finished explainer video through a stateful **workspace**; each message is a **run**. This skill wraps on-demand setup (`unfoldx` CLI / `unfoldx-mcp`), end-to-end video creation, asset export, and resource management. It never renders video locally.

## 1. On-Demand Setup & Authentication

Check the environment first (`unfoldx doctor --json`). Skip any step already installed.

### A. Install `unfoldx` CLI (Required)
```bash
# Recommended (isolated tool env)
uv tool install unfoldx

# Or via pip
pip install -U unfoldx
```
- Verify login with `unfoldx whoami --json`.
- If not logged in, run `unfoldx login` in the background (device-code flow, blocks up to 10 minutes), immediately share the verification URL and code with the user, and wait for browser approval.
- **Security rules:** Never approve on the user's behalf, never ask the user to paste API keys or passwords, and never scrape tokens from MCP configs. CLI and `unfoldx-mcp` share the same local credential store.
- If `unfoldx doctor --json` reports `ok_all: false`, show the failing checks and stop.

### B. Install `unfoldx-mcp` MCP Server (Optional — when user wants native MCP tools)
```bash
uv tool install unfoldx-mcp --with-executables-from unfoldx --with keyring
# Or: pip install unfoldx-mcp 'unfoldx[keychain]'

# Register as a stdio MCP server (no secrets in config)
claude mcp add unfoldx -- unfoldx-mcp
codex mcp add unfoldx -- unfoldx-mcp
gemini mcp add -s user unfoldx unfoldx-mcp
```
Start a new session after registering and verify with `unfoldx_credits`. Add `--toolsets all` to enable works, covers, speech preview, settings, brands, and share tools beyond the 12 core tools.

## 2. Core Video Production Workflow

1. **Submit or locate a run:**
   - New video: `unfoldx runs submit --goal "<user request>" [--file <path>]... [--url <link>]... --json`
     Save `command_id`, `run.run_id`, and `run.workspace_id`.
   - Follow-up edit on the same video (e.g., "shorten the intro"): pass `--workspace <workspace_id>`.
   - Find existing workspace: `unfoldx workspaces list --query "<title>" --json` (preserve filters with `next_cursor`), then `unfoldx workspaces show <workspace_id> --json`.
   - If a submit response is lost, replay the exact command (`idempotent_replay: true`); only pass `--new` when creating a second distinct video.
2. **Follow progress:** `unfoldx runs wait <run_id> --json` (progress prints to stderr):
   - `exit 0`: turn finished. Check `result.message` and `result.ready` (`ready: true` means a new film is delivered).
   - `exit 5` with `error.code = question_open`: inspect `answer_schema` / `answer_examples` and run `unfoldx credits --json` to check `auto_approve_limit`. Present the question and credit quote to the user. After user confirmation, run `unfoldx runs answer <run_id> --route <route> --json`. If `approval_required` is returned (over budget), give `error.details.approval_url` for web confirmation—never pick a route or bypass budgets automatically. Then call `runs wait` again.
   - `exit 5` with `error.code = no_open_question`: give `error.details.web_url` to the user; do not poll until they confirm.
   - `exit 8`: still running; call `runs wait` with `--after-seq <error.details.next_seq>`.
   - `exit 7`: failed or cancelled; report plainly without blind retries.
3. **Cancel:** `unfoldx runs cancel <run_id> --json`.
4. **Download & export:**
   - Single asset: `unfoldx artifacts download <run_id>.video --out ./unfoldx_out --json` (or `<run_id>.cover`). Use a dedicated per-run directory, require explicit `--overwrite`, and report local path + sha256. Download URLs expire after 1 hour.
   - Full bundle (recommended): `unfoldx works export <run_id> --format zip --out ./unfoldx_out --json`. If exact SRT subtitles are unavailable, state that and offer the transcript instead of fabricating timings.
5. **Usage & cost:** `unfoldx runs usage <run_id> --json` (`usage_complete: false` means settlement is still in progress).

## 3. Resource Extensions & Error Codes

- Call `unfoldx capabilities --json` and `--help` before resource actions; discover IDs via `materials list`, `works list`, and `catalogs` (never guess IDs or upload duplicates).
- Exit codes: `3` auth/scope issue (`unfoldx login`) | `4` rate limited (wait `retry_after_sec` if `retryable`) | `5` not found or open question | `8` timeout (resume with cursor) | `9` policy blocked (report plainly, never rephrase to bypass).
- Full reference: <https://github.com/unfoldx-ai/unfoldx/blob/main/docs/cli-reference.md>
