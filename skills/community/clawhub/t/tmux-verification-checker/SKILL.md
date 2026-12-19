---
name: tmux-verification-checker
description: Use when an agent has run Tmux (tmux by steipete) and its output is about to be trusted: it verifies that keystrokes went to the intended session, window, and pane on the isolated socket, that captured pane output is complete and current, and that claimed completion of orchestrated coding agents is proven by the pane state rather than assumed. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside tmux; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: tmux
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Tmux Verification Checker

The Tmux skill remote-controls interactive CLIs by sending keystrokes into tmux panes and scraping pane output with `capture-pane`. It works over an isolated socket under `CLAWDBOT_TMUX_SOCKET_DIR`, targets panes as `session:window.pane`, waits for patterns with `scripts/wait-for-text.sh`, and can orchestrate several coding agents in parallel sessions. Everything it reports is a scrape of a terminal that may have scrolled, stalled, or belonged to a different session than intended. This checker confirms the target, the input, and the output before a scraped pane is treated as a result.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- Sessions run on an isolated socket, default path `"$CLAWDBOT_TMUX_SOCKET_DIR/clawdbot.sock"`, so agent sessions do not collide with the user's own tmux server.
- Pane targets follow the format `session:window.pane`, defaulting to `:0.0`, and sessions can be enumerated with `list-sessions` and `list-panes -a`.
- Safe input uses literal sends, `send-keys -t target -l -- "$cmd"`, with control keys sent separately, for example `send-keys -t target C-c`.
- Output is read with `capture-pane -p -J -t target -S -200`, and `scripts/wait-for-text.sh` polls a pane for a regex with a default timeout of 15 seconds.
- Python REPL sessions should set `PYTHON_BASIC_REPL=1`, because the non-basic REPL breaks send-keys flows.
- Completion of a parallel coding agent is detected by the shell prompt (such as the `❯` or `$` marker) returning in the captured pane.

## Failure modes this checker watches

**Keystrokes delivered to the wrong pane.** A target string that resolves to the wrong session, window, or pane types a command into a live terminal nobody meant to touch. The scrape afterward looks like output, so the misdelivery hides behind plausible text.

**Socket confusion.** Commands run without `-S "$SOCKET"` reach the default tmux server instead of the isolated clawdbot socket, or the reverse. The agent then reports on sessions that are not the ones it started, and cleanup can kill the wrong server entirely.

**Truncated capture read as complete output.** `capture-pane -S -200` returns only the last 200 lines. A long run whose decisive error scrolled past the window still produces a clean-looking tail, and a verdict drawn from the tail alone misses the failure above it.

**Prompt detection mistaken for success.** A returned prompt proves the shell is idle, not that the command succeeded. A coding agent that exited on an error also returns to a prompt, so treating the prompt as completion passes failed work as finished.

**Partial or echoed input read as program output.** With literal sends missing, keystrokes can be interpreted as shortcuts, and the pane can show the echoed command rather than its result. Scraping too early captures the echo and reports it as the answer.

**Stale pane state.** A session left over from an earlier task can hold old output that matches the expected pattern. `wait-for-text.sh` then succeeds instantly against history, and the agent reports a result that the current run never produced.

**Monitor commands pointed at the wrong socket.** The skill requires printing monitor commands after starting a session. If those commands omit the socket path or name another session, the human who tries to watch or intervene attaches somewhere else, and the safety net the skill promises is an address that leads to the wrong room.

## Procedure

1. Record the socket path used for every command and confirm it matches the `CLAWDBOT_TMUX_SOCKET_DIR` convention. Any command missing the `-S` flag is listed in the verdict.
2. Run `tmux -S "$SOCKET" list-sessions` and `list-panes -a` and confirm the target `session:window.pane` exists and is the session the task intended, checking its working directory and running command.
3. Before trusting a capture, take a fresh `capture-pane -p -J -t target -S -200` and compare its tail with the capture the subject reported. Divergence means the reported output is stale.
4. When the claim depends on a long run, widen the capture (for example `-S -500` or more) and confirm no error, traceback, or nonzero exit marker appears above the reported tail.
5. For completion claims, require more than a returned prompt: look for the command's own success evidence in the pane, such as its exit line, produced file, or expected final output, and record which evidence was seen.
6. Check that sends used the literal form `send-keys -l` for command text. If sends were not literal, re-verify the pane shows program output rather than an echo or a partially interpreted line.
7. For Python REPL sessions, confirm `PYTHON_BASIC_REPL=1` was set in the launch line visible in the pane history.
8. For `wait-for-text.sh` results, confirm the matched pattern's line position is after the point where the current command was sent, not in scrollback from an earlier run.
9. After any cleanup claim, re-list sessions on the socket and confirm the named session is actually gone, and that unrelated sessions remain.
10. Verify the monitor commands printed at session start carry the same socket path and session name used in the run, so a human following them reaches this session.
11. Refuse to pass output whose session, socket, or capture window cannot be established.

## Verdict form

`TMUX-VERIFY: PASS` or `TMUX-VERIFY: FAIL <mode> <evidence>` with fields: socket path, target pane, session list confirmation, capture depth used, completion evidence seen (not just prompt), literal-send confirmation, and cleanup re-list result where applicable.

## Worked example

An agent orchestrates two coding sessions, `agent-1` and `agent-2`, and reports both done because the poll found the `❯` prompt in each pane. The checker widens the capture on `agent-2` to 500 lines and finds a build error and an agent exit message above the returned prompt; the shell was idle because the agent had died, not because it finished. The verdict is `TMUX-VERIFY: FAIL prompt-as-success agent-2 pane shows error exit at scrollback, prompt returned after failure`. The fix in `agent-1` passes on its own file evidence; `agent-2` goes back to work instead of into the report.


The lesson the checker enforces is the skill's own one: the pane is evidence, and evidence has a depth, a socket, and a session name, all three of which have to match the claim before the claim stands.

## Limits

This checker verifies what the pane shows and which session it belongs to; it cannot prove the program inside the pane told the truth about its own work, which needs the program's artifacts checked directly. Terminal scrapes are inherently partial for full-screen interfaces that redraw in place. It cannot recover output that scrolled beyond the pane's history limit before anyone captured it.


It also cannot distinguish two sessions with identical names on different sockets beyond the socket evidence the run recorded, which is why step 1 insists on recording it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "tmux-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
