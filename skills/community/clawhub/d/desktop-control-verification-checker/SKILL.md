---
name: desktop-control-verification-checker
description: Use when an agent has run Desktop Control (desktop-control by matagul) and its output is about to be trusted: verifies that clicks and typing landed where intended using screenshots and get_mouse_position, that coordinates stayed within get_screen_size bounds, that the correct window was active, and that the failsafe and approval settings matched the risk of the run. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside desktop-control; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: desktop-control
  subject-publisher: matagul
  subject-version: 1.0.0
---

# Desktop Control Verification Checker

Desktop Control drives a real desktop through a `DesktopController` built on PyAutoGUI: `move_mouse` and `click` at absolute pixel coordinates, `type_text` and `hotkey` for keyboard input, `drag` and `scroll`, screen reading through `screenshot`, `get_pixel_color`, and `find_on_screen`, window handling through `get_all_windows` and `activate_window`, and clipboard access. Its output is not a file; it is physical state changed on the user's machine: forms submitted, files dragged, text typed into whatever window had focus. A coordinate that misses, or a window that was not the one intended, acts on the wrong application with real consequences and no undo log. This checker verifies the run against screen evidence before its results are trusted.

Desktop automation leaves no transaction log on the target side; the machine simply ends up in whatever state the actions produced. Verification therefore leans on the artifacts the controller can produce, screenshots above all, and on reading back the state the run claimed to create.

## What the subject claims

- Mouse control is absolute and pixel based: `move_mouse(x, y, duration=0, smooth=True)`, `click(x=None, y=None, button='left', clicks=1, interval=0.1)`, with coordinates starting at (0, 0) in the top-left corner.
- Screen reading verifies position and content: `screenshot(region=None, filename=None)` returns a PIL Image, `get_pixel_color(x, y)` returns an RGB tuple, and `find_on_screen(image_path, confidence=0.8)` returns a bounding box or None.
- Window targeting is explicit: `activate_window(title_substring)` brings a window to the front by title, and `get_active_window()` returns the currently focused window's title.
- Safety features are named: a failsafe that aborts when the mouse moves to any screen corner, a pause control with `is_safe()`, an approval mode through `DesktopController(require_approval=True)`, bounds checking, and logging of all automation actions.
- Known limits are stated honestly: "Windows DPI scaling may affect coordinate accuracy", multi-monitor setups may use negative coordinates, and "Some applications may block simulated input (games, secure apps)".

- The controller is constructed with safety switches at construction time, as in `DesktopController(failsafe=True)` and `DesktopController(require_approval=True)`, and the document lists the failsafe corners exactly: (0,0), (width-1, 0), (0, height-1), (width-1, height-1).

- Typing speed is controllable and observable: `type_text(text, interval=0, wpm=None)`, with human-like rates such as 60 WPM offered for cases where instant input is rejected or watched.
- The window API returns titles, not handles: `get_all_windows()` returns a list of window titles and `get_active_window()` returns the focused title as a string, which is why substring collisions are a live risk.
- Dependencies are named: PyAutoGUI as the core engine, Pillow for images, OpenCV optionally for recognition, and PyGetWindow for window management, installed together by one pip command.

## Failure modes this checker watches

**Click landed somewhere else.** Coordinates computed for one resolution, DPI scaling, or window layout land on a neighboring control when any of those differ at run time. The run reports a click at the right numbers while the machine received it on the wrong button, and nothing in the action log alone reveals the miss.

**Typing into the wrong window.** `type_text` goes to whatever has focus. If `activate_window` matched a different window than intended (a title substring can match several), or focus shifted after activation, passwords, messages, or commands can be typed into a chat, a terminal, or a document that was never the target.

**Template match trusted past its confidence.** `find_on_screen` with a lowered confidence threshold, or a stale template image, can return a box for the wrong element or an old position. Clicking the center of a false match acts confidently in the wrong place.

**Safety features off for a risky run.** The subject offers failsafe, approval mode, and bounds checking, and its performance tips even suggest disabling the failsafe for speed. A run over the user's real applications with the failsafe disabled and no approval mode has no abort path when something goes wrong mid-sequence.

