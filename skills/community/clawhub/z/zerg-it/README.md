<p align="center">
  <img src="assets/zerg-it-banner.png" alt="ZERG IT" width="720" />
</p>

# ZERG IT

**A single-skill December 2026 engine uniting xQc's 10x parallel AI sub-agent swarming with an upgraded December 2026 Prompt Master translator.**

> *"Swarm is cool, it's like some cool buzzword people use these days, these people are living in the past... When I say 'Zerg it', it means you are doing swarming times 10, so that you know that I mean business on token smashing."*
> — **xQc**, December 13, 2026

Instead of shipping six fragmented skills or multiplying ambiguous prompts across dozens of colliding workers, **ZERG IT** puts two tightly coupled systems inside one portable `SKILL.md`:

1. **Mode A — Zerg Swarm Orchestrator:** Translates raw voice or text intent into bounded worker contracts, fans out genuinely independent slices across parallel sub-agents or Git worktrees, runs blind head-to-head bake-offs (`"go to war"`), captures narrated playtests silently (`"spawn me in"`), and merges serially behind real verification proof.
2. **Mode B — Prompt Master 2026:** Rewrites, audits, decompiles, or creates load-bearing prompts for 35+ December 2026 models and tools (`Claude Fable 5.2`, `Opus 5.5`, `GPT-6.3 Astra`, `Codex`, `Gemini 4 Neon`, `Grok 4.7`, `Nano Banana 3`, `Sora 2`, `UE5`, `Roblox`, `Blender`) using PAC2026 attention architecture and modern non-deprecated API rules.

---

## Origin Story: StarCraft to "Rage Coding" (December 8–13, 2026)

- **StarCraft Roots:** In *StarCraft*, the Zerg overwhelm opponents with relentless waves of cheap, fast, specialized units rather than waiting on a single heavy unit.
- **December 8, 2026 ("Rage Coding"):** With zero prior coding or Git experience, streamer Félix **"xQc"** Lengyel began building games in Roblox (*Rot Run*) and Unreal Engine 5 live on stream by talking into a microphone at Claude Code and OpenAI Codex.
- **Engineering Discipline Meets Stream Chaos:** OpenAI Codex lead **Thibault Sottiaux (Tibo)** walked xQc through configuring up to **128 persistent sub-agents** (`"don't try this at home"`), while AI educator **Lauren "Potto" Tan** introduced core game-dev guardrails: lock core gameplay before visual polish (*"bones first"*), and use exact technical vocabulary (`"global illumination"`) instead of loose vibes.
- **December 13, 2026 ("Zerg it"):** Deciding `"swarm"` was already yesterday's buzzword, xQc coined **`"Zerg it"`** — swarming times 10, maximum parallelism, blind bake-offs between competing runs, and *"token smashing"* speed.
- **Why Zerging Needs a Translator:** Throwing 128 agents at `"I want a New York rat"` just produces 128 chubby pet mice editing the same file at once. **ZERG IT** solves both failure modes: it runs **Slop-to-Spec Translation** before Wave 1, enforces **1 owner per file / Git worktrees**, ramps heavy local processes safely (2–4 start), and merges serially behind verified proof.

---

## Architecture

```mermaid
flowchart LR
    U["1. Raw Prompt or Voice Slop"] --> G["Mode Router (SKILL.md)"]
    G -->|"Prompt Writing or Audit"| PM["Mode B: Prompt Master 2026"]
    PM --> OUT1["1 Copyable Block + Strategy Note"]
    G -->|"Zerg Swarm or Bake-Off"| S1["Stage 1: Ingest Slop + Survive First"]
    S1 --> S2["Stage 2: Refine & Rebuild (6-Part Spec)"]
    S2 --> S3["Stage 3: Analyze Intensity (Solo / Swarm / Zerg / Supercook / Bake-Off)"]
    S3 -->|"Parallel Wave (PAC2026 Briefs)"| S4["Stage 4: Deploy Disjoint Swarms"]
    S4 --> S5["Stage 5: Execute, Serial Merge & Proof"]
```

---

## Installation

### 1. Open Skills CLI (Recommended — Claude Code, Codex, Cursor, OpenCode, Copilot)

```bash
npx skills add thijnperd/ZERG-IT
```

Add `-g` to install globally across all repositories.

### 2. Claude Code (Manual Clone)

