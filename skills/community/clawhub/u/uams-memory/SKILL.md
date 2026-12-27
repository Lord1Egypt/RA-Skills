---
name: uams-memory
version: "1.0.4"
display_name: 跨AI共享记忆系统
display_name_en: Cross-AI Shared Memory System
description_zh: 把 WorkBuddy / Claude / Codex / Trae / Kiro 的记忆统一成一套公地：一键部署、跨AI随时调取，切换AI不再重复解释背景、丢习惯、忘决策；内置纯标准库 MCP server，Claude Code / Cursor / Codex 一行接入；写入强制带来源+替代机制+审计日志，记忆不腐化；纯Python零依赖、本地优先、数据不上云。
description_en: Unify memory across WorkBuddy, Claude, Codex, Trae and Kiro into one shared commons — one-command setup, cross-agent recall, zero re-explaining when switching AIs; pure-Python, zero-dependency, local-first, no cloud.
description: 跨AI/跨Agent统一长期记忆工具（基于UAMS引擎）。当用户要搭建共享记忆、让多个AI共用一套记忆、停止在切换AI时重复解释背景、把项目状态/偏好/决策在多个AI间同步、连接记忆到Claude Code/Cursor/Codex、用MCP让Agent共享记忆、本地优先或隐私优先的AI记忆方案、工具无关的记忆系统（不绑定某个AI厂商）、可携带可迁移的记忆仓库、AI记忆防重复防丢失、告别每个AI各记各的私有笔记时使用。支持WorkBuddy/Claude/Codex/Trae/Kiro/DSH多身份路由，纯Python标准库实现，零第三方依赖，记忆存本地Markdown/JSON文件。
author: FirmwareSmith
allowed-tools: Read, Write, Bash, Glob, Grep
agent_created: true
examples_zh:
- "把 Claude Code 和 Codex 的记忆接进来，共用 WorkBuddy 那套"
- "切换 AI 时不要再重复解释项目背景"
- "查一下这条规矩最早是谁定的、有没有被后来的版本替代"
examples_en:
- "Connect Claude Code and Codex to the memory shared with WorkBuddy"
- "Stop re-explaining project background when switching agents"
- "Trace which rule superseded this decision and when"
---

# 跨AI共享记忆系统（UAMS）1.0.4

> 一句话：让 WorkBuddy / Claude / Codex / Trae / Kiro 共用一套记忆——切换AI不重喂背景、不丢习惯、不忘决策。纯Python零依赖，本地优先，不碰云。

## 什么场景该用它

- **切到另一个AI要重喂背景**：原生记忆各写各的，换工具就失忆。UAMS 是共享公地，**需要历史上下文时按任务关键词定向检索**即可。
- **习惯/规矩随AI变**：全局偏好写进 UAMS，哪个 AI 都读得到，不会换个人设就跑偏。
- **记忆越写越脏、互相矛盾**：写入有硬校验 + `supersedes` 替代旧条目 + 审计日志，不会半年成一锅粥。
- **换机器/换人带不走**：本地 Markdown/JSON 文件 + 零依赖，clone 即跑，不绑死某 AI 账号。

## 可信度

- 引擎纯 Python 标准库，零第三方依赖，无需 pip install、无需联网。
- 自带跨进程写锁，多 AI 并发写不会损坏 JSON。
- 内置沙盒自测覆盖 init / 引擎部署 / 入口对齐 / MCP 握手 / 4 工具 / 跨身份读回 / 并发写安全。
- 记忆是本地可读文本文件，可随身迁移、可版本管理，**不上云**。

## 试试这样用（复制发给你的 AI）

装上本技能后，把下面任意一条直接复制发给 AI，即可看到效果：

1. **一键搭建共享记忆**：「帮我把 UAMS 共享记忆系统装好：初始化记忆库，并接入我的 Claude Code，以后切换 AI 不用重复解释背景。」
2. **接入 MCP 客户端**：「把 UAMS 的 MCP server 配到 Cursor / Claude Desktop，让我能直接检索和写入跨 AI 记忆。」
3. **跨 AI 找回上下文**：「查一下我共享记忆里关于 XX 项目的方案和进度（不管当初是哪个 AI 写的）。」
4. **固化一条偏好**：「把这条写进我的共享记忆：亮色界面文字用纯黑，层级靠字号和字重区分——以后每个 AI 都要遵守。」
5. **记忆体检**：「看看我的 UAMS 记忆库状态，有没有过期或互相矛盾的条目，列出来我确认。」

## Overview

UAMS (Universal AI Memory System) turns memory from "each AI's private notes" into a
**shared, governed, portable commons**. Every AI routes through `--ai-identity`, so a
note written by WorkBuddy is retrievable by Claude, Codex, or any other configured agent
(tool-independent by design). The engine is pure Python standard library — no pip
install, no cloud, no third-party dependency.

This skill bundles everything needed to bootstrap and use UAMS:

- `scripts/init_uams.py` — one-command init that deploys the engine and **pre-seeds the
  write-source authority state** so a fresh user can write immediately (no migration gate).
- `scripts/mcp_server.py` — pure-stdlib MCP stdio server exposing `uams_discover`,
  `uams_status`, `uams_search`, `uams_write` for Claude Code / Cursor / Codex.
- `scripts/selftest.py` — sandbox self-check proving the package works.
- `uams/` — the engine (frozen, portable copy; constants derived from file location / home).
- `references/README.md` — full user guide (concepts, commands, pitfalls, competitors).
- `assets/` — copy-paste onboarding snippets for each AI.

## When to Use

