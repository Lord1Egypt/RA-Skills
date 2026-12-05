---
name: api-key-rotation-planner
version: 1.0.1
description: "Build a rotation plan for the API keys scattered across an agent's services and scripts: inventory every key and where it lives, rank by blast radius, and rotate in an order that never locks you out. Use after any suspected leak, a team change, or quarterly."
---

# API Key Rotation Planner

## Overview

Most key leaks are not dramatic hacks — they are a key pasted into a chat, committed to a repo, or still valid on a service nobody remembers granting it to. Rotation fails when it is improvised: you revoke first, discover the production job that used it second. This planner sequences the work so every key is replaced before it is revoked, and nothing depends on a key you have already killed.

## When to use

After a suspected exposure (a key in a screenshot, a public commit, a shared doc), when someone leaves a project, or as standing quarterly hygiene for anything an agent touches.

## Workflow

1. **Inventory by searching, not remembering** — sweep configs, .env files, CI secrets, service dashboards, and shell history for key-shaped material. Record: service, key label/prefix only, where it is used, what it can do. Never the full value.
2. **Score the blast radius** — a key that can spend money or move assets outranks a read-only analytics key. Note which keys share a service account, because rotating one may not close the hole.
3. **Map dependents before touching anything** — for each key, list the jobs, scripts, and integrations that present it. If you cannot name a key's dependents, that is the first problem to fix.
4. **Rotate in the safe order** — issue the new key, deploy it to every dependent, verify each dependent works, then revoke the old key. One service at a time; never batch-revoke across services.
5. **Shrink what each key can do** — while you are in the dashboard anyway: scope keys to the endpoints and IP ranges actually used, and delete keys with no dependents instead of rotating them.
6. **Write the next date down** — rotation that depends on someone remembering is a one-time event. Record the cadence per service tier and where the inventory lives.

## Guardrails

- A key that has appeared in chat, a ticket, or a public repo is exposed: rotate it even if "nobody saw it" — do not debate, just schedule it
- Never store the inventory with the keys themselves; prefixes and labels only
- If a service offers only one active key at a time, schedule the swap inside a maintenance window and warn dependents' owners first

## Output format

A rotation plan: the key inventory (labels and scopes only), blast-radius ranking, per-key rotation steps with dependents verified, and the standing rotation cadence.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
