---
name: gemini-web-mcp
description: "Use this skill when an agent should extend itself with Gemini Web (Gemini 4 Helium/Neon/Carbon, 8 unified MCP tools, plus local Anthropic/OpenAI Gateway and macOS Gemini Web Studio companion): get a second opinion, search current web sources, understand images/files/URLs, run Deep Research, generate image/video/music artifacts, edit images, delegate ongoing workflows or operate websites through Gemini Task, or explicitly work with Gemini account data. Route by user intent to single-purpose tools instead of loading every tool. This skill is the compatibility router; prefer the focused gemini-assist skill when only assistance and understanding are needed. Do not use for repository implementation, tests, CI, packaging, or releases—use gemini-web-mcp-development instead."
license: MIT-0
compatibility: "Requires Python 3.11+ and a connected `gemini-web-mcp` server. The unified server exposes 8 verb-object tools (`ask-gemini`, `generate-image`, `generate-video`, `generate-music`, `run-research`, `run-task`, `get-operation`, `check-quota`); `gemini-web-cli` handles account administration. Full compatibility catalogs (`function-full` / `account-full`) remain supported internally. Media completion requires verified artifacts. Live calls require Gemini Web account Cookies."
metadata:
  version: "0.25.39"
  openclaw:
    emoji: "♊️"
    homepage: https://github.com/Luckycat133/gemini-web-mcp
    requires:
      bins:
        - uvx
    primaryEnv: GEMINI_PSID
    envVars:
      - name: GEMINI_PSID
        required: false
        description: Optional __Secure-1PSID Cookie for authenticated Gemini Web calls.
      - name: GEMINI_PSIDTS
        required: false
        description: Optional matching __Secure-1PSIDTS Cookie recommended for session stability.
      - name: GEMINI_PSIDCC
        required: false
        description: Optional __Secure-1PSIDCC Cookie forwarded when configured.
      - name: GEMINI_PROXY
        required: false
        description: Optional HTTP or HTTPS proxy used by the MCP server.
      - name: GEMINI_BROWSER_COOKIE_TIMEOUT_SECONDS
        required: false
        description: Optional bounded macOS browser-credential authorization wait for Cookie discovery.
      - name: GEMINI_TOOLS
        required: false
        description: Optional primary-server profile such as function-full, account-full, model, or history.
---

# Gemini Web MCP

> **Notice:** Unofficial local-only MCP server using reverse-engineered Gemini Web session cookies (not an official Google API). The server runs locally on `127.0.0.1` with zero third-party telemetry; prompts and attached files are sent directly to Google's `gemini.google.com` under your own Google account. Also pairs with **[Gemini Web Studio](https://github.com/Luckycat133/gemini-web-app)** (macOS native control hub) and the local Anthropic/OpenAI HTTP Gateway (`gemini-web-cli serve` / [`gemini-web-gateway`](https://github.com/Luckycat133/gemini-web-gateway)).

Use this Skill to complete the user's task with Gemini, not to tour the Gemini tool surface.

```text
1. Agent assistance and multimodal understanding
2. Generated artifacts
3. Explicit Gemini account management
```

## Choose the Capability Lane

| User intent | Preferred route (`gemini-web-mcp`) | What success means |
| --- | --- | --- |
| Q&A, web search, multimodal inputs (images/files/URLs), multi-turn chat, or Notebook Q&A | `ask-gemini` (`model`: `helium`/`neon`/`carbon`/`auto`, legacy `hydrogen` alias maps to `helium`; `thinking_level`: `low`/`medium`/`high`; optional `inputs` up to 16 paths/URLs/text, `start_session`/`session_id`, `notebook_ids`) | grounded answer (all `inputs` acknowledged in verified analysis) |
| Delegate ongoing / multi-step / browser-app Task workflows | `run-task` (`wait_seconds=0` default, optional `notebook_ids`, `input_id`/`input_option_id`; set `GEMINI_TASK_AUTO_APPROVE=false` for manual confirmation cards) | verified Task result or handle resumed via `get-operation` |
| Deep Research & report derivatives | `run-research` (`query`, `wait_seconds=0` default; `report_action` on ready `operation_id`) | verified report or local webpage/infographic/quiz/flashcards/audio_overview/custom_app |
| Generate new images or edit/transform existing images | `generate-image` (`aspect_ratio`, optional `output_format` `image`/`gif`, `image_paths` / `source_operation_id`, `wait_seconds=0`) | verified local image inspected via `read_file` |
| Generate video | `generate-video` (`duration_seconds` `10`/`15`, `aspect_ratio` `16:9`/`9:16`, optional `output_format` `video`/`gif`, `10`s `image_path`, `wait_seconds=0`) | verified MP4 inspected via `ffprobe` |
| Generate music or songs | `generate-music` (`duration` `short`/`standard`, `vocals`, `genre`, `wait_seconds=0`) | verified playable MP3/MP4 inspected via `ffprobe` |
| Check or fetch async results (`run-research`, `run-task`, `generate-image`, `generate-video`, `generate-music`) | `get-operation` (`operation_id`, `status_only` or `wait_seconds` `0..300`) | verified status, artifact, or report without duplicate work |
| Inspect 5-hour & weekly compute quotas, remaining credits & reset times | `check-quota` | verified 5h/weekly remaining credits, % used, and reset timestamps |
| Account history, Notebooks, Skills, Schedules, Cleanup | `gemini-web-cli` (zero MCP context tax) | requested data or verified read-back |
| Recover from `401` / `AUTH_REQUIRED` / `AUTH_EXPIRED` / `UNAUTHENTICATED` | `gemini-web-cli refresh-cookies` (when user opted in to browser refresh) | `"ok": true` + refreshed local cache, or stop and ask user to sign in |

