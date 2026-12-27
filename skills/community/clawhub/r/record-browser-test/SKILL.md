---
name: record-browser-test
description: >-
  Run a browser test as a script and record it as a captioned, replayable MP4, so the video itself proves which tests ran, what each one checked, and whether it passed. Use this skill whenever the user says "record the browser test", "can you record the browser tests", "capture a video of the test", "make an mp4 of the test", "prove what tests ran", "video proof of the test", "I want to replay the test", "show my recordings", "open the recordings library", "delete an old recording", or asks for footage or evidence of an automated browser run - even if they do not name the skill. Not for choosing what to test or driving a flow interactively (e2e-verify).
---

# Record Browser Test

The test is a script. It runs in a throwaway Chrome that records its own tab, and the video shows every step, every expected-versus-seen check and a closing verdict, stamped with the target, commit and time. Someone who did not watch it can replay the video and judge the result.

Deciding which flows to test, or walking them interactively, belongs to `e2e-verify` (if installed), which can hand its walk to this skill.

## What a run produces

One folder per run, `~/.claude/recordings/<date>-<host>/`, outside every repo (`RECORDINGS_DIR` moves it):

| File | Holds |
|---|---|
| `recording.mp4` | The video |
| `receipt.html` | A self-contained page: the video, every check with expected and seen values, timestamps that jump the video, and the script |
| `recording.steps.json` | Every caption and check, machine-readable |
| `run.json` | The run summary, with the Claude session id when there is one (shown on the receipt as a `session <first 8 characters>` chip) |
| `result.json` | What the body returned, or `null` |
| `body.js` | The script that ran; running it again is the replay |

`--out <file.mp4>` puts the video elsewhere, with the receipt and steps log next to it as `<name>.receipt.html` and `<name>.steps.json`. That run has no `run.json` or `body.js` and does not appear in the library. Pass `--result <file.json>` with it, because otherwise `result.json` lands in the current directory, which may be a repo. With `--out`, a previous run's files at those paths are deleted first, so a stale file is never reported as this run's.

## Requirements

Node 22 or newer, and Chrome or Chromium, which is found in the standard install locations or through `--chrome <path>` or `CHROME_PATH`. Nothing else is installed or downloaded. Git is optional and only read for the commit stamp.

## Workflow

`<skill-dir>` is the absolute path of the folder holding this file.

1. **Gate the target.** Local or staging only, never production, and name the host in the report. The runner refuses a non-loopback host unless you pass `--allow-host <host>`, which you do after checking that the page shows no personal or regulated data. That check is yours, not a question for the user, and recording needs no approval or click from them either. Handing the runner a one-time sign-in URL is different and does need their yes (see "When a test account cannot sign in").
2. **List the assertions first,** each with its expected value taken from the requirement. Copy [references/flow-body.js](references/flow-body.js) and turn each into a `rec.check(label, actual, expected)`. An expected value read back from the page can never fail:
   - ❌ `rec.check('rows match', rowIds(), rowIds())`
   - ✅ `rec.check('Alpha row ids', rowIds(), ['a1b2', 'c3d4', 'e5f6'])`

   To check a prefix, slice by `expected.length`, not by a hand-counted number.
3. **Caption every action.** The body is `async rec => { ... }`. Call `rec.show({ step, doing })` before each action, `rec.show({ saw })` for what you observed, and `rec.show({ suite })` for the title line. `rec.check` accepts strings, numbers, booleans, `null`, arrays and plain objects, and throws on anything else. A body with no checks records footage, not a verdict.
4. **Rehearse, then record.** Run from the repo under test so the stamp carries its commit; outside a repo there is no commit, and the report says so.

   ```bash
   node <skill-dir>/references/record-run.mjs --url http://localhost:3000/screen --body my-body.js --rehearse
   ```

   `--rehearse` signs in and reaches the screen as a real run does, runs the body with no capture, prints every check, and exits as a real run would. It writes no files. Fix the body until the checks say what you expect, then run the same command without `--rehearse`. The run launches its own Chrome, records, ends on a card listing up to 10 checks (failures first), closes Chrome and prints JSON.
5. **Read the outcome.**

   | Exit | Meaning |
   |---|---|
   | `0` | Recorded, no check failed. With `verdict none` nothing was asserted, so it is not a pass |
   | `3` | Recorded, at least one check failed (labels in `failed`) |
   | `1` | The run or recording failed: server down, redirected off the host, Chrome closed, timeout |
   | `2` | Bad arguments, a refused host or profile, or no Chrome |

   `verdict` in the JSON is `pass`, `fail`, `none` or `error`. `headerPatched: false` means the file plays but reports a wrong length.