**Completion claimed without screen evidence.** A form fill or drag sequence can silently fail at any step: a field that did not take focus, a drag that dropped early, an app that blocked simulated input. Without a closing `screenshot` or a `get_pixel_color` or text read-back, "done" is a hope, not a result.

**Clipboard overwritten without notice.** `copy_to_clipboard` replaces whatever the user had copied. A run that uses the clipboard as scratch space and never restores or mentions it destroys user data as a side effect.

## Procedure

1. Before trusting the run, confirm the controller's configuration: failsafe state, approval mode, and whether the task's risk called for them. A consequential run with failsafe off and no approval mode is flagged with that evidence.
2. Check every coordinate used against `get_screen_size()` for the run's display setup, accounting for negative coordinates on secondary monitors. Any out-of-bounds target fails the step that used it.
3. Confirm window targeting: compare `get_active_window()` output at the time of typing or clicking with the intended window title, and check whether the `activate_window` substring could match more than one entry in `get_all_windows()`.
4. Require closing evidence: a `screenshot` taken after the final action, saved to a file, whose content shows the claimed end state (submitted form, moved file, typed text in place). Read typed content back where the application allows it.
5. For any `find_on_screen` action, record the template used and the confidence threshold. Below the subject's 0.8 default, require a screenshot showing the matched region before the click counts.
6. Review the action log the subject promises and reconcile it with the reported steps: every reported action present, no unreported actions, and clipboard use disclosed with the prior contents restored or the loss reported.
7. Refuse to pass a run whose only evidence is the sequence of calls it issued.

8. Reconcile the run against DPI and display facts: record `get_screen_size()` from the run and compare it with the resolution the coordinates were planned for, since the document warns DPI scaling shifts accuracy.
9. For drag operations, require evidence the object arrived: a screenshot of the destination after the drag, because a drag that releases early leaves the file in neither place the report expects.

10. Where text was typed at speed into a field that validates input, read the field back from the closing screenshot character by character; dropped keystrokes are a known cost of instant typing.
11. Confirm any region screenshot used as evidence covers the control the report discusses, using the region tuple recorded with it.
12. If OpenCV was unavailable in the run, confirm no `find_on_screen` result was relied on, since recognition depends on it.

## Verdict form

`DESKTOP-CONTROL-VERIFY: PASS` or `DESKTOP-CONTROL-VERIFY: FAIL <mode> <evidence>` with fields: target window confirmed active (yes/no), coordinates within bounds (yes/no), failsafe and approval settings, closing screenshot shows claimed end state (yes/no), clipboard side effects disclosed (yes/no).

## Worked example

An example run: an agent fills a form in a desktop application and reports it submitted. The checker asks for the closing screenshot and finds the form still open with the name field empty and the cursor sitting in a chat window behind it; `get_active_window()` at typing time names the chat application, because the `activate_window` substring matched both windows and the chat was already focused. The checker issues FAIL typing-into-wrong-window, evidence: active window title at input time and the closing screenshot showing an unsubmitted form. Nothing is reported as sent, and the stray text in the chat is flagged to the user before the run is repeated with an exact window match. The rerun activates the exact window first, confirms focus with `get_active_window()`, and the closing screenshot shows the submitted form before anyone calls it done.

The stray text typed into the chat is also part of the evidence the user sees, so they can delete it knowing exactly what was sent where.

## Limits

This checker verifies a run against screenshots, window titles, and the action log. It cannot reconstruct what the screen showed at moments no screenshot captured, cannot undo actions a bad run already took on the machine, and cannot verify applications that block simulated input or screen capture; for those it can only report the evidence gap. It also cannot tell whether the user was watching or interrupted the run midway, beyond what the log and the final screen show; where the log and the screenshot disagree, the screenshot is the stronger evidence.

A screenshot proves the visible state at capture time. It cannot prove a background process finished, a file finished saving, or a web action committed on a server; where the run claims those, this checker requires the target application's own confirmation in frame.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "desktop-control-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
