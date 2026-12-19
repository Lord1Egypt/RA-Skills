# Model & Tool Routing — December 2026 Edition

Updated for **December 16, 2026**. Always separate **prompt text** from **API/harness configuration**, and verify breaking schema changes before emitting API payloads.

---

## 1. Frontier Reasoning & Agentic LLMs

### Anthropic Claude (Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5)
- **Model Selection:**
  - `claude-fable-5-2` (and Mythos 5.2 for verified cyber/bio orgs): Highest-capability long-horizon planner & orchestrator. API default effort: `high` (`low`/`medium`/`high`/`xhigh`/`max`).
  - `claude-opus-5-5`: Recommended daily workhorse for complex agentic coding, code review, and enterprise work ($4/$20, 30%+ faster than Opus 5). Default effort: `medium` (matches Opus 5 `high`).
  - `claude-sonnet-5-5`: Speed + strong literal instruction following.
  - `claude-haiku-5-5`: Fast, economical execution workers and high-volume classification.
- **Hard December 2026 API Rules (Breaking if Violated):**
  - **Removed sampling params:** Anthropic API `2026-10-21` removed `temperature`, `top_p`, and `top_k` — sending them returns **400**.
  - **Adaptive thinking only:** `budget_tokens` returns **400** on Claude 4.7+; `thinking: {type: "disabled"}` returns **400** on Opus 5.5 and Fable 5.2. Control depth via `output_config.effort` (or per-message effort beta to preserve prompt cache).
  - **No assistant prefills:** Prefilling the last assistant turn returns **400** on Claude 4.6+. Use Structured Outputs, XML tags, or direct rules (`"Respond directly without preamble"`).
  - **Preserved thinking prefix integrity (Fable 5.2):** Keep message histories append-only; editing `system`, `tools`, or earlier turns invalidates thinking blocks and fails prefix checks (400) unless using compaction/context editing.
  - **Safeguard `reasoning_extraction`:** Never ask Claude to print its internal thinking trace in response text. Ask for concise rationale + evidence, or read `display: "summarized"` / `"updates"` thinking blocks via API.
- **Model-Specific Prompting Levers:**
  - **Fable 5.2 code ownership:** Adding `"You are the owner and long-term maintainer of this codebase, and its design is up to you."` raises duplicate-code consolidation from <10% to ~75% (at +70–80% output tokens); **omit** it when strict minimal diffs are required.
  - **Anti-early-stop (Fable 5.2 at `low`/`medium` & Opus 5.5 unattended):** Add explicit persistence guidance telling it to resolve ordinary tool/timeout errors within scope and never end a turn merely announcing the next step.
  - **Opus 5.5 multi-agent time signals:** Appending elapsed/budget lines (e.g., `elapsed 240s / 900s`) reliably increases parallel delegation speed without dropping quality.
  - **Sonnet 5.5 literalism:** State explicitly when a rule applies to every item or file.

### Claude Code CLI / Desktop / Cloud (v2.1.335+)
- **Parallel Primitives:** Use **Subagents** for bounded parallel tasks returning summaries; **Agent View** (`claude agents`) for parallel background sessions; **Worktrees** (`--worktree` or subagent isolation) whenever parallel writers might touch overlapping paths; **Agent Teams** when workers must message each other directly; **Dynamic Workflows** (`/workflows`) and `/batch` for 5–30+ worktree-isolated migrations/audits.
- **Interactive Triggers & Checks:**
  - Typing `ultrathink` in an interactive terminal prompt raises that single turn to `xhigh` effort (does not apply on third-party clouds like Bedrock).
  - `"be ambitious: ..."` expands conservative default scope to cover edge cases, error states, and keyboard/accessibility polish.
  - Built-in verification & hygiene: `/verify`, `/run`, `/code-review`, `/goal`, Stop hooks for deterministic pass gates, `/doctor prompt-audit`, and `/claude-api harness-audit`.
- **What to Leave Out:** Do not bloat `CLAUDE.md` (>200 lines) with codebase layouts Claude can read itself or ALL-CAPS emphasis; put hard rules in hooks/permissions and team procedures in skills.

### OpenAI GPT-6.3 Astra, 6.2 Sol, 6.1 Terra & Codex (0.177.x)
- **Model Selection (Dec 2026):**
  - `gpt-6.3-astra` (shipped Dec 11, 2026): Flagship for multi-service engineering, frontend design, Blender/3D, native audio/video QA, and up to 24-hour Persistent runs. API context: 1.05M (922K in / 128K out; <=272K input $8/$0.40 cached/$40; >272K doubles). Codex default: 272K (up to 872K in `config.toml`). 3x quota on paid plans vs 6.2.
  - `gpt-6.2-sol` ($2/$10): OpenAI's pick for routine single-file edits and everyday chores.
  - `gpt-6.1-terra` & **OpenAI Skydive** (Dec 14, 2026): Real-time computer control with live interruption/steering.
  - `gpt-6-luna` / `gpt-5.6-sol|terra|luna`: Maintain legacy compatibility only when explicitly selected.
  - `o3` / `o4-mini`: Reasoning-native — short, zero-shot outcome specs only; zero CoT scaffolding.