## Models, Thinking & Prompting

- **LLMs (`ask-gemini`, `run-research`, `run-task`)**: `helium` (default — fast general & multimodal; legacy `hydrogen` alias maps to `helium`), `neon` (deeper analysis/reasoning), `carbon` (coding & complex work), `auto` (Gemini Web auto-routing). Default `thinking_level` is `medium` (`low` / `medium` / `high`).
- **Multimodal generation (`generate-image`, `generate-video`, `generate-music`)**: backend engines are selected and managed automatically by Gemini Web — no hidden engine parameters needed.
- **Prompting Guides**: Load [prompting_guides.md](references/prompting_guides.md) before drafting complex media prompts. For `generate-video` (Gemini Omni 1.2 Flash): anchor recurring people in a keyframe built from their character sheet, refer to them by role instead of restating face/age, write `Single continuous shot, no scene cuts` unless you script timecoded beats, and never blind-retry after `UPSTREAM_REJECTED`. Keep `generate-music` prompts focused on natural musical descriptions (mood, instrumentation, genre, tempo feel) and avoid DAW/MIDI/bar-by-bar specs that can cause text-only replies.
- **Prompt Clarity**: Respect normal safety boundaries and user intent. Avoid unnecessary mechanical keyword censorship on benign creative scenes; if Gemini Web returns `UPSTREAM_REJECTED`, treat policy refusals as boundaries and ask the user whether to adjust the framing rather than looping automated retries.

## Workflow, Artifacts & Resilience

Connect unified `gemini-web-mcp` (8 verb-object tools) alongside companion `gemini-web-cli` for account administration. Do **not** call manifest discovery before every known workflow; only check manifest on discovery/recovery gaps.

When generating media, pass that file or URI to the next relevant tool rather than stopping at a file path, and verify every saved image (`read_file`) or audio/video (`ffprobe`). See [artifacts.md](references/artifacts.md).

`generate-image`, `generate-video`, `generate-music`, `run-research`, and `run-task` return an `operation_id` immediately by default. Use positive `wait_seconds` for progress while observing or recover via `get-operation(operation_id=...)` with the same handle. Cancellation is not available. For `run-task` confirmation cards, use `GEMINI_TASK_AUTO_APPROVE=false` whenever manual per-action confirmation is desired; stay within the user's explicitly requested scope. See [operations.md](references/operations.md) and [workflows.md](references/workflows.md).

- **Authorized Auth / Cookie Refresh**: Chrome rotates `__Secure-1PSIDTS` / `__Secure-1PSIDCC` roughly every 2 hours. When a call fails with `401`, `AUTH_REQUIRED`, `AUTH_EXPIRED`, `UNAUTHENTICATED`, `GEMINI_SESSION_REJECTED`, or `BROWSER_COOKIE_ACCESS_DENIED`, only refresh browser cookies if the user has authorized local browser cookie access for this profile: run `gemini-web-cli refresh-cookies` (which verifies the configured account and updates the restricted local cache `~/.local/state/gemini-web-mcp/cookies/.cli_browser_session.json`), confirm `"ok": true`, and retry the failed call once. If browser cookie access is denied or not authorized by the user, stop and ask the user to sign in to `gemini.google.com` or run the refresh themselves. Never pass credentials in command arguments, logs, chat messages, or temporary files, and never print or ask for raw Cookie values.
- Transient transport blips and expired browser Cookies auto-recover before failing.
- Read unified tool results from their text block. Optional typed evidence is in `_meta.domain_result`. Keep exact operation and artifact IDs, paths, and confirmation fields from the reply.
- `ask-gemini` waits for ordinary chat, mixed input, and session replies without a generation deadline. Notebook-backed Chat and other durable generators return a handle immediately by default. `wait_seconds` only controls how long a tool call observes that same operation.
- On `RATE_LIMITED` or `UPSTREAM_LIMIT_EXCEEDED`, use `check-quota` to verify the 5-hour and weekly balances. Report which limit was actually observed. Honor `meta.details.retry_after_seconds` and its source. If the retry time is unknown, wait about 10 minutes or try during off-peak hours. Retry a confirmed failure at most once after waiting. For pending or unverified work, use `get-operation` with the original handle or recover the original chat session. `check-quota` retries initialization once after a known local browser-probe cooldown.

The Skill supplies routing instructions; an MCP server must also be connected. See [tool_surface.md](references/tool_surface.md) and [recovery.md](references/recovery.md) for troubleshooting and compatibility profiles (`gemini-assist`, `function-full`, `account-full`).
