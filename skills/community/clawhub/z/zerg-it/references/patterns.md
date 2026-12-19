# 42 Credit-Killing and Swarm-Killing Patterns (December 2026)

Scan every incoming prompt, pasted prompt, or swarm dispatch against these 42 failure patterns. Fix silently unless changing scope or intent.

---

## Task Patterns (1–7)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 1 | **Vague task verb** | "help me with my code" | "Refactor `getUserData()` to async/await and return `null` on 404" |
| 2 | **Unrelated tasks bundled** | "fix login and write a sales email" | Split unrelated deliverables; combine only when acceptance gates match |
| 3 | **No success criteria** | "make it better" | "Done when `npm test -- auth` exits 0 and null users return HTTP 401" |
| 4 | **Over-permissive agent** | "do whatever it takes" | Explicit allowed scope + forbidden paths + approval gates |
| 5 | **Emotional failure report** | "it's totally broken, fix everything" | "Throws uncaught `TypeError` at `src/auth.ts:43` when `user` is `null`" |
| 6 | **Build-the-whole-thing** | "build my entire app in one shot" | Rotify to core loop first; split into independent Wave 1 modules + Wave 2 integration |
| 7 | **Implicit reference** | "add the other thing we talked about" | Restate full concrete spec and paths every time |

## Context Patterns (8–13)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 8 | **Assumed prior knowledge** | "continue where we left off" | Prepend Memory Block in the top 30% of the prompt |
| 9 | **Missing project context** | "write a cover letter" | "Staff backend role at B2B fintech; 6yr Go/Postgres; led 99.99% ledger migration" |
| 10 | **Forgotten stack** | New prompt drifts to wrong framework | Lock stack versions inside Carry-Forward Memory Block |
| 11 | **Hallucination invite** | "what do experts say about X?" | "Cite only retrieved sources or tool output; mark uncertainty as `[uncertain]`" |
| 12 | **Undefined audience** | "write docs for users" | "Non-coding SaaS ops managers; plain steps, zero CLI jargon" |
| 13 | **Omitted failed attempts** | (omitted) | "Already tried Redis lock with 5s TTL -> timed out under load; do NOT retry it" |

## Format Patterns (14–19)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 14 | **Missing output format** | "explain this architecture" | "One 2-sentence summary, then a 4-row component/responsibility markdown table" |
| 15 | **Implicit length** | "write a summary" | "Exactly 3 sentences under 60 words total" |
| 16 | **Missing domain lens** | Specialized task without domain lens | Add expert role only when it shifts technical precision |
| 17 | **Vague aesthetic adjectives** | "make it clean and modern" | "`#ffffff` bg, `#111827` text, `16px` Inter, `8px` grid, zero drop shadows" |
| 18 | **No negative exclusions** | "a New York rat in a doorway" | "Gritty street rat, NOT a chubby pet mouse; no clothes, no accessories" |
| 19 | **Prose for Midjourney / ComfyUI** | "Can you draw a nice cyberpunk rain street?" | Comma-separated descriptors + `--ar 16:9 --v 6 --style raw --no watermark, text` |

## Scope Patterns (20–25)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 20 | **No scope boundary** | "fix my app" | "Edit only `src/pages/Login.tsx` and `tests/login.spec.ts`. Touch nothing else." |
| 21 | **No stack constraints** | "build a dashboard" | "React 19, TypeScript strict, Tailwind CSS, zero chart/state libraries" |
| 22 | **No stop condition** | "run until it works" | Binary `Done when:` check + max retries + approval stop gates |
| 23 | **No file path for IDE AI** | "update handleLogin" | "Update `handleLogin()` in `src/auth/login.ts:48-82` only" |
| 24 | **Wrong template for surface** | Chat prose pasted into Cursor or Codex | Route to Template G (File-Scope) or Template N (Codex Task Brief) |
| 25 | **Dumping entire codebase** | Pasting 200 files on every turn | Scope to relevant files/paths; let agent search/read targeted symbols |

