---
name: agent-tollbooth
version: 2.3.3
description: "Keeps observed service profiles (rate limits, safe endpoints, caching, auth requirements) for 16 external services, so your agent checks the profile before calling a service and logs what happened."
homepage: https://github.com/highnoonoffice/agent-tollbooth
source: https://github.com/highnoonoffice/agent-tollbooth
license: MIT
metadata: ~
permissions:
  - env
  - file_read
  - file_write
  - network
config:
  - $OPENCLAW_WORKSPACE/data/agent-tollbooth/web-access-log.json — event log written by scripts/web_log.py
  - $OPENCLAW_WORKSPACE/data/agent-tollbooth/cache/ — price and response cache written by fetch-crypto.py and fetch-prices.py
---

# Agent Tollbooth

## Start Here: Library Prompt

Paste this into your agent to start. It works whether the skill is already installed or you only have the ClawHub page.

```text
You are helping me use the Agent Tollbooth skill (ClawHub: highnoonoffice/skills/agent-tollbooth) so my agent stops hitting walls with external services.

1. Find the skill. If it is installed, open its folder (usually skills/agent-tollbooth/ or ~/.openclaw/skills/agent-tollbooth/). If it is not installed, tell me and point me to https://clawhub.ai/highnoonoffice/skills/agent-tollbooth so I can install it.
2. Read SKILL.md first, including "Setup Walkthrough". Open references/profiles.md only for the services my task actually calls.
3. Walk me through it one step at a time. Ask one question, wait for my answer, then continue. Explain each step in plain language.
4. Check read-only first: which external services my task needs, whether references/profiles.md has a profile for each, whether the helper scripts SKILL.md mentions are present in this install, and whether $OPENCLAW_WORKSPACE is set.
5. Before any write (creating log or cache files, appending a drafted profile), any paid or billable API call, any authenticated write to a third-party service, or any delete, tell me exactly what will happen and wait for my explicit yes. Never print or store my API keys.
6. When you finish, give me a short receipt: which profiles you followed, what was logged or cached and where, any new profile drafts for me to review, and what I might do next.
```

## Setup Walkthrough (5-step loop)

Follow this loop the first time Tollbooth is used and whenever a task calls an external service.

1. **Ask what the user wants to do.** Offer 2–3 concrete examples, such as:
   - "Fetch prices for these tickers without getting rate-limited."
   - "My agent keeps getting 429 errors from CoinGecko. Set up the safe pattern."
   - "Review what the access log has learned and draft new service profiles."
2. **Inspect the existing setup, read-only.** List the services the task needs, look each one up in [`references/profiles.md`](references/profiles.md), check whether `OPENCLAW_WORKSPACE` is set, and check whether the helper scripts named in SKILL.md (`scripts/check-profile.py`, `scripts/web_log.py`, `scripts/promote-profile.py`, `scripts/fetch-prices.py`) are present. If an install is missing the scripts, follow the profile guidance by hand instead of failing.
3. **Propose a short plan in plain language.** Name each service, the safe pattern you will follow (endpoint, sleep, cache, auth), and any files you would create in `$OPENCLAW_WORKSPACE/data/agent-tollbooth/`.
4. **Confirm before any write, overwrite, publish, send, or delete.** Get an explicit yes before authenticated or paid API calls, before the first write of log or cache files in a session, and before appending drafted profiles with `promote-profile.py --write`. Drafted profiles are reviewed by the user before anyone relies on them.
5. **Execute and report a receipt.** Say which profiles were followed, what was called, what was logged or cached and where, any drafts awaiting review, and the next step.

---
You're mid-task. Your agent fires a Yahoo Finance request. Gets a 429. Stops. You don't know if it's rate limits, a bad endpoint, a missing header, or just bad luck. You try again. Same thing. You start debugging blind.

Tollbooth is the field notes that stop this from happening twice. Observed operating profiles for 16 external services — safe endpoints, sleep intervals, caching patterns, auth requirements — built from real API friction. Your agent checks the profile before calling, follows the safe pattern, and logs what happens. Next time it already knows.

Every external service has a threshold. This skill provides the map so agents learn them once and stop hitting them twice.

## Core Pattern

If no profile exists, observe the service's behavior and draft a new entry. Adding or changing an entry in `references/profiles.md` (including `promote-profile.py --write`) happens only after the user reviews the draft and says yes.

Before calling any external service:
1. Check `references/profiles.md` for an existing profile
2. Follow its safe pattern — endpoint, sleep, cache, auth
3. If no profile exists, observe behavior and add an entry after

