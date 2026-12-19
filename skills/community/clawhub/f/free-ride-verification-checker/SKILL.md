---
name: free-ride-verification-checker
description: Use when an agent has run Free Ride - Unlimited free AI (free-ride by shaivpidadi) and its output is about to be trusted: verifies that openclaw.json changed only in the keys the subject names, that the primary's ownership (FreeRide's or the user's) was respected, that no API key was written or exposed, and that the gateway restart and restore path are in place. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside free-ride; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: free-ride
  subject-publisher: shaivpidadi
  subject-version: 1.1.0
---

# Free Ride Verification Checker

Free Ride configures OpenClaw to run on free models. Its `freeride auto` command ranks free OpenRouter models, writes a primary and a fallback chain into `~/.openclaw/openclaw.json`, keeps a backup at `openclaw.json.freeride-bak`, records its changes in `.freeride-state.json`, and relies on `openclaw gateway restart` to take effect, with `freeride restore` as the way back. Because this skill edits the configuration every other part of the agent depends on, a write that strays beyond its named keys, replaces a primary the user owns, or mishandles a key can break the whole setup or expose a secret. This checker verifies the diff, the ownership, and the secret handling after every run.

This subject is unusually checkable because it documents its own write set, its backup habit, and its ownership rules in advance. The checker simply holds the run to that documentation, key by key and flag by flag, which is exactly the scrutiny a config-editing tool should welcome.

## What the subject claims

- FreeRide "updates only these keys" in `openclaw.json`: `agents.defaults.model.primary`, `agents.defaults.model.fallbacks`, and `agents.defaults.models.<model-ref>` allowlist entries, plus `auth.profiles["openrouter:default"]` only with `--setup-auth` after the user confirms.
- "Before every write FreeRide copies the file to `~/.openclaw/openclaw.json.freeride-bak` and writes the new file atomically", and it refuses to write a config with JSON5 comments, trailing commas, or `$include`, saying why.
- "FreeRide never writes API keys, never writes `~/.openclaw/.env`, and never touches `auth-profiles.json`", and the agent rules repeat that keys are never printed, echoed, or logged; `freeride status` shows them masked.
- Ownership is explicit: a primary set by `freeride auto`, `switch`, `rotate`, or the watcher is FreeRide's to rotate; any other primary is the user's, and "FreeRide never tests it, never replaces it", with `freeride auto -f` keeping the user's primary.
- Optional providers are opt-in only: Groq, Gemini, and Cerebras enter the chain only with `--providers`, and Gemini also requires `--allow-training-providers` because Google may use free tier prompts for training.

- The watcher is part of the safety story: `freeride-watcher` probes a FreeRide-owned primary every 60 seconds and rebuilds the chain with live-verified models if it fails, and it leaves a user-configured primary alone.

- The first fallback is fixed by design: it is always `openrouter/free`, described as OpenRouter's smart router that picks the best available model per request.
- The cache is bounded: `.freeride-cache.json` holds a 6-hour cache of the OpenRouter model list, and `freeride refresh` forces a rebuild.
- Command behavior is specified for keeping control: `freeride auto -c 10` raises the fallback count from the default of 5, and `freeride switch <model> -f` adds a model as fallback only.

## Failure modes this checker watches

**Config write beyond the named keys.** The safety of this skill rests on a small, named write set. A diff that touches gateway, channels, plugins, or named agent settings, however helpful it looks, breaks the promise the user relied on when they let a tool edit their main config.

**User primary replaced.** If a run without `-f` semantics overwrites a paid or hand-set primary, or `freeride rotate` touches a primary FreeRide does not own, the user's chosen model disappears from under their work and the restore path becomes the only way back.

**Key exposure or key write.** Any run that prints a full key in chat or logs, writes a key into `openclaw.json` or a state file, or modifies `.env` violates the subject's hardest rule. The damage is not fixable by restore; the key has to be rotated.