6. **Play the video to the end.** A file can be written and still not decode, so exit `0` from the runner is not enough. Run `node <skill-dir>/references/play-check.mjs recording.mp4`. It plays the file in a headless Chrome in about the video's length; pass `--timeout <s>` for a video near or over the default 120 s. Exit `0` with `"played": true` is `played to end: yes`, exit `1` is `no` (quote its `error`), and if it could not run, write `not run`.
7. **Hand the recording to the user.** If your tool list has one that sends a local file to the user (in the Claude desktop app, `SendUserFile`), call it with `receipt.html` and `recording.mp4`, the `Recording:` line as the caption, and the display mode left to the client. Send nothing only when there is no such tool or the page showed real records; test data is not a reason to skip. In those two cases print the absolute paths and one open command (`explorer /select,<path>`, `open -R <path>` or `xdg-open <folder>`). Don't upload the video or publish it as an artifact, because a screen recording can carry regulated data.

## Flags

| Need | Flag |
|---|---|
| Sign in, or click through to the screen the video should open on | `--setup <file.js>` holding `async () => { ... }`. It runs on every run, after the page loads and before recording starts, so nothing in it is on the video. The runner only waits for `document.readyState`, so poll inside it for the app's own ready state. It must end on the target origin and be safe to repeat |
| Keep a login between runs | `--profile <dir>`, a dedicated empty directory outside the repo, signed in with a throwaway test account. Real browser profiles are refused |
| A speed claim | `--dwell 0`. The pace pill says `REAL TIME`, and captions flash too fast to read |
| A different reading pace | `--dwell <ms>` (default 600 per caption update). The pill says `PACED`, and the card's timer is not the speed of the test |
| The caption covers a control | `--corner bottom-left` (default top-left) |
| A run that could hang | `--timeout <s>` (default 600) |
| Blur a name or account number | `--mask <css selector>`, repeatable. It hides pixels only: anything passed to `rec.show` or `rec.check` still appears in the caption and the steps log, so keep masked text out of both |
| Open the receipt when the run ends | `--open`. Off by default because the window takes the user's focus. Still skipped for `--rehearse`, `--no-open`, `CI`, an unattended session and Linux with no display. The JSON's `opened` is `yes`, `skipped: <why>` or `failed: <why>`; `yes` means the opener started, not that a window was seen |
| Watch the run | `--foreground`. Off by default, for the same reason. Closing the window ends the run |
| Keep the query string in the log | `--show-query`. By default the query and fragment are redacted in the steps log and error messages, because they often carry tokens |

Use `--open` and `--foreground` only when the user asks for them.

## When a test account cannot sign in

Some apps sign in by handoff: one app opens the target in a new tab with a one-time token in the URL, and the target keeps its session per tab. `--profile` cannot carry that between runs. The only route is to give the runner the handoff URL as `--url`. That moves a credential from one browser to another, so get the user's explicit yes for that run; a yes for an earlier run does not carry over.

- **Capture the URL without spending it.** The target usually consumes the token on first load. In the launching app, override `window.open`, or `HTMLFormElement.prototype.submit` when it submits a hidden `target=_blank` form, so the code records where it would have gone. The app's source shows which it uses. If a tab opened anyway, the URL is spent: close the tab and get a new one.
- **Use it once, right away.** Rehearsals and failed runs spend it too, so mint another for each.
- **Reach the right screen in `--setup`,** so an entry page with personal data is never on the video.
- **Keep the URL out of files, work items and chat.** The runner cannot redact shell history or the command line.

## Past recordings

`node <skill-dir>/references/library.mjs` serves a page listing every recording, where the user can view the receipt, download the video, or delete a run after a confirmation. It runs on the loopback address with a random token in the URL, opens the user's browser (`--no-open` to skip), closes after 60 idle minutes (`--idle <minutes>`), and reads another folder with `--root <dir>`.

When the user asks to see or manage recordings, start it in the background and open the printed URL for them, in your in-app browser pane if you have one (with `--no-open`). Say it closes itself when idle, and stop it when they are done. Recordings are never cleaned up automatically, and deleting is permanent, so delete one yourself only when the user asks.

## Report

```
Recording: <path> · <seconds> s (<paced N ms/update | real time>) · <host> · commit <sha> · verdict <pass|fail|none|error> · played to end: <yes|no|not run>
Delivered: <file card sent | path only - no send-file tool in this session | path only - real records on screen>
Receipt: <path to receipt.html> · opened in browser: <yes | skipped: why | failed: why> · all recordings: node <skill-dir>/references/library.mjs
Tests: <n> checks, <p> pass, <f> fail - <label of each failed check>
Not covered: <flows or paths the body did not drive>
```

Fill every slot. With no recording, write `Recording: none - <why>`. Zero failing checks is a valid outcome; report `verdict none` as "walked, not asserted".

## Limits

- **One page.** A full page load during the body ends the recording. Sign in through `--setup` or `--profile`, then drive same-page interactions. A multi-page flow needs another engine and `Recording: none`.
- **Synthetic events.** `el.click()` and dispatched events are not trusted input, so handlers that need a real gesture, file pickers and native dialogs can't be driven.
- **Checks read the DOM.** Layout and visual claims need a person watching the footage.
- **Platforms.** Exercised on Windows only. On a Mac, check first whether tab capture asks for the system Screen Recording permission. The runner cannot answer that prompt; the user grants it once in System Settings.
- Personal or regulated data on screen makes the files sensitive: keep them local and delete them from the library when done.