## Caching

Always cache prices and API responses locally when TTL allows.

- Default TTL: 300s (5 minutes) for prices
- Cache file: `$OPENCLAW_WORKSPACE/data/agent-tollbooth/cache/`
- Serve from cache first — only hit the API when stale or forced

**Script:** `scripts/fetch-prices.py` implements cache + sequential Yahoo Finance fetching. Use it instead of raw requests. CoinGecko and other services are covered by profiles in `references/profiles.md`.

## How It Learns

Tollbooth grows with your usage. Three scripts form the learning loop:

**Before any external call:**
```bash
python3 scripts/check-profile.py coingecko.com
```
Returns the safe pattern if a profile exists. If not, logs the miss and returns exit code 1 — your agent can continue, but observation has started.

**During any call — log what happens:**
```python
from scripts.web_log import log_event
log_event("my-api.com", "429", "hit rate limit at 10 req/min", worked=None)
log_event("my-api.com", "success", "sequential 500ms sleep worked", worked="sequential + 500ms sleep")
```

**After enough observations — promote to a profile:**
```bash
python3 scripts/promote-profile.py           # dry run, see what's ready
python3 scripts/promote-profile.py --write   # append drafts to profiles.md
```
Default threshold: 5 events. Auto-drafted profiles include all observed friction and working patterns. Review before trusting — they're drafts, not finished entries.

Events are written to `$OPENCLAW_WORKSPACE/data/agent-tollbooth/web-access-log.json` — outside the skill bundle, never modifying packaged files. Cache files go to `$OPENCLAW_WORKSPACE/data/agent-tollbooth/cache/`. Set `OPENCLAW_WORKSPACE` before running (standard on any OpenClaw install).

## Workspace Access

This skill writes event logs and cache files to `$OPENCLAW_WORKSPACE/data/agent-tollbooth/`. No credentials are accessed. No sensitive data is written. No files outside this directory are touched.

## Permissions

This skill declares what it uses:

- **Environment:** reads `OPENCLAW_WORKSPACE` to find the workspace data folder. It reads no credentials or secrets.
- **Local file reads:** reads `references/profiles.md` and its own log and cache files under `$OPENCLAW_WORKSPACE/data/agent-tollbooth/`.
- **Local file writes:** writes the event log (`web-access-log.json`) and cache files under `$OPENCLAW_WORKSPACE/data/agent-tollbooth/`. `promote-profile.py --write` appends drafted profiles to `references/profiles.md` only after the user says yes.
- **Outbound HTTPS network:** the helper scripts `scripts/fetch-prices.py` and `scripts/fetch-crypto.py` make read-only HTTPS GET requests to the public Yahoo Finance and CoinGecko price endpoints, following the service profiles. No data is uploaded or sent anywhere else.
- **Not used:** no shell execution, no package installs, no background processes, no access to files outside the skill folder and `$OPENCLAW_WORKSPACE/data/agent-tollbooth/`.

## Service Profiles

See `references/profiles.md` for all current profiles:
- Yahoo Finance
- CoinGecko
- Ghost Admin API
- ClawHub API
- Telegram Bot API
- Replicate
- OpenAI API
- Anthropic API
- GitHub API
- Brave Search API
- Serper (Google Search)
- Notion API
- Airtable API
- Stripe API
- HuggingFace Inference API
- Firecrawl

---

Built by Joseph Voelbel / High Noon Office. Questions or want to build on this? josephvoelbel.com/contact

---

## Changelog

- **2.3.3** (2026-12-23): Clarified the description: the skill keeps observed service profiles (rate limits, caching, auth requirements) that are checked before calling external services. Added an explicit Permissions section. Removed the stale note saying the helper scripts are not in the published bundle. Renamed `scripts/web_log.py` to `scripts/web_log.py` and switched `fetch-prices.py` and `fetch-crypto.py` to a static `import web_log` instead of loading it dynamically. No behavior changes.
- **2.3.0** (2026-12-22): Library Prompt redesign. Added a copy-paste Library Prompt and a 5-step setup walkthrough at the top of SKILL.md. Frontmatter version now matches the published release line (it read 2.0.0 inside the 2.2.1 release). Noted that the helper scripts named here are not in the published ClawHub bundle, so agents follow profiles by hand when they are missing. Profile writes now require user review and a yes. All core tollbooth mechanics and the 16 service profiles are unchanged.

More from this publisher: High Noon Office kits and skills (https://www.josephvoelbel.com/products/)
