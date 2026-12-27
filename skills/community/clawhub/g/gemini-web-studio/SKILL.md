---
name: gemini-web-studio
description: "Install, operate, and troubleshoot Gemini Web Studio — the native macOS 14+ menu-bar control center for the local reverse-engineered Gemini Web ecosystem (Anthropic/OpenAI API gateway for Claude Code, Cursor, and Codex; Gemini 4 Auto/Helium/Neon/Carbon; queue & concurrency scheduler; MCP/approver module manager; 6-language UI)."
license: MIT-0
compatibility: "Native macOS 14+ (Apple Silicon) desktop and menu-bar app. Pairs with local `gemini-web-gateway` (http://127.0.0.1:18090), `gemini-web-mcp`, and `gemini-auto-approver`."
metadata:
  version: "0.4.4"
  openclaw:
    emoji: "✦"
    homepage: https://github.com/Luckycat133/gemini-web-app
    os:
      - darwin
    requires:
      bins:
        - curl
---

# Gemini Web Studio

> **Notice:** Unofficial local-only macOS control hub interacting with the consumer Gemini Web interface via your own signed-in browser session on `127.0.0.1` (not affiliated with Google; not an official Google API; zero official API key required; zero telemetry). For production or ToS-compliant workloads, use the official Gemini or Vertex AI API.

## Quick Install / Upgrade (macOS Apple Silicon)

Install or upgrade into `~/Applications/Gemini Web Studio.app` with automatic SHA-256 verification against `SHA256SUMS.txt`:

```bash
curl -fsSL https://raw.githubusercontent.com/Luckycat133/gemini-web-app/main/scripts/install.sh | bash
```

Prefer manual installation? Download the latest `.dmg` or `.zip` + `SHA256SUMS.txt` from [GitHub Releases](https://github.com/Luckycat133/gemini-web-app/releases/latest).

Running Linux or Windows? Use the cross-platform backend repos directly:
- Local Anthropic/OpenAI HTTP Gateway: [`gemini-web-gateway`](https://github.com/Luckycat133/gemini-web-gateway)
- MCP Server & CLI (8 unified tools + media/Deep Research): [`gemini-web-mcp`](https://github.com/Luckycat133/gemini-web-mcp)

## Core Capabilities

- **Local Anthropic + OpenAI-Compatible Gateway (`127.0.0.1:18090`)**: Route Claude Code, Cursor, Codex, and OpenAI-compatible clients through **Gemini 4** (`auto`, `helium`, `neon`, `carbon`) with sticky-session prompt caching and per-model telemetry.
- **Live Queue & Concurrency Scheduler**: Adjust `max_concurrency` (`1..16`), `max_queue`, and `queue_timeout_seconds` live via `PATCH /v1/gateway/config` without dropping active streams.
- **Unified Module Manager (`api` / `mcp` / `approve`)**: Install, upgrade (`uv tool`), start, stop, or restart `gemini-web-gateway`, register `gemini-web-mcp` in IDE clients, and run `gemini-auto-approver` natively under Studio (`--run-approver`).
- **Native 6-Language UI**: Automatic macOS system-language detection (`en`, `zh-Hans`, `zh-Hant`, `ja`, `ko`, `es`) plus instant live switching across the dashboard, menu bar popover, and permission guide.
- **Guided macOS Permissions & Hot Updates**: Optional Full Disk Access (zero-prompt `--once` Chrome cookie refresh) and Accessibility (native auto-approver), preserved across SHA-256 verified in-app hot updates when locally signed.

## Verify Health & Connect Claude Code / IDEs

Check live gateway health and ready models on the default local port (`127.0.0.1:18090`):

```bash
curl -fsS http://127.0.0.1:18090/health
```

Point Claude Code at your local Anthropic-compatible endpoint:

```bash
ANTHROPIC_BASE_URL=http://127.0.0.1:18090 ANTHROPIC_API_KEY=local claude
```

Point Cursor, Codex, Continue, or Open WebUI to `http://127.0.0.1:18090/v1`.

## Troubleshooting & Privacy Hygiene

- **Auth / Cookie Refresh (`401` / `AUTH_EXPIRED`)**: Click **Refresh Cookies** in the Studio menu bar popover, or run `"$HOME/Applications/Gemini Web Studio.app/Contents/MacOS/GeminiWebStudio" --once` (logs sanitized receipts to `~/.local/state/crouter/logs/gemini-cookie-refresh.log`).
- **Approver Diagnostics**: Run `"$HOME/Applications/Gemini Web Studio.app/Contents/MacOS/GeminiWebStudio" --run-approver doctor` to verify native macOS Accessibility status.
- **Never share secrets**: Neither Studio nor the gateway logs raw cookie values or prompt/response bodies; never paste cookies or `__Secure-*PSID` tokens into issues or chat logs.
