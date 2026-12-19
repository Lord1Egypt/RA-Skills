# December 2026 AI Power Wording, Anti-Patterns, and xQc Spellbook

Use this reference to replace outdated prompting crutches with wording that measurably steers frontier December 2026 models and executes xQc stream commands cleanly.

---

## 1. High-Leverage Prompting Wording (December 2026)

| Wording / Pattern | Target Model / Harness | What It Changes | When to Use vs. Skip |
|---|---|---|---|
| `"be ambitious: [list edge cases, error/empty states, polish]"` | Claude Code, Claude 5.x, GPT-6.3 Astra | Prevents conservative minimum-viable shortcuts; pushes full end-to-end implementation | Use on greenfield UI/features; **skip** on surgical bug fixes |
| `"You are the owner and long-term maintainer of this codebase, and its design is up to you."` | Claude Fable 5.2 | Raises duplicate consolidation from <10% to ~75% (measured by Anthropic), adds tests/cleanup | **Skip** when strict minimal diffs are needed (+70–80% output tokens) |
| `ultrathink` | Claude Code (interactive CLI) | Raises that single interactive turn to `xhigh` effort without changing saved defaults | Use for hard architecture/debugging turns; no effect via third-party cloud APIs |
| `"Work through ordinary obstacles (timeouts, failing tools, lint errors) within scope; stop only for a genuine user-only blocker or approval gate."` | Claude Fable 5.2 (`low`/`medium`), Opus 5.5, GPT-6.3 Astra | Cuts premature half-done turn endings in half | Essential for unattended runs and Zerg sub-agent briefs |
| `"Something is wrong here and I do not know why. Diagnose the root cause with file:line evidence before proposing a fix."` | GPT-6.3 Astra, Claude Opus 5.5 / Fable 5.2 | Triggers deep investigation instead of a superficial band-aid patch | Use for mysterious bugs instead of `"fix this now"` |
| `"If my suggestion conflicts with the code or data, say so and explain why."` | GPT-6.3 Astra, Claude 5.x | Prevents sycophancy; unlocks honest pushback backed by code evidence | Add to system prompts, `AGENTS.md`, or planning turns |
| `"Audit what you just built as the senior engineer who owns it in production. Rank top 10 issues with file:line/command/screenshot proof, fix top 3, prove each fix."` | GPT-6.3 Astra, Claude Opus 5.5 | Catches missing states, product gaps, and subtle regressions **inside the active full-context thread** | Run right after a major build before calling work done |
| `elapsed 240s / 900s` (or `"Time matters here: parallelize independent reads/work."`) | Claude Opus 5.5 multi-agent teams | Measurably accelerates parallel sub-agent dispatch and convergence | Use in orchestrator progress loops with an outer hard timeout |
| `"After rendering/building, inspect desktop (1440px) and mobile (390px) screenshots or watch the full clip end-to-end with audio; fix defects until clean."` | GPT-6.3 Astra (`video_read`), Antigravity, Playwright agents | Catches 24fps/60fps jitter, clipped text, and broken layouts models miss in text logs | Mandatory for UI, 3D, animation, and game prototypes |
| Exact technical nouns + negative exclusions (`"global illumination"`, `"street rat, NOT a cute pet mouse"`) | All models & 3D/Image tools | Eliminates generic stock "AI slop" defaults and wrong visual guesses | Always translate vague adjectives into technical nouns + explicit negatives |
| Positive format instructions (`"flowing prose paragraphs"`) + `Explain WHY` | Claude 5.x, Gemini 4 | Models generalize accurately from the *reason* and follow positive targets more cleanly than long `DON'T` lists | Use `"Explain why"` whenever a constraint affects judgment |
| Binary `Done when:` + imperative verbs (`"Refactor X to Y; Done when tests Z pass"`) | All coding & agentic models | Replaces subjective completion ("looks good") with objective verification | Mandatory in every Mode B prompt and Mode A worker brief |

---

## 2. What to STOP Saying in December 2026

| Outdated Habit | Why It Fails or Hurts Now | Modern December 2026 Replacement |
|---|---|---|
| `"Think step by step"` / `"Think harder"` | Ordinary prose, not an effort knob; actively degrades reasoning-native models (`o3`, `DeepSeek-R1`, `Qwen3 /think`) | Set `output_config.effort` / `/effort` / `thinking_level`, or use `ultrathink` in Claude Code interactive turns |
| `"Show your chain of thought"` / `"Print your internal reasoning"` | Triggers `reasoning_extraction` safety refusals on Claude Fable 5.2 / Opus 5.5 and leaks noise | Ask for **Auditable Reasoning**: conclusion, assumptions, evidence, verification output |
| `CRITICAL!! YOU MUST NEVER...` (ALL-CAPS shouting) | Modern frontier models obey plain wording and **over-apply** aggressive ALL-CAPS rules | Write calm, scoped imperative rules; move zero-exception rules into deterministic **Hooks** or permission rules |
| Hardcoding `temperature`, `top_p`, `top_k`, `budget_tokens`, `reasoning.mode: "pro"`, `service_tier: "ultrafast"`, or assistant prefills | Returns **400 Hard API Errors** on late-2026 Anthropic, OpenAI 6.3 Astra, and Gemini 4 APIs | Configure `effort` / `thinking_level` / `service_tier: "fast"` per current provider API spec |
| 400-line `CLAUDE.md` / `AGENTS.md` style lectures | Wastes attention/cache and pins GPT-6.3 Astra / Fable 5.2 to rigid obsolete defaults | Prune aggressively (<200 lines); keep only build/test commands, non-obvious gotchas, architecture & security invariants |
| Single-prompt `"Simulate 5 experts (MoE) / Tree of Thought"` | Fabricates fake multi-agent consensus in one forward pass | Spawn real isolated parallel workers via **Mode A (Zerg Swarm / Blind Bake-Off)** |
| Spawning sub-agents just to "protect context window" | Frontier windows are 500K–1M+ with auto-compaction | Use sub-agents for **parallel execution**, **noisy test/log isolation**, or **fresh unbiased code review** |
| `"Continue where we left off"` across sessions | Fresh sessions/sub-agents have zero implicit memory of prior turns | Prepend a compact **Memory Block** in the top 30% of the prompt |