- **Hard December 2026 API & Codex Rules:**
  - **BREAKING schema removals on GPT-6.3 Astra:** `reasoning.mode: "pro"` and `service_tier: "ultrafast"` trigger **hard API errors** (delete `pro`, map `ultrafast` to `"fast"` or omit). No custom `temperature` or `top_p`. Use Responses API (`POST /v1/responses`) for tool calling on Astra and GPT-6.1 Sol.
  - **Effort & Persistent Mode:** Supported effort values on `gpt-6.3-astra`: `medium` (recommended daily default), `high`, `xhigh`, `max`, `persistent`. Persistent Mode (`/persistent`, `/goal`, `∞` toggle, or API `24h` deadline + `clock` tool) **requires** an automated verification check (tests/typecheck/visual diff) — never enable Persistent Mode on open-ended unverified tasks, especially because OpenAI's System Card records a 29.28% ignored-warning rate on 6.3 Astra.
  - **Prune legacy `AGENTS.md`:** OpenAI explicitly advises deleting old generic formatting, style, and frontend boilerplate rules written for weaker models; keep only architecture invariants, security boundaries, and schemas.
  - **Native Audio & Video QA (`input_audio`, `video_read`):** Feed raw recordings directly instead of wrapper transcripts; instruct Astra to watch its own rendered clips end-to-end with audio before reporting (`video_read` server execution + audio-first timestamp search cuts cost ~95%).
  - **Codex Steering & 128-Agent Warning:** Enter steers mid-turn; Tab queues next turn. Raising `max_agents` toward 128 with persistent sub-agents burns quota extremely fast — always cap wave size, enforce worktree isolation, and pair strong orchestrators (e.g., Opus 5.5 or Fable 5.2) with Astra workers on unstructured multi-goal tasks where Astra tends to drift.

### Google Gemini 4 & Antigravity
- **Model Selection (Dec 2026):**
  - **Gemini 4 Neon** ($3/$15, $0.15 cached), **Gemini 4 Hydrogen**, **Gemini 4 Carbon**: Current flagship Gemini 4 tier for deep reasoning, multimodal, and agentic coding (1M context).
  - **Gemini 4 Live / Live Translate** (Dec 2, 2026): Real-time voice/multimodal interaction.
  - **Gemini 3.8 Flash / 3.6 Flash**: High-speed economical worker tier.
  - **DEPRECATION ALERT:** `gemini-4-argon` was **deprecated December 15, 2026** — never output it for new work; route to Neon/Hydrogen/Carbon instead.
- **API & Prompting Rules:** Use `thinking_level` (`low`/`medium`/`high`), not `thinking_budget`; sampling parameters and prefilled model turns are deprecated/400 (July 2026). Always include citation grounding anchors (`"Cite only verified sources; write [uncertain] otherwise"`) and labelled format examples.
- **Antigravity IDE:** Outcome-based task briefs, inspect/approve implementation plan Artifacts before execution, include Playwright/browser checks at `375px` and `1440px`, explicit approval gates for destructive commands.

### xAI / SpaceXAI (Grok 4.7, Grok 4.6)
- **Models:** `grok-4.7` (Sept 2026, 2.1T, 500K context, $2/$6; supported in Grok Build, Cursor, API) and `grok-4.6` (500K context, `low`/`medium`/`high`/`xhigh` reasoning; cannot disable reasoning). Note: Grok 5 has not shipped as of December 16, 2026.
- **Prompting & Caching:** Structure as `Goal / Context / Constraints / Tools & Permissions / Done`. Explicitly require Web Search or X Search + citations for realtime claims. Use `prompt_cache_key` (Responses) or `x-grok-conv-id` (Chat Completions) and keep stable instructions at the front.

### Open-Weight & Reasoning Models (Dec 2026)
- **Qwen4 Max / Qwen3:** Detect thinking vs non-thinking mode; in thinking mode treat like `o3` (lean goal + format, zero CoT); in Qwen 2.5/non-thinking instruct use explicit roles and JSON schemas.
- **DeepSeek-R1 / DeepSeek V4.1 Flash (MIT):** Reasoning-native; short clean instructions, zero CoT; add `"Output only the final answer, no reasoning tags"` when `<think>` blocks aren't wanted.
- **MiniMax M4 / M3 / M2.7, Kimi K3.1 Pro, GLM-5.4:** OpenAI-compatible; specify explicit schema; clamp MiniMax temperature `[0, 1]` where supported.
- **Ollama / Llama / Mistral:** Always confirm exact loaded model first; provide a Modelfile system prompt; keep instructions flat, short, and concrete without deep XML nesting.