## Reasoning & API Patterns (26–30)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 26 | **No audit contract** | "which database is better?" | Request conclusion, assumptions, criteria, verified evidence, and uncertainties |
| 27 | **Hidden reasoning / CoT request** | "show your chain of thought" / "think step by step" | Remove CoT (avoids Claude `reasoning_extraction` refusals & `o3` degradation); request Auditable Reasoning or set `effort` |
| 28 | **Obsolete Dec 2026 API params** | `temperature: 0.2`, `budget_tokens`, `mode: "pro"`, `ultrafast`, `gemini-4-argon`, prefills | Strip removed fields; use `output_config.effort`, `thinking_level`, `gpt-6.3-astra`, `gemini-4-neon` |
| 29 | **Legacy rule bloat (`AGENTS.md` / `CLAUDE.md`)** | 400 lines of formatting lectures + ALL-CAPS `CRITICAL` | Prune to <200 lines of commands, invariants, and gotchas; move hard blocks to Hooks |
| 30 | **Unverified factual claims** | "summarize benchmarks for X" | Require retrieved tool/doc evidence and explicit dates/slugs |

## Agentic Patterns (31–37)

| # | Pattern | Bad Example | Fixed |
|---|---|---|---|
| 31 | **No starting state** | "build a REST API" | "Empty Express 5 + TypeScript repo; `src/app.ts` exists; PostgreSQL running locally" |
| 32 | **No target state** | "add auth" | "`src/middleware/jwt.ts` + `POST /login` & `POST /register` + passing integration tests" |
| 33 | **Silent long-running agent** | Zero progress updates on 30-tool runs | Require concise milestone updates every few turns or 60s + final proof |
| 34 | **Unlocked filesystem** | Unrestricted edits across repo | Explicit `OWNED PATHS` vs. `DO NOT TOUCH` (`.env`, lockfiles, CI, migrations) |
| 35 | **No human review gate** | Agent deletes files or deploys solo | Require explicit approval before deletes, force-pushes, schema drops, or live deploys |
| 36 | **Vague first turn for frontier agents** | "fix auth bug" with no paths or tests | Front-load Objective, Context, Scope, Boundary, and automated Verify in Turn 1 (Template M/N) |
| 37 | **Context rot in long sessions** | Repeated corrections in stale 150-turn thread | `/clear` between unrelated tasks or `/compact` around locked decisions + Memory Block |

---

## Zerg Multi-Agent Swarm Patterns (38–42)

| # | Pattern | Failure Mode | Zerg Fix |
|---|---|---|---|
| 38 | **Shared-file collision** | 10 parallel workers edit the same `main.ts` or scene file simultaneously and overwrite each other | Enforce strict **1 owner per file**, or isolate parallel writers in separate Git worktrees and merge serially at checkpoints |
| 39 | **Unbounded 128-agent / heavy-process spike** | Launching 30+ UE5/Roblox/Playwright/build instances crashes RAM/CPU or burns weekly quota on unverified loops | Keep lightweight code/research swarms bold, but ramp heavy local processes from 2–4; require automated `VERIFY` before Persistent/Max runs |
| 40 | **Multiplying a slop prompt** | Fanning an ambiguous voice prompt across 20 sub-agents generates 20 wrong implementations simultaneously | Always run the **6-Part Slop-to-Spec Translator** + negative exclusions before launching Wave 1 |
| 41 | **Unverified "done" & stale playtests** | Workers claim success without proof ("Did he hallucinate?"), or user playtests an unmerged stale build | Demand raw proof (`DONE \| ISSUES \| BLOCKED` + test/screenshot/video QA) and merge a verified fresh build before `"spawn me in"` |
| 42 | **Wrong-root / panic deletion** | Agent writes to wrong folder or deletes working game/project files after a failed live test | Confirm exact repo/`.uproject` root before Wave 1, commit a clean baseline first, and freeze all deletes behind item-by-item confirmation |
