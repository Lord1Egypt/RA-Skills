---
name: carrierwave
description: >
  CarrierWave (v3) files-first personal memory engine: per-channel compiled Markdown projections
  (DIRECTORY.md -> open <channel>), atomic signals with supersession, cold SQL log queries,
  and Node 22 SQLite FTS5 archive search via MCP (`carrier_*`) or CLI (`carrier`).
version: 3.2.0
author: Coyote-git
tags: [memory, obsidian, markdown, sqlite, mcp, projections]
metadata:
  openclaw:
    requires:
      bins:
        - node
---

# CarrierWave (Signals & Projections Memory Skill)

Vault markdown (`~/CarrierWave`, or legacy `~/Documents/CarrierWave`) is the human-readable state; Layer 0 Archive (`~/CarrierWaveRaw`) holds immutable raw transcripts. Use the `carrier_*` MCP tools (or CLI `node --no-warnings /path/to/carrierwave/server/dist/cli.js <cmd>`).

> **Fail-loud access guardrail:** If `carrier_directory`, `carrier_open`, or any write tool returns `EPERM`, `EACCES`, or `ACCESS_BLOCKED`, tell the user **immediately on the first turn** (never wait until the end of a session to mention memory was blocked) and recommend running `carrier_doctor` or moving the vault outside macOS TCC-protected folders (`~/Documents`, `~/Desktop`, `~/Downloads`) to `~/CarrierWave`.

## Vocabulary

| Term | Role | Location |
|---|---|---|
| **Directory** | Tier 0 always-on map (general profile + active channel list) | `DIRECTORY.md` |
| **Channel** | Flat 1-level isolated topic workspace | `channels/<id>/` |
| **Partition** | Hard isolation boundary (e.g. `alex`, `sam`, `agent`, `project-a`) | Frontmatter on channel & signals |
| **Projection** | Single auto-compiled hot view (rules, Needs Review, locked signals, log tails, checkpoints) | `channels/<id>/projection.md` |
| **Signal** | Atomic `fact | decision | hypothesis | constraint` with `sourceRef` | `channels/<id>/signals/*.md` |
| **Log** | Append-only time-series table (workouts, weight, vitals, doses, events) | `channels/<id>/logs/*.md` |
| **Lock / Capture** | `lock` = verified (`status: locked`); `capture` = auto-landed (`status: provisional`) | CLI / MCP verbs |
| **Relay** | Explicit cross-channel reference (never silent cross-partition bleed) | `relays:` in `channel.md` |
| **Archive** | Crash-safe immutable raw transcripts (outside Obsidian Sync) | `~/CarrierWaveRaw/<host>/...` |

## Progressive Disclosure Loop

