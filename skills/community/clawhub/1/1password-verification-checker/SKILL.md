---
name: 1password-verification-checker
description: Use when an agent has run 1password (1password by steipete) and its output is about to be trusted: verifies that op commands ran inside a fresh tmux session, that op whoami succeeded before any secret read, that the correct account was used, and that no secret value reached logs, chat, or files. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside 1password; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: 1password
  subject-publisher: steipete
  subject-version: 1.0.1
---

# 1password Verification Checker

The 1password subject skill sets up and uses the 1Password CLI, `op`, following the official get-started
flow in `references/get-started.md` with worked commands in `references/cli-examples.md`. Its workflow
checks the OS and shell, verifies `op --version`, confirms desktop app integration is enabled and the app is
unlocked, then signs in and works only inside a fresh dedicated tmux session, because the shell tool uses a
fresh TTY per command. It requires `op whoami` to succeed before any secret read, uses `--account` or
`OP_ACCOUNT` when multiple accounts exist, and prefers `op run` and `op inject` over writing secrets to
disk. Each of those guardrails can be skipped silently in a run that still produces the right looking
answer, so the run's trail needs verification.

## What the subject claims

- "REQUIRED: create a fresh tmux session for all `op` commands (no direct `op` calls outside tmux)", with
  a fresh socket and session name and no reuse of old session names.
- Sign in happens inside tmux with `op signin` expecting an app prompt, and access is verified inside tmux
  with `op whoami`, which "must succeed before any secret read".
- Desktop app integration must be enabled per the get-started reference and the app unlocked before sign-
  in works through that route.
- Guardrails state: "Never paste secrets into logs, chat, or code" and "Prefer `op run` / `op inject` over
  writing secrets to disk."
- If a command returns "account is not signed in", the remedy is to re-run `op signin` inside tmux and
  authorize in the app, and if tmux is unavailable the instruction is to stop and ask.

## Failure modes this checker watches

### op run outside tmux
Running `op` directly in a fresh TTY shell invites repeated prompts and partial failures, and any workaround
invented on the spot bypasses the session discipline the subject requires. A result produced that way was
obtained outside the stated procedure, however correct the value looks.

### Secret read before identity verified
Reading a secret before `op whoami` succeeds inside the session, or against the wrong account in a multi-
account setup, can pull a credential from the wrong vault or the wrong identity entirely. Similar names
across accounts make this error plausible and hard to notice from the output alone.

### Secret leaked into logs, chat, or code
Echoing a retrieved value to prove success, pasting it into a file instead of using `op run` or `op inject`,
or letting it appear in a captured tmux pane that is then quoted onward defeats the purpose of a secret
manager. The leak is the failure, regardless of whether the task itself completed.

### Stale session or reused session name
Reusing an old tmux session name or socket, against the subject's fresh session rule, can attach to a
session signed into a different account or left over from an earlier task. Commands then run with an
authorization nobody in this run actually performed.

### Install or sign-in steps guessed
The subject says to follow the official CLI get-started steps and not guess install commands. A run that
invents an install route, skips the app integration check, or uses `op account add` where app integration
was claimed has diverged from the verified path and may leave a half configured setup reported as ready.

### Wrong vault or item with a similar name
Vaults often hold production and personal items with near identical names. A run can follow every procedural
step and still inject the wrong item, and the receiving system fails or, worse, works against the wrong
environment.

## Procedure

1. Reconstruct the run from its command record: every `op` invocation must appear inside a tmux session
   created fresh for this run, with a new socket under the stated socket directory pattern and a
   timestamped session name. Any direct `op` call outside tmux fails the run.
2. Check ordering inside the session: `op signin` with an app authorization, then `op whoami` succeeding,
   both before the first command that reads, injects, or runs with a secret. A read that precedes a
   successful whoami fails.
3. Confirm the account: the whoami output's account must match the intended account, and where multiple
   accounts exist the run must show `--account` or `OP_ACCOUNT` selecting it. Record the account identifier
   only, never any secret.
4. Confirm the setup claims that the run relies on: `op --version` output present, desktop app integration
   stated as enabled, and the app unlocked, each evidenced in the run rather than assumed. An install step
   must match `references/get-started.md`, not an invented command.
5. Scan everything the run produced, including chat text, logs, code, files written, and any quoted tmux
   capture-pane output, for secret values. Compare against the shape of what was retrieved without
   reproducing it: presence in any output is a fail, reported by location only.
6. Check how secrets were delivered to their target: `op run` or `op inject` are the sanctioned routes. A
   secret written to a plain file on disk, an environment export left in a script, or a value pasted into
   code fails the guardrail check.
7. Confirm the session was closed with kill-session at the end of the run, so no signed-in session is left
   standing for a later task to inherit.

8. Record the vault and item names used, never their values, and compare them against the names the task
   specified. A near match is not a match, and any ambiguity between similar items must be resolved before
   use.
9. Confirm no `op` output was left in shell history files, scratch files, or the tmux pane beyond the
   session's life, by checking the places the run itself created.

## Verdict form

`1PASSWORD-VERIFY: PASS` or `1PASSWORD-VERIFY: FAIL <mode> <evidence>` with fields: tmux_session_fresh, whoami_before_read, account_matched, secret_leak_locations, delivery_route.

## Worked example

An example run: an agent retrieves a database credential and reports success, showing the value in its
summary to prove it worked. This checker finds the value in the run output, and also finds the first `op
read` was issued directly in the shell before any tmux session was created. Verdict: FAIL op run outside
tmux and secret leaked into logs, evidence being the command order and the output location, with the secret
itself never repeated. The credential is treated as exposed and the run is redone inside tmux with `op run`.

## Limits

This checker verifies the procedure and the outputs it can inspect; it cannot prove a secret was never
exposed in a channel it cannot see, and it cannot rotate or revoke a credential it finds leaked, which must
be done by the account owner in 1Password. It does not read secret values itself, so it checks for leaks by
shape and location rather than by value comparison. Whether the right secret was chosen for a task is a
judgement it can only partly check through vault and item names.

The checker keeps command order, account and item names, and leak locations only, and never a secret value,
so its own report cannot become the leak it is checking for.
If a leak is found, the verdict should say plainly that the credential needs rotation by its owner, since a
pass after exposure would mislead.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "1password-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