---

## 3. Complete xQc Zerg Spellbook (28 Commands)

| User Says | Mode / Meaning | Deterministic Orchestrator Action |
|---|---|---|
| `"zerg it"` / `"mass distributed"` / `"dank amount of sub-agents"` / `"200 agents"` / `"10x the efforts"` | 10x Parallel Swarm | Translate slop -> analyze intensity -> split into max genuinely independent slices + cross-model offload within safe harness/hardware limits -> serial merge & proof |
| `"swarm it"` / `"swarm this"` | Parallel Swarm | Split into independent slices with 1 owner per file (or worktrees) and fan out in one wave |
| `"swarm everything"` / `"ultra mode"` | Session Standing Order | Keep parallel swarming active for every non-trivial follow-up until explicitly turned off |
| `"token smashing"` / `"not pinching pennies"` | Cost-Last Throughput | Prioritize speed, coverage, and parallel variants within safe local compute limits |
| `"supercook"` / `"mega cook"` / `"super overload"` | Max Safe Throughput | More smaller slices + competing variants + deep automated/visual QA; ramp heavy local processes (2–4 start) to avoid PC crash |
| `"no workarounds"` / `"it has to just work"` | Zero-Stub Root Lock | Forbid silent hacks, mocks, or downgraded shortcuts; deliver real root implementation or report exact blocker |
| `"go to war"` / `"blind bake-off"` | Competing Variants | Identical brief to 2–5+ isolated workers; display `Variant A..N` hiding author/model until verdict |
| `"variants"` / `"give me options"` | Breadth Exploration | Return numbered visual/design options grouped cleanly so user can judge in one word |
| `"let me cook"` | Dictation Capture | Listen and capture the full stream-of-consciousness idea before decomposing or editing |
| `"let him cook"` | Hands-Off Running | Do not interrupt active workers until their current checkpoint or deliverable lands |
| `"lock in"` | Laser Focus | Narrow entire focus onto one specific subsystem or asset until it clears the quality bar |
| `"rotify"` | Minimum Viable Loop | Strip concept down to the smallest playable/runnable core loop; defer extras to a `Later` list |
| `"bones first"` / `"mudding"` / `"simple, simple"` | Structure Before Polish | Lock map layout, core mechanics, base meshes, and data contracts before shaders, skins, or polish |
| `"stop thinking and start doing"` | Anti-Paralysis | Skip long commentary; translate sensible defaults, launch Wave 1, and ship a tangible artifact |
| `"overcooking"` | Scope Bloat Warning | Cut unrequested features, abstractions, and polish immediately; return to the core loop |
| `"undercooked"` | Quality Rejection | Do not band-aid patch; replace with a clean redo addressing the root gap |
| `"spawn me in"` / `"I'm going to narrate"` | Narrated Playtest Loop | Confirm user is on the **latest merged build**, stay silent while logging numbered tickets, fix root causes |
| `"that's a problem"` | Immediate Defect Capture | Flag the defect on the spot, diagnose root cause with file/visual evidence, and route targeted fix |
| `"don't speak when I'm speaking"` | Silent Capture | Log narration silently without chatter or mid-stream acknowledgements; distribute tickets after |
| `"checkpoint"` | Sync & Stabilize | Let active slices finish -> hold -> merge serially -> run checks -> commit -> show showroom |
| `"tell everyone to hold"` | Soft Pause | Finish current atomic step, then pause safely without discarding in-flight work |
| `"freeze"` | Stabilization Mode | Halt all new features; allow only bug fixes and regression verification |
| `"make that a priority"` | Queue Reorder | Move the named ticket to the front of every affected department's queue |
| `"positive feedback alert"` | Canonical Lock | Freeze the praised item/pattern untouched and notify the owning team |
| `"absolute cinema"` | Winner Promotion | Lock winning variant, record why it won, and breed next wave of variations from it |
| `"garbage"` | Clean Rejection | Discard variant completely and regenerate in a distinct direction (never tweak a failed direction) |
| `"never ..."` / `"hash that"` | Session Rule Control | `never ...`: broadcast permanent ban across all departments; `hash that`: revoke prior rule |
| `"keep the mistake"` / `"if it sucks we'll revert"` | Bold Experimentation | Keep clean git rollback point; preserve happy accidents if user likes them, or revert cleanly |