---

## 2. Agentic IDEs, App Builders & Computer-Use Agents

| Tool Category | Key Prompting Requirements |
|---|---|
| **Cursor / Windsurf** | Exact `file/path.ext` + function/component name + current vs. desired behavior + `Do NOT touch` list + language/version + binary `Done when:` gate |
| **Cline** | Starting state, target state, strict file allowlist, approval gates for terminal commands and dependency installs |
| **GitHub Copilot** | Exact function signature, docstring/comment contract, input/return types, edge cases, and explicit prohibitions right above cursor |
| **Bolt / v0 / Lovable / Figma Make / Google Stitch** | Exact stack & version, what NOT to scaffold (no unrequested auth/dark-mode bloat), component/Figma frame names, Material Design 3 spec for Stitch |
| **Devin / SWE-agent** | Strict filesystem scope, explicit starting/target state, forbidden actions list, and Outposts hardware permission boundaries (Dec 2026) when accessing local GPUs/machines |
| **Perplexity / Manus 2.0 Max** | Search vs. Analyze vs. Compare mode + mandatory grounding citations for Perplexity; outcome + deliverable artifact type + confidence flags for Manus |
| **Computer-Use (OpenAI Skydive / Atlas, Claude in Chrome, Perplexity Comet/Computer, OpenClaw)** | Describe target outcome and screen criteria rather than click-by-click steps; explicit read-only vs. write scope; mandatory stop before purchases, form submissions, logins, or external messages |

---

## 3. Multimodal, 3D, Game Engines, Video, Voice & Automation

| Domain & Tools | Exact Syntax & Dec 2026 Best Practices |
|---|---|
| **Image — Midjourney** | Comma-separated descriptors (not prose): subject first, style, mood, lighting, composition + trailing flags (`--ar 16:9 --v 6 --style raw --no watermark, text`) |
| **Image — Nano Banana 3 / Nano Banana 2** | Clear subject + art style + framing/lighting + camera/lens notes; state text placement literally if typography is needed; explicit negative exclusions |
| **Image — DALL-E / GPT Image** | Rich natural prose separating foreground/midground/background; specify `"no text unless explicitly requested"`; detect Generate vs. Edit mode |
| **Image — Stable Diffusion / Flux** | Weighted tokens `(keyword:1.3)` for SD 1.5/SDXL (natural language for Flux); mandatory Negative Prompt; CFG `7–12`, steps `20–50`, divisible-by-64 dimensions |
| **Image — ComfyUI** | Always confirm checkpoint (SD1.5 / SDXL / Flux) and output two separate blocks: `POSITIVE PROMPT` + `NEGATIVE PROMPT` + sampler/CFG/steps/resolution |
| **Reference Image Editing** | Instruct user to attach reference image first; describe **delta only** (what stays identical vs. exact change + magnitude + negative constraints) |
| **3D Assets (Meshy, Tripo, Rodin)** | Style (`low-poly`, `stylized`, `PBR realistic`) + subject + primary materials + export format (`GLB`/`FBX`/`STL`) + poly budget + `T-pose`/`A-pose` for rigging + negative (`no base, no floating parts`) |
| **3D & Game Engines (Blender Python, Unity 6.2+ AI, Roblox Studio, UE5)** | **xQc/Potto rules:** Confirm exact project root & `.uproject`/scene path first; separate **bones/gameplay loop** from **visual polish**; use exact technical terms (`global illumination`, `navmesh`, `ragdoll physics`, `material instance`); build props in isolated preview scenes and pass static + motion + scale verification before integrating into main scene |
| **Video (Sora 2, Runway, Kling, PixVerse V7, Seedance 2.5, LTX, Dream Machine)** | Direct like a cinematographer: explicit camera motion (`dolly in`, `handheld tracking`, `static tripod`), duration, shot cut style, physics/contact cues, lighting & lens; self-watch QA for frame-rate jitter and audio sync |
| **Audio & Voice (Lyria 4, ElevenLabs)** | For Lyria 4: genre, BPM, instrumentation, mix/mood arc. For ElevenLabs: emotion, pacing, pauses, and word emphasis markers directly |
| **Workflow Automation (Zapier, Make, n8n)** | Numbered step chain: `Trigger App + Event -> Filter/Transform -> Action App + Exact Field Mapping`; state auth assumptions without pasting secrets |
