---
name: memory-setup-verification-checker
description: Use when an agent has run Memory Setup (memory-setup by jrbobbyhansen-pixel) and its output is about to be trusted: verifies that the memorySearch block in the config matches the intended provider, sources, and thresholds, that MEMORY.md and the memory/ directory structure exist as configured, and that a live recall test returns real stored content after a gateway restart. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside memory-setup; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: memory-setup
  subject-publisher: jrbobbyhansen-pixel
  subject-version: 1.0.0
---

# Memory Setup Verification Checker

Memory Setup configures persistent memory for Moltbot and Clawdbot agents: it writes a `memorySearch` block into `~/.clawdbot/clawdbot.json` (or `moltbot.json`) with a provider such as voyage, openai, or local, sources of memory and sessions, `indexMode: "hot"`, `minScore: 0.3`, and `maxResults: 20`, then creates `MEMORY.md` at the workspace root and a `memory/` tree with logs, projects, groups, and system folders. A setup can look complete on paper while the gateway never loaded the config, the files sit in a different workspace than the one configured, or the provider key is missing, and the failure only shows up weeks later as an agent that remembers nothing. This checker proves the setup works with a live recall test, not a file listing.

Files on disk are the setup's claim. Recall is its evidence, and this checker accepts nothing less than a fact coming back.

## What the subject claims

- The config block sets `memorySearch` with `enabled: true`, `provider: "voyage"`, `sources: ["memory", "sessions"]`, `indexMode: "hot"`, `minScore: 0.3`, and `maxResults: 20`.
- The workspace holds `MEMORY.md` as "Long-term curated memory" and `memory/` subfolders for logs in `YYYY-MM-DD.md` form, projects, groups, and system notes.
- Provider options are `voyage` and `openai`, which need `VOYAGE_API_KEY` or `OPENAI_API_KEY` in the environment, and `local`, which needs "no API needed."
- The verification test is a recall question: "What do you remember about [past topic]?" and "If agent has no memory, config isn't applied. Restart gateway."
- Troubleshooting directs a gateway restart with `clawdbot gateway restart` when search does not work.
- The skill also prescribes agent behavior in AGENTS.md: before questions about prior work, run `memory_search`, pull lines with `memory_get` if needed, and "If low confidence after search, say you checked."

## Failure modes this checker watches

**Config written, never loaded.**
The JSON block is correct in the file, but the gateway was never restarted, or the file edited is `moltbot.json` while the running gateway reads `clawdbot.json`. The agent runs unconfigured while everyone believes memory is on.

**Workspace mismatch.**
`MEMORY.md` and the `memory/` tree were created in one directory while the config's `workspace` points at another, so indexing covers an empty or unrelated folder and recall returns nothing relevant.

**Provider without a key.**
The provider is set to voyage or openai with no matching key in the environment, so indexing fails silently or falls back in ways nobody recorded, and the setup is declared done.

**Threshold starvation.**
`minScore` sits too high for the actual content, or `maxResults` too low, so search works mechanically and still returns nothing useful. The subject's own remedy of lowering `minScore` to 0.2 was never tried because the setup was never tested with real content.

**Empty structure mistaken for memory.**
The folders and a template `MEMORY.md` exist, but no real facts, decisions, or daily logs were ever written, so the agent recalls headings and placeholders with confidence.

**Recall behavior never installed.**
The config and files can be perfect while the AGENTS.md recall instructions were never added, so the agent has working memory search and never thinks to use it. The user experiences the same goldfish behavior the setup was meant to cure, with better infrastructure underneath.

## Procedure

1. Read the actual config file the running gateway uses and extract the `memorySearch` block as loaded, not as intended: enabled, provider, sources, indexMode, minScore, and maxResults.
2. Confirm the configured `workspace` path, then check that `MEMORY.md` and the `memory/logs`, `memory/projects`, `memory/groups`, and `memory/system` folders exist at that path.
3. Check that the provider's required key is present in the environment (named, never printed), or that the provider is `local`.
4. Read `MEMORY.md` and the most recent daily logs; confirm they hold real content about the user and projects, not only the template headings.
5. Confirm a gateway restart happened after the last config change; if none is recorded, treat the setup as unloaded until one occurs.
6. Run the subject's own verification test: ask a recall question about a specific fact known to be written in the memory files, and confirm the answer returns that fact and can point to where it lives.
7. Run a second recall probe on a sessions-sourced item if `sessions` is among the sources, to prove both sources are indexed.
8. Confirm the AGENTS.md recall instructions are present, so the agent is directed to search memory before answering questions about prior work.
9. Refuse to pass a setup verified only by file existence, with no successful live recall behind it.

## Verdict form

`MEMORY-SETUP-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: config as loaded, workspace path checked, provider and key presence, structure present, restart confirmed, recall probes passed (count of total).

## Worked example

An example run: a user is told memory is set up and the agent will now remember project decisions. The checker reads the config and finds it sound, then runs the recall probe on a decision recorded in `MEMORY.md` and gets a blank. The gateway log shows no restart since the config edit, and the configured workspace points at a folder one level above the one holding `MEMORY.md`. The verdict is FAIL workspace-mismatch, with the two paths and the failed probe as evidence, and the setup is only passed after the path is corrected, the gateway restarted, and the probe returns the decision.

On a passing run, the loaded config matches the intended one field by field, the structure sits at the configured workspace, and two recall probes, one from memory files and one from sessions, each return the fact they were aimed at.

## Limits

This checker proves recall works at the moment of testing, for the probes it ran. It cannot guarantee the index stays healthy, that future daily logs get written, or that recall quality holds as the corpus grows. It checks that the configured provider answers; it does not compare embedding providers for quality. Whether the right things are being remembered is a curation question beyond this checker's reach.

It also cannot judge the quality of what recall returns beyond the probes: a system can pass both probes and still surface weak matches on harder questions. The probes establish that the machinery works, not that every future answer drawn from it is well founded.

Re-run the recall probes after any config change, provider switch, or gateway update. Memory setups fail quietly at exactly those moments, and the probes are cheap.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "memory-setup-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