```bash
# Personal (all projects)
git clone https://github.com/thijnperd/ZERG-IT.git ~/.claude/skills/zerg-it

# Or project-scoped (shared with team in repo)
git clone https://github.com/thijnperd/ZERG-IT.git .claude/skills/zerg-it
```

### 3. claude.ai (Web / Desktop ZIP Upload)

`SKILL.md` strictly uses the **6 cross-vendor Agent Skills open-standard frontmatter fields** so `claude.ai` and the Anthropic Skills API never reject it with `Unexpected key(s)`.

1. Download the repository ZIP from GitHub (**Code -> Download ZIP**) or zip `SKILL.md`, `LICENSE`, and `references/` into `zerg-it.zip`.
2. Upload via **claude.ai -> Customize -> Skills -> Upload a skill**.

### 4. OpenAI Codex CLI / App

```bash
git clone https://github.com/thijnperd/ZERG-IT.git ~/.agents/skills/zerg-it
# Invoke explicitly with $zerg-it or naturally via trigger phrases
```

### 5. Cursor, Antigravity, and Grok Build

- **Cursor / Antigravity / Grok Build:** Copy or symlink the repo folder into `.agents/skills/zerg-it` (workspace) or `~/.agents/skills/zerg-it` / `~/.gemini/config/skills/zerg-it` (global), or install via `npx skills add thijnperd/ZERG-IT`.

---

## Usage Examples

### 1. Zerg Wave (10x Parallel Feature Build)

```text
zerg it: build a player leaderboard, daily login rewards, shop UI, and end-to-end tests.
Bones first, no unrequested auth, verify everything passes before merging.
```

### 2. Blind Bake-Off ("Go to War")

```text
go to war: build 3 completely different landing page hero layouts for this CLI tool.
Show them side by side under neutral labels and hide who made which until I judge.
```

### 3. Narrated Playtest Loop ("Spawn Me In")

```text
spawn me in on the latest build — I'm going to narrate bugs out loud.
Don't speak when I'm speaking; collect my notes, diagnose root causes, and dispatch fixes.
```

### 4. Raw xQc Voice-Slop Pipeline (`Slop -> Refine -> Analyze -> Deploy -> Execute`)

```text
I don't want some workaround, okay? I want five tower models, simple simple, do all of this.
Swarm this like crazy—200 agents, a dank amount of sub-agents, offload to Claude, to Opus,
mass distributed it, zerg it, go! It has to just work.
```

`ZERG IT` strips filler, locks `"no workaround"` + `"simple, simple"` (bones-first base meshes), analyzes intensity (routes to **Zerg** with 5 isolated asset slices + safe 2–4 local render ramp + cross-model offload), deploys disjoint worker briefs, and executes to verified scale renders.

### 5. Prompt Master 2026 Mode (Write, Fix, or Adapt Any Prompt)

```text
Fix this prompt for GPT-6.3 Astra in Codex:
"fix my auth bug, think step by step, set temperature 0.2 and pro mode"
```

### Quick Spellbook

| Spell | Action |
|---|---|
| `zerg it` / `mass distributed` / `dank amount of sub-agents` | Translate slop -> analyze intensity -> max disjoint slices + cross-model offload |
| `swarm it` | Split into disjoint slices (1 owner per file) -> launch parallel wave |
| `swarm everything` | Standing order: swarm every non-trivial follow-up all session |
| `go to war` / `variants` | Run blind bake-off (`Variant A..N`), hide authors until roll-call verdict |
| `supercook` / `mega cook` / `token smashing` | Max parallel slices, variants, & QA depth with safe heavy-process ramp (2–4 start) |
| `no workarounds` / `it has to just work` | Lock zero-stub root implementation; forbid silent hacks or mocks |
| `spawn me in` / `that's a problem` | Verify latest build -> silent capture during narration -> immediate root-cause fix |
| `checkpoint` | Hold dispatches -> merge serially -> run QA/tests -> commit -> showroom |
| `tell everyone to hold` / `freeze` | Soft pause active workers / lock new features (fixes only) |
| `absolute cinema` / `garbage` | Freeze & breed winning variant / discard failed direction completely |
| `never ...` / `hash that` | Broadcast permanent rule to all teams / revoke prior rule |

See [references/power-words.md](references/power-words.md) for all 28 stream spells and modern December 2026 prompt phrasing.