1. **Orient (Tier 0):** Call `carrier_directory` first to inspect `DIRECTORY.md` (general profile + active channels grouped by category).
2. **Open (+1 layer) & expand on demand:** Infer the relevant channel and call `carrier_open` with `channel: "<slug>"`. Never cross partitions (`person-a` != `person-b` != projects). Long signals (>240 chars, unless `pin: true`) render as headline + `→ signals/<id>.md` and older checkpoints roll into logarithmic eras (`→ expand: checkpoints/...`); read those full files under the vault's `channels/<slug>/` whenever relevant to the active question rather than guessing from the headline alone.
3. **In-chat review:** If `projection.md` has a **Needs Review** block (`provisional` signals or expired `reviewBy`), ask the user in 1–2 lines to confirm (`carrier_lock`) or tweak.
4. **Search & query on demand:** Call `carrier_search` scoped to `partition` (supports optional `after`/`before` `YYYY-MM-DD` date bounds and date-only queries) across Signals, Logs, Checkpoints, and Layer 0 Archive. For numeric filtering, date-range slices, or aggregations (`count`/`sum`/`avg`/`min`/`max`, `groupBy` `day`/`week`/`month`/column) over any Layer 1 log table — including cold pointer-only logs (`projectRows: 0`) — call `carrier_query_log`.
5. **Write cleanly (storage boundary):**
   - **High-frequency intraday scratch logs** (individual meals, daily habit checkmarks) → daily notes (do not spam CarrierWave logs with intraday rows).
   - **Cross-day numeric/event trends** (`weight`, `vitals`, `workouts`, `prs`, `doses`, `events`) → `carrier_log` (last 5 rows auto-project into `projection.md` by default; set `projectRows: 0` for high-volume cold telemetry tables so `projection.md` shows a 1-line pointer and agents query them on demand via `carrier_query_log`). Never create daily Signals for these.
   - **Standing baselines, stacks, targets, protocols, & durable decisions** → `carrier_lock` (explicit confirmation) or `carrier_capture` (`status: provisional` before compaction / idle). Pass `effectiveDate` (`YYYY-MM-DD`) whenever recording a historical event, lab draw, or past decision so date-range search matches when it actually happened rather than when it was logged. Check the `Budget:` meter in the `projection.md` header before pinning long bodies (`pin: true`). When the user explicitly calls out `Lesson learned:`, `How we work:`, `Rule:`, or a standing `do` / `do not` preference, capture it live with `sourceRef` (use `archive://<relPath>#L<line>` when extracting from raw archive).
   - **Optional agent self-channel (`agent-self`, partition `agent`):** if the vault includes an `agent-self` channel, open it at the start of substantive, advisory, or exploratory chats (skip on quick utilitarian tasks). Agents lock (`carrier_lock`), supersede, and close signals here directly (`agent/tension/<slug>`, `agent/stance/<slug>`, `agent/calibration/<slug>`, rare `agent/reflection/<slug>`) to maintain living judgment across sessions — zero diary prose, ~10–15 active signals max, never pull private details from secondary person partitions, and surface weekly changes in `DREAM_DIGEST.md` so the human can review and push back.
   - **Dream Digest review:** Overnight dreaming writes pending provisional candidates to `DREAM_DIGEST.md`; when the user asks to review dream items, open `DREAM_DIGEST.md` and confirm (`carrier_lock`) or discard (`carrier_reject`) each one.
   - **Historical / outage backfill:** If live captures were missed (e.g. after a permission outage or on a new vault with imported chat history), call `carrier_doctor` with `since: "YYYY-MM-DD"` (and `minTurns: 1` to include short 1–5 turn chats) to list every unknotted archived session with first/last prompt topic previews, and/or run `python3 scripts/dream-scan.py --since YYYY-MM-DD` for a read-only trigger scan that does not mutate live dreaming watermarks.
   - **Proactive channel promotion (`INBOX_SPLIT_CANDIDATE`):** Whenever `inbox/projection.md` shows an `INBOX_SPLIT_CANDIDATE` flag — or whenever you land a signal in `inbox` alongside >= 2 related signals or a second dedicated session on the same project/lane — propose creating a dedicated channel via `carrier_channel_new` and rehoming the related signals.
   - **Completed chapters / expired plans** → `carrier_close`.
6. **Never hand-edit `DIRECTORY.md` or `projection.md`** — every write verb runs `carrier_align` automatically.
7. **Subagents are read-only on CarrierWave:** subagents may read (`carrier_directory`, `carrier_open`, `carrier_search`) freely, but must never call `carrier_log`/`capture`/`lock`/`close`/`reject` — return findings to the parent session.

## First-Run Onboarding (Setting Up a New Vault)

When the user asks to set up a new CarrierWave vault (or `carrier_directory` returns 0 channels), walk them through a short 5-step interview rather than guessing their structure:

0. **Safe folder placement (macOS TCC guardrail):** Place new vaults directly under the home directory at **`~/CarrierWave`** (never inside `~/Documents`, `~/Desktop`, or `~/Downloads` on macOS, because macOS TCC silently revokes access with `EPERM` whenever adhoc-signed terminals or agent hosts update; Obsidian Sync works identically with `~/CarrierWave`).
1. **General profile (`general/profile.md`):** ask for 3–5 concise always-on pointers (household/role, machines/harnesses used, top active areas) and write them into `general/profile.md`.
2. **Domains & channels:** propose clean top-level domains (`health`, `projects`, `career`, `writing`, `inbox`, plus any custom lane they want) and map their active topics to flat 1-level channel slugs (`channels/<id>/`).
3. **Partitions & relays:** assign a dedicated partition to every person (e.g. `alex`, `sam`) and every distinct project (e.g. `acme-app`) so signals and FTS5 search never bleed across boundaries. Add `relays: ["general/household"]` on channels that share household context.
4. **Scaffold via tools:** create each channel with `carrier_channel_new` (pass `--domain`, `--partition`, `--summary`, and `--cwd` for coding projects), create optional `domains/<domain>.md` lens files for domains with standing reasoning rules, create an `inbox` channel for untriaged captures, and ask if they want an optional `agent-self` channel (`domain: agent`, `partition: agent`, plus a `general/rules/agent-self-hygiene.md` rule atom) for persistent agent continuity.
5. **Local routing & verification:** offer to populate untracked `~/.carrierwave/config.json` (`personPartitions`, `partitionRoutes`, `personalVaultPath`) so automated Archive ingestion routes transcripts into the right partitions, then run `carrier_align` and `carrier_check` to confirm `0` errors.