- User asks to set up shared/cross-agent memory, or to stop re-explaining context when
  switching AIs.
- User wants to connect their memory to an MCP-capable client (Claude Code, Cursor, Codex).
- An agent should persist or recall project state, preferences, or decisions across
  sessions and tools.

## Quick Start (CLI)

To initialize a brand-new UAMS root:

```bash
python scripts/init_uams.py --uams-root "<your-uams-root>"
```

Then verify authority:

```bash
python "<your-uams-root>/uams/uams_memory.py" \
  --ai-identity workbuddy --uams-root "<your-uams-root>" status
# Expect: "uamsAuthoritative": true
```

The initializer also writes the entry map `UAMS_ENTRY.json` / `UAMS_ENTRY.md` one level
above the root, matching what the engine's `discover` command reports.

## Connect via MCP (most convenient)

For MCP-capable clients, run the bundled server instead of per-AI hooks:

```bash
python scripts/mcp_server.py --uams-root "<your-uams-root>"
```

Register it in the client's MCP config (e.g. Claude Desktop `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "uams": {
      "command": "python",
      "args": ["<path>/scripts/mcp_server.py", "--uams-root", "<your-uams-root>"]
    }
  }
}
```

After restart, the client sees `uams_discover / uams_status / uams_search / uams_write`.
The server adds a cross-process write lock so concurrent agents cannot corrupt JSON.

## Per-AI Onboarding (alternative to MCP)

Copy the relevant snippet from `assets/` into each AI's entry config:

| AI | File in `assets/` | Where to paste |
|---|---|---|
| WorkBuddy | (this skill, auto-loaded) | — |
| Claude | `assets/claude_claude_md.md` | append to `CLAUDE.md` |
| Codex / Trae / Kiro / DSH | `assets/generic_prompt.md` | entry memory / project rules |

**Critical:** every AI that should share memory must be onboarded. Onboarding only one
AI leaves the others blind when switched to.

## On-Demand Retrieval (do NOT auto-load memory on every session/task)

Only retrieve memory when the **current task actually needs** past context (project state,
past decisions, user preferences) or the user asks for it. Do **not** run a global memory
search as an unconditional startup step, and do not load the whole memory store into
context — it may contain unrelated sessions' data.

When retrieval is needed, scope it to the task:

```bash
CLI="<root>/uams/uams_memory.py"
# 1) locate root (only if not configured yet)
python "$CLI" --ai-identity workbuddy --uams-root <root> discover
# 2) verify authority before any write (must show uamsAuthoritative: true)
python "$CLI" --ai-identity workbuddy --uams-root <root> status
# 3) task-scoped search: specific keywords + the matching project; never dump everything
python "$CLI" --ai-identity workbuddy --uams-root <root> search "<task keywords>" --scope project-active --project-path "<project>"
```

**Privacy note**: memory is stored locally, but retrieved entries are placed into the
AI context and may be sent to the model provider (hosted LLM) you are using. Do not store
credentials, tokens, private keys, or sensitive personal data in shared memory; confirm the
content is appropriate for the current model provider before writing or retrieving it.

## Write Rules (skip these and memory rots)

- Confirm `uamsAuthoritative: true` via `status` before writing.
- Non-`note` types require a stable `--subject`; `confirmed` requires `--source`.
- Update a topic with `--supersedes <oldEntryId>` — never stack contradictory entries.
- Never write credentials / tokens / secrets; never write unverified speculation.
- Project memory: `register-project --project-path <root>` first, then write with
  `--project-path`.

## Safety & Reversibility

- The MCP server exposes only `discover / status / search / write` — no delete / reset /
  migrate. `write` only appends (atomic + locked); it never mutates or deletes old data.
- Pointing the server at an existing root uses that root's own `uams/` engine; it never
  copies or overwrites the engine.
- Read-only access (`discover / status / search`, never `write`) has zero content risk.
- To disconnect: remove the `mcpServers.uams` block from the client config. To undo a
  written entry: write a `--supersedes` correction, or delete its file under
  `memory/global/` or `memory/<identity>/`, then run `health --repair`.

## Boundaries (what this skill does NOT do)

- **No semantic / vector search**: retrieval is token-based over local Markdown/JSON;
  long-document semantic recall is weaker than vector solutions (the trade-off buys
  zero dependencies and full auditability).
- **No multi-machine sync**: single-machine local memory. Cross-machine sync is done
  by putting the whole uams-root into git (it is plain files).
- **Does not replace AI reasoning**: UAMS only stores / retrieves / governs memory;
  it never makes decisions for the agent.
- **No cloud hosting**: all data stays local by design; any future cloud sync would
  be a separate opt-in backend service, never the default.

## Self-Check

Run the bundled verification in a throwaway sandbox:

```bash
python scripts/selftest.py
```

It confirms init, engine deploy, entry-map alignment, MCP handshake, all four tools,
cross-identity read-back, and concurrent-write safety.

## Resources

- `@references/README.md` — full guide: pain points, concepts, quick start, MCP setup, per-AI onboarding.
- `@references/faq.md` — FAQ, safety of pointing at an existing root, known limits.
- `@references/write-spec.md` — write rules, parameters, command table (read before any write).
- `@references/competitor-comparison.md` — how UAMS compares to Mem0 / Muninn / MARM.
- `@references/MARKETPLACE.md` — marketplace listing copy (maintainer use).
- `assets/claude_claude_md.md`, `assets/generic_prompt.md`,
  `assets/global_preferences.template.md` — per-AI onboarding snippets.
- `assets/icon.png`, `assets/cover.png` — marketplace icon (512x512) and cover art.