---

## What's Updated for December 2026 (vs. `nidhinjs/prompt-master`)

| Area | Legacy `prompt-master` | Upgraded in **ZERG IT (Dec 2026)** |
|---|---|---|
| **Anthropic Claude** | Generic Claude 5 / 4.x notes | Explicit **Fable 5.2 / Mythos 5.2**, **Opus 5.5**, **Sonnet 5.5**, **Haiku 5.5**; `2026-10-21` removal of `temperature`/`top_p`/`top_k` (400); `budget_tokens` & prefill removals; Fable 5.2 code-ownership & prefix-integrity rules; Opus 5.5 elapsed-time signals; interactive `ultrathink` & `"be ambitious"` |
| **OpenAI & Codex** | Early GPT-6 / GPT-5.6 | Full **GPT-6.3 Astra** (Dec 11, 2026): 1.05M API / 272K Codex defaults, breaking removal of `reasoning.mode: "pro"` and `service_tier: "ultrafast"`, **Persistent `∞` mode** gated by automated verification, native `input_audio` & `video_read` self-watch QA, `AGENTS.md` rule pruning, **GPT-6.2 Sol**, **GPT-6.1 Terra / OpenAI Skydive** (Dec 14) |
| **Google Gemini** | Gemini 2.x / early 4 Argon | **Gemini 4 Neon / Hydrogen / Carbon / Live** & **Gemini 3.8 Flash**; explicit migration off **`gemini-4-argon` (deprecated Dec 15, 2026)**; `thinking_level` & sampling removal |
| **xAI & Ecosystem** | Grok 4.6 | **Grok 4.7** (Sept 2026) & **4.6** (`prompt_cache_key`, Grok Build); **Nano Banana 3**, **Sora 2**, **PixVerse V7**, **Seedance 2.5**, **Lyria 4**, **Devin Outposts**, **UE5 / Roblox** roots & preview isolation |
| **Templates & Patterns** | Templates A–N & Patterns 1–37 | Modernized A–N + **Template Z1–Z5** (Zerg Waves, Worker Briefs, Blind Bake-Offs, Playtest Ledger, Checkpoints) + **Patterns #38–42** (file collisions, 128-agent meltdown, slop multiplication, phantom progress, panic deletes) |
| **Skill Packaging** | Top-level `version:` key in `SKILL.md` | Pure **6-key `agentskills.io` open-standard frontmatter** (`name`, `description`, `license`, `compatibility`, `metadata`) with zero executable scripts for clean security scans |

---

## Repository Structure

```text
ZERG-IT/
├── SKILL.md                          # Core dual-mode orchestrator & Prompt Master skill
├── LICENSE                           # MIT License (with nidhinjs/prompt-master attribution)
├── README.md                         # Documentation & installation guide
├── assets/
│   └── zerg-it-banner.png            # README hero banner
├── references/                       # Progressive disclosure guides (1 level deep)
│   ├── prompt-translator.md          # PAC2026, 9-dim extraction, 6-part Slop-to-Spec translator
│   ├── model-routing-2026.md         # Dec 2026 rules for 35+ LLMs, IDEs, 3D, image & video tools
│   ├── templates.md                  # Templates A–N (Dec 2026) + Template Z1–Z5
│   ├── power-words.md                # High-leverage Dec 2026 wording, stop-doing list & 28 spells
│   └── patterns.md                   # 42 credit-killing and swarm-killing patterns
└── evals/                            # Positive trigger & negative non-trigger test cases
    ├── zerg-feature-wave/
    ├── zerg-blind-bakeoff/
    ├── zerg-slop-translator/
    ├── zerg-xqc-voice-slop/
    ├── prompt-master-rewrite/
    ├── negative-small-typo/
    └── negative-plain-question/
```

---

## Acknowledgements & License

- **MIT License** — see [LICENSE](LICENSE).
- Inspired by Félix **"xQc"** Lengyel's December 2026 AI vibecoding streams, OpenAI Codex lead Thibault Sottiaux's sub-agent swarming sessions, and Lauren **"Potto"** Tan's game-engineering guidance.
- Incorporates and upgrades prompt engineering architecture, diagnostic patterns, and templates adapted from [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) (MIT License, Copyright (c) 2026 Nidhin Joseph Nelson).