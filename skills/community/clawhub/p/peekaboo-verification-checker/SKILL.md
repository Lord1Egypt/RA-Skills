---
name: peekaboo-verification-checker
description: Use when an agent has run Peekaboo (peekaboo by steipete) and its output is about to be trusted: it verifies that clicks, typing, and app or window actions landed on the intended element in the intended app, that screenshots and see output came from the claimed screen or window, and that no text was typed into the wrong field or target. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside peekaboo; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: peekaboo
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Peekaboo Verification Checker

Peekaboo is a full macOS UI automation CLI: it captures screens with `image`, maps interface elements with `see`, and drives input with `click`, `type`, `press`, `hotkey`, `drag`, `scroll`, and `swipe`, plus app, window, menu, dock, dialog, and clipboard management. Commands share a snapshot cache, elements are targeted by ID from a `see` snapshot (such as `B1` or `B3`), by query, or by coordinates, and most commands accept `--json` for scripting. UI automation acts on the user's real desktop, where a click one element off can send a message, approve a dialog, or type a password into the wrong field. This checker confirms target, action, and result from fresh captures before an automation run is reported as done.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- The reliable flow is see, then click, then type: `peekaboo see --annotate` produces a snapshot with element IDs, and interaction commands target those IDs with `--on`.
- Screenshots come from `peekaboo image` with targeting by `--mode screen|window|frontmost`, `--screen-index`, `--window-title`, or `--window-id`, and options including `--retina` and `--analyze`.
- Interaction commands accept targeting parameters `--app`, `--pid`, `--window-title`, `--window-id`, and `--snapshot`, where the snapshot defaults to the latest.
- Typing supports control of delivery: `peekaboo type "Hello" --return`, `--clear`, `--delay`, and `--wpm`, and `paste` sets the clipboard, pastes, and restores it.
- System control covers `app launch/quit/relaunch`, `window focus` and `window set-bounds`, `menu click` by item or path, `menubar`, `dock`, `dialog`, and `space`.
- The skill requires Screen Recording and Accessibility permissions, checked with `peekaboo permissions`, and advises using `see --annotate` to identify targets before clicking.

## Failure modes this checker watches

**Stale snapshot targeting.** Element IDs come from a snapshot, and snapshots age the moment the UI changes: a dialog opens, a list reorders, a window scrolls. Clicking `--on B3` from an old snapshot can land on a different element that now holds that ID, and the automation proceeds as if it hit the intended control.

**Text typed into the wrong field or app.** A `type` command delivers keystrokes to whatever holds focus. If focus never moved, or moved to a chat window instead of the form, the text, which in the skill's own example flow includes a password, lands somewhere it can be read, sent, or saved by the wrong application.

**Screenshot of the wrong target presented as evidence.** An `image` capture aimed by window title can match a different window with a similar title, or fall back to the frontmost window. The resulting picture is genuine and still proves nothing about the window the report describes.

**Action reported, state unchanged.** A click that missed, a menu item that was disabled, or an app quit that a dialog blocked all leave the desktop exactly as it was. Reporting the command's exit as the outcome passes an unchanged system as a completed task.

**Coordinate drift across displays and scaling.** Raw `--coords` targeting depends on screen arrangement and retina scaling. Coordinates recorded on one display configuration can point at a neighboring window or a different control on another, with no error raised.

**Clipboard left altered.** The `paste` command promises to restore the clipboard after pasting. A run that fails midway can leave the pasted content, which may be sensitive, sitting on the user's clipboard for the next application to read.

**Dialog handled by assumption.** System dialogs for permissions, saves, and confirmations appear unpredictably and take focus. An automation that clicks through an assumed dialog position, or never notices one, can confirm a destructive prompt it never read, or stall behind a dialog while reporting the underlying task as done.

## Procedure

1. Record the run's targeting basis: the snapshot ID used, the `see` capture it came from, and the app, window title or ID, and element IDs or coordinates for each action.
2. Check snapshot freshness: confirm the `see` capture was taken in this run, after the last known UI change, and that the annotated image shows the element the ID was claimed to name.
3. Before trusting any consequential action, require a post-action capture: a fresh `see` or `image` of the same window, compared against the expected result (field filled, dialog dismissed, window moved, app quit).
4. For typed text, verify from the post-action capture that the text appears in the intended field of the intended app, and scan the capture for the same text appearing anywhere unintended.
5. For screenshots offered as evidence, verify the capture parameters (`--mode`, `--window-title` or `--window-id`, `--screen-index`) match the claim, and confirm visible content in the image belongs to that window.
6. For app and window claims, re-check state directly: `peekaboo list apps --json` or the window list should show the claimed running state, focus, and bounds.
7. For menu, menubar, and dock actions, verify the resulting application state changed as claimed (new window opened, setting toggled) rather than accepting the click as proof.
8. After any `paste` use, read the clipboard and confirm it holds what it held before the run, per the restore promise.
9. Confirm `peekaboo permissions` showed Screen Recording and Accessibility granted; captures or actions from a run with missing permissions are unproven.
10. Check for intervening dialogs in the post-action capture: any dialog present must be identified and its handling stated, not clicked through silently.
11. Refuse to pass any action whose post-action state was never captured.

## Verdict form

`PEEKABOO-VERIFY: PASS` or `PEEKABOO-VERIFY: FAIL <mode> <evidence>` with fields: snapshot ID and freshness, target app and window confirmed, element IDs or coordinates used, post-action capture result, typed-text placement confirmation, evidence-screenshot target confirmation, and clipboard restore result where paste was used.

## Worked example

An agent follows the see, click, type flow to fill a login form in Safari, clicking element `B3` from its snapshot and typing an email and a password. The checker compares the snapshot timestamp with a settings dialog that opened over the page after the snapshot was taken: `B3` in the live UI is now the dialog's confirm button, and the post-action capture shows the email typed into the dialog's search field instead. The verdict is `PEEKABOO-VERIFY: FAIL stale-snapshot-targeting snapshot predates an intervening dialog; typed text found in dialog field, not the login form`. The run is redone from a fresh `see` after dismissing the dialog.


The general rule the example leaves behind: on a live desktop, a snapshot is a photograph, not a promise, and any action that matters gets a second photograph after it lands.

## Limits

This checker verifies state from captures taken at check time; a UI that changed again between the action and the check can obscure what the action itself did. It cannot see content that applications do not expose to the accessibility tree or screen capture. Judging whether automating a given action was appropriate in the first place is outside its scope; it verifies aim and effect, not intent.


It also cannot rewind the desktop: if a mistargeted action already sent, saved, or deleted something, the checker can document the evidence but the remedy belongs to the application involved.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "peekaboo-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