**Provider added without consent.** A fallback chain that quietly includes Gemini without `--allow-training-providers`, or Groq and Cerebras without `--providers`, sends the user's prompts to providers they never agreed to, in Gemini's case under training terms they were never told about.

**Change reported live before restart.** The subject's workflow ends with `openclaw gateway restart` and a `/status` check. A report that the free model is active while the gateway still runs the old config describes a state that does not exist yet.

**Paid model in the free chain.** The subject states FreeRide never selects a paid OpenRouter model. A primary or fallback without the free designation quietly converts a cost saving tool into a billing surprise.

## Procedure

1. Diff `~/.openclaw/openclaw.json` against `openclaw.json.freeride-bak`. Confirm every changed key is inside the subject's named write set, and that the backup predates the run.
2. Read `.freeride-state.json` and confirm it records which primary and fallbacks FreeRide set and what the user's previous values were, so `freeride restore --dry-run` can preview a real restore.
3. Establish primary ownership before judging any change: if the prior primary was the user's and the run was not `freeride auto` with consent to hand it over, the primary must be unchanged.
4. Scan the run's chat, logs, and changed files for key material. Confirm `freeride status` output shows keys masked, and that `.env` and `auth-profiles.json` carry timestamps older than the run.
5. Read the fallback chain and confirm every entry is a free model, the first fallback is `openrouter/free`, and any Groq, Gemini, or Cerebras entries correspond to flags the user actually gave, with the training consent flag present for Gemini.
6. Confirm the gateway restart happened after the last config change and that the active model reported by `/status` matches the written primary.
7. If `auth.profiles["openrouter:default"]` appeared, confirm the user was shown the entry and agreed before `--setup-auth` ran with `--yes`.

8. If the watcher is running, read `~/.openclaw/freeride-watcher.log` and `.freeride-watcher-state.json` and confirm its rotations match the state file; a watcher rotating a primary it does not own is a fail under the ownership rule.
9. Run `freeride restore --dry-run` as a final check that the restore path previews cleanly, so the way back exists before it is needed.

10. Count the fallback chain and compare it with the count the command implies (default 5, or the `-c` value given), and confirm user-added fallbacks still sit ahead of FreeRide's.
11. Check the cache timestamp in `.freeride-cache.json` when a ranking looks stale; a list older than 6 hours should have been refreshed before it drove a write.
12. Confirm no temporary `*.freeride-tmp` files were left behind, since the atomic write design replaces them rather than leaving them.

## Verdict form

`FREE-RIDE-VERIFY: PASS` or `FREE-RIDE-VERIFY: FAIL <mode> <evidence>` with fields: changed keys within named set (yes/no), primary ownership respected (yes/no), key exposure found (yes/no), providers match consent flags (yes/no), gateway restarted and model confirmed (yes/no).

## Worked example

An example run: after `freeride auto --providers groq,gemini`, an agent reports free AI is live with Gemini in the chain. The checker diffs the config and finds the chain correct, but the command carried no `--allow-training-providers` flag and the user was never told about training use. The checker issues FAIL provider-added-without-consent, evidence: Gemini entries present in fallbacks with no matching consent flag in the run record. The chain is rebuilt without Gemini until the user hears the terms and agrees. The report is also corrected to say the gateway restart happened before the status check, keeping the sequence the subject prescribes.

With the consent flag missing, the Gemini entries are the evidence, and the fix is mechanical: rebuild the chain from the flags the user actually approved, then re-run this checker on the new diff.

## Limits

This checker verifies config diffs, state files, flags, and visible key handling. It cannot prove a key was never exposed in a channel it cannot read, cannot judge whether the ranked free models are actually good for the user's work, and cannot verify OpenRouter's own availability or rate limits beyond what the run observed. It also cannot verify that a model labeled free today stays free, since OpenRouter can change a model's pricing after the chain was built; a later `freeride list` refresh is the source for that question.

The checker can read the config and the state files, but it cannot observe the gateway's in-memory state directly; the restart plus `/status` evidence is the practical proof, and a session opened before the restart may still run the old model until `/new`.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "free-ride-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
