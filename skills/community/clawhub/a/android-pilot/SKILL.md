---
name: android-pilot
description: "Stop hardcoding tap coordinates. Drives a real Android phone from your AI agent over plain adb — one Python file, standard library only, no root, no Shizuku, no MCP server, no account. Every selector-based tap resolves the element's live bounds from a fresh uiautomator dump (raw --xy is an opt-in fallback), so scripts survive reboots, resolution changes and small layout shifts. Finds and taps by text, content-desc, resource-id or class; types Korean, emoji and other Unicode via ADBKeyboard with --verify read-back; waits for text; saves verified PNG screenshots. 37 device-free unit tests. Use when the user wants to automate or test an Android device: send a message in an app, fill a form, walk through a flow and report where it breaks, read what is on the phone screen, or capture QA evidence."
version: 1.0.3
license: MIT-0
metadata:
  openclaw:
    emoji: "📱"
    requires:
      bins:
        - adb
    envVars:
      - name: ANDROID_SERIAL
        required: false
        description: Default device serial when more than one device is attached.
      - name: ANDROID_PILOT_ADB
        required: false
        description: Explicit path to the adb binary if it is not on PATH.
      - name: ANDROID_PILOT_IME
        required: false
        description: IME component id to use instead of com.android.adbkeyboard/.AdbIME.
---

# android-pilot

Your agent becomes the hands on a real Android device, and the device's own UI tree
becomes its eyes. Instead of writing `input tap 540 1900`, the agent says
"tap the element labelled Send" and the CLI finds that element in a fresh
`uiautomator` dump, computes its current centre, and taps it. When the resolution,
density or layout changes — a reboot resetting a 1080p override to 1440p moves *every*
button — nothing has to be rewritten.

One Python file, no dependencies beyond the standard library, no root, no Shizuku, no
MCP server, no account, no network calls. The shell (Claude Code, Cursor, Codex, a cron
job) is the brain; this is the deterministic hands.

## When to use it

Reach for it when the user's request is about something happening **on an Android
device**:

- "On my phone, open Settings and tell me what's on screen."
- "Type '내일 7시에 봐요' into the message field of this chat app and send it."
- "Walk through the signup flow of the app I just installed and tell me where it breaks."
- "Take a screenshot of the checkout screen for the bug report."
- "Wait until the upload finishes, then read the confirmation text back to me."

Not for iOS, and not for build or deploy work — those belong to the agent's own tools.

## Setup (about two minutes)

1. **adb** — install Android platform-tools so `adb` is on `PATH`, or set `ANDROID_HOME`.
   Check with `adb version` (this release was verified against platform-tools 37.0.1,
   `Android Debug Bridge version 1.0.41`).
2. **Python 3.9+** on the machine running the agent — `python3 --version`.
3. **On the phone**: enable Developer options → USB debugging, plug it in, and accept
   the "Allow USB debugging" prompt. `adb devices` must list it with state `device`
   (not `unauthorized`). Wireless works the same way once you have paired with
   `adb pair` / `adb connect` yourself; the skill never enables wireless debugging on
   its own.
4. **Only for Unicode / Korean typing** (ASCII needs nothing): install the free
   ADBKeyboard IME once. Download `ADBKeyboard.apk` from
   https://github.com/senzhk/ADBKeyBoard (MIT), then:

   ```
   python scripts/android_pilot.py keyboard install ADBKeyboard.apk
   python scripts/android_pilot.py keyboard on
   ```

   This switches the phone's default keyboard to ADBKeyboard. When you are done with
   Unicode input, `keyboard off` (which runs `adb shell ime reset`) restores the
   device's default keyboard — do that if the device is the person's daily phone.
   Prefer a **dedicated test device**: while ADBKeyboard is active it handles everything
   typed on the device, and `type` sends Unicode text through an Android broadcast
   (`am broadcast -a ADB_INPUT_B64 --es msg <base64>`, encoding only — not encryption)
   that other apps on the device may be able to observe. Never type passwords or other
   secrets (see Safety rules).

The CLI is `scripts/android_pilot.py`; run every command from the package root.

## Requirements checklist

| Requirement | Check | Good answer |
| --- | --- | --- |
| adb installed | `adb version` | `Android Debug Bridge version 1.0.41` |
| Device attached | `adb devices` | one line ending in `device` |
| Debugging authorized | `adb devices` | not `unauthorized`; if so, tap Allow on the phone |
| Screen awake and unlocked | `read`, or a screenshot | labels come back, screen is not the lockscreen |
| Python | `python3 --version` | 3.9 or newer |
| Unicode typing (optional) | `python scripts/android_pilot.py keyboard on` | `ADBKeyboard enabled + set as default IME` |

No root, no Shizuku, no emulator requirement, no cloud, no account, no telemetry.

## Tool scope & required permissions

What this skill runs and touches — and nothing else. Requested tool scope: **shell
access to the `adb` CLI only**.

| Capability | Scope |
| --- | --- |
| Shell | Runs the `adb` binary through Python's `subprocess.run` with an explicit argument list (`shell=False`; no shell string, no interpolation). No other executable, no `pip install`, no scripts downloaded at run time. |
| Network | None. No HTTP or socket code, no downloads, no telemetry, no accounts, no cloud calls; the skill never enables wireless debugging on its own (`adb pair` / `adb connect` is something you do yourself). |
| Device | One locally attached Android device over USB debugging (or one you paired yourself), one action at a time. No root, no Shizuku, no emulator requirement. |
| Filesystem | Reads the `ADBKeyboard.apk` path you pass to `keyboard install`; writes a screenshot only to the path given to `screenshot` (plus a `.part` temp file beside it). |
| Environment | `ANDROID_SERIAL` (default device serial), `ANDROID_PILOT_ADB` (path to the adb binary), `ANDROID_PILOT_IME` (IME component id, default `com.android.adbkeyboard/.AdbIME`; refused unless it is a plain `package/class` name, because `adb shell` runs it through the device shell), and `ANDROID_HOME` / `ANDROID_SDK_ROOT` / `PATH` to locate `adb`. |
| Device settings | Only the IME: `keyboard on` enables and selects ADBKeyboard (`adb shell ime enable` / `ime set`); `keyboard off` resets the default IME (`adb shell ime reset`). No other system setting is edited. |

Not included: network access, telemetry, credential access, reading other local files,
silent app installs (the only `adb install` is `keyboard install <the APK you pass>`),
and any command other than `adb`.

## Command reference

This is the exact surface of the shipped CLI. `--help` on the script or on any
subcommand reproduces it; do not invent flags that are not here.

| Command | What it does | Prints on success |
| --- | --- | --- |
| `devices` | List attached devices | one line per device: serial, state |
| `launch <package> [--wait N]` | Start an app by package name, then pause N seconds (default 4) | `launched com.example.chat` |
| `read` | Print every visible text and content-desc label, top to bottom, consecutive duplicates removed | one label per line |
| `find --text/--desc/--id/--cls <v>` | Locate an element and print its bounds and centre | `x1,y1,x2,y2  center=cx,cy  text='…' id='…'` |
| `tap --text/--desc/--id/--cls <v>` | Tap the matching element at its live centre | `tapped element at 970,2320` |
| `tap --xy X Y` | Tap raw coordinates (for canvas, WebView, games) | `tapped 540,1900` |
| `type "<text>" [--into] [--clear] [--verify] [--ascii]` | Type into the focused field | `typed + verified` / `cleared, typed` |
| `wait --text <v> [--gone] [--timeout N] [--poll N]` | Block until the text appears (`--gone`: until it disappears) | `found` / `gone` |
| `screenshot <out.png>` | Save a screenshot, header and trailer verified | `saved out.png` |
| `keyboard install <apk>` / `keyboard on` / `keyboard off` | Manage the ADBKeyboard IME | `ADBKeyboard enabled + set as default IME` |

Flags:

| Flag | Applies to | Meaning |
| --- | --- | --- |
| `--text`, `--desc`, `--id`, `--cls` | `find`, `tap` | Match that attribute; substring by default, case-sensitive |
| `--exact` | `find`, `tap` | Whole-value match instead of substring |
| `--index N` | `find`, `tap` | Take the Nth match (0-based) when several fit |
| `--xy X Y` | `tap` | Raw coordinate; off-screen points are refused, not sent |
| `--into` | `type` | Focus the first editable field before typing |
| `--field-id`, `--field-desc` | `type` (with `--into`) | Narrow which field gets the focus |
| `--clear` | `type` | Clear the field first (ignored with `--ascii`) |
| `--ascii` | `type` | Raw `input text`; ASCII only, refuses shell metacharacters |
| `--verify` | `type` | Read the field back and fail if the text did not land |
| `--gone` | `wait` | Wait until the text disappears instead of appearing |
| `--timeout`, `--poll` | `wait` | Deadline in seconds (default 120) and poll interval (default 1.5) |
| `--wait N` | `launch` | Seconds to let the app settle (default 4) |
| `--serial <id>` | any command, before or after the subcommand | Target one device when several are attached |

Text that starts with `-` must follow `--`, e.g. `type -- -5`.

Exit codes: `0` success, `1` handled failure (element absent, no device, timeout,
screenshot blocked), `2` bad usage (missing selector, invalid package name).

Environment: `ANDROID_SERIAL` (default device), `ANDROID_PILOT_ADB` (explicit path to
the adb binary), `ANDROID_PILOT_IME` (a different IME component than
`com.android.adbkeyboard/.AdbIME`).

## The loop that keeps it honest

Every task is the same four beats. The most common cause of a failed automation is
skipping the fourth.

1. **Preflight** — `devices`, then `read` to see where the phone actually is.
2. **Perceive** — prefer the UI tree (`read`, `find`) over pixels; target by `--text`,
   `--desc` or `--id`. Use `--cls` or `--xy` only when the tree has no better handle.
3. **Act once** — one tap, one type, one launch per step. Never chain actions blind.
4. **Verify** — `read`, `find` or a screenshot, and compare with what the step was
   supposed to change. Report what changed. If nothing changed, do not repeat the same
   tap: re-perceive, and after two failed attempts stop and show the screen.

Recipes:

| Task | Commands |
| --- | --- |
| Send a chat message | `launch <pkg>` → `type --into --clear --verify "<text>"` → `tap --desc "Send"` → `wait --text "Delivered" --timeout 60` |
| Fill a search box and read results | `type --into --clear --verify "<query>"` → `wait --text "<expected>"` → `read` |
| Prove a toggle changed | `read` → `tap --text "<setting>"` → `read` again and compare the rows |
| Evidence for a bug report | `screenshot shots/<task>-<step>.png` after each state change |
| Unlabeled control on a canvas | `screenshot` → pick the point from the image → `tap --xy X Y` → `screenshot` again |

## Worked session

The request: *"In the chat app, tell Jiwon I'll be there at seven, then confirm it
went out."*

```text
$ python3 scripts/android_pilot.py devices
emulator-5554   device
$ python3 scripts/android_pilot.py launch com.example.chat --wait 2
launched com.example.chat
$ python3 scripts/android_pilot.py read
Messages
Jiwon
are you free at 7?
Message
Send
$ python3 scripts/android_pilot.py type --into --clear --verify "내일 7시에 봐요 👋"
typed + verified
$ python3 scripts/android_pilot.py tap --desc "Send"
tapped element at 970,2320
$ python3 scripts/android_pilot.py wait --text "Delivered" --timeout 60
found
$ python3 scripts/android_pilot.py screenshot shots/chat-delivered.png
saved shots/chat-delivered.png
$ python3 scripts/android_pilot.py read
Messages
Jiwon
are you free at 7?
Delivered
내일 7시에 봐요 👋
Send
```

What that shows: the tap coordinate came from the tree, not from a guess; Korean and an
emoji went in through ADBKeyboard and `--verify` read the field back and confirmed it;
the success of the send was *waited for* rather than assumed; the screenshot is the
artefact the user gets. Element text, package names and coordinates differ per app and
device — that is the point of locating by label instead of by pixel.

## What to report back

End every task with three things, in a short table rather than prose:

| Step | Command | Observed change | Evidence |
| --- | --- | --- | --- |
| 1 | `devices` | `emulator-5554`, state `device` | — |
| 2 | `tap --desc "Send"` | `Delivered` appeared under the message | `shots/chat-delivered.png` |

Then: what was done, what changed on the device, and what was left untouched. Name the
device model and Android version once, if you read them off the device — do not state
them from memory.

## Safety rules

- **Use a dedicated test device when you can.** `keyboard on` replaces the phone's
  default IME, which then sees everything typed on the device, and `type` sends Unicode
  text via an Android broadcast (`am broadcast -a ADB_INPUT_B64 --es msg <base64>`)
  that other apps on the device may be able to observe — base64 is not encryption.
  An authorized USB-debugging host also has broad access to the phone. Finish with
  `keyboard off` (restores the original keyboard via `adb shell ime reset`), and when
  testing is over revoke USB debugging authorizations or disable USB debugging.
- **Never type secrets.** No passwords, PINs, pattern locks, card numbers, bank or
  payment screens, or one-time codes. The CLI does not detect or mask secrets, so this
  is a rule the agent has to follow: if a task reaches one of those screens, stop and
  hand the phone back to the person.
- **Ask before anything destructive.** Uninstall, clear app data, revoke permissions,
  delete files, reboot or change system settings: describe the exact effect and wait
  for a yes. This CLI has no uninstall, clear-data or reboot command, so reaching for
  raw `adb` to do it needs the person's approval in so many words.
- **Ask before changing the keyboard.** `keyboard on` replaces the phone's default IME;
  say so, and `keyboard off` when the Unicode work is finished.
- **Stay inside the task.** Only the app and the flow that was named. No wandering
  through other apps, no shipping screenshots or screen text anywhere.
- **One device.** With several attached, ask which serial to use and pass `--serial` on
  every call. Never fan out across devices.
- **Screenshots stay local.** They are written where the user asked for them and are not
  uploaded by anything in this package.
- **Respect the app's terms.** Automating a third-party app may violate its Terms of
  Service; use it on the user's own accounts and content.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `error: adb not found. Install Android platform-tools, set ANDROID_HOME, or set ANDROID_PILOT_ADB to the adb binary.` | adb not on PATH or not installed | install platform-tools, or point `ANDROID_PILOT_ADB` at the binary |
| `no devices attached` (from `devices`, exit 1) | nothing is plugged in or paired | cable, `adb kill-server && adb start-server`, re-pair Wi-Fi |
| `error: no devices/emulators found` | adb server sees no target | same as above; check the device is awake |
| `error: device unauthorized` | RSA prompt never accepted | tap Allow on the phone, then re-run |
| `error: more than one device/emulator` | several devices attached | pass `--serial <id>` |
| `element not found - nothing tapped` (exit 1) | label changed, off screen, or wrong attribute | `read` again, loosen to a substring, try `--desc`, `--index`, or `--xy` |
| `type FAILED: field shows [...]` | text went to the wrong field | add `--into`, and `--field-id`/`--field-desc` to pick the field |
| `ADBKeyboard not installed. Run: python android_pilot.py keyboard install <ADBKeyboard.apk>` | Unicode typed without the IME | install the APK, then `keyboard on` |
| `screencap did not return a PNG (secure screen or adb error)` | the screen sets `FLAG_SECURE` | no workaround; report it and use `read` instead |
| `uiautomator dump failed: ...` | canvas, WebView, game, or a screen that hides its nodes | fall back to `screenshot` + `tap --xy` |

## Limits (read these before selling the result)

- **Android only.** iOS is out of scope.
- **`tap --xy` is an opt-in fallback.** Selector-based taps (`--text`, `--desc`, `--id`,
  `--cls`) resolve fresh bounds from a `uiautomator` dump. Raw `tap --xy X Y` sends the
  coordinates you give directly (off-screen points are refused) and skips the dump, so
  it does not survive layout changes — use it only for canvas, WebView or game screens
  that expose no nodes.
- **Sees only what uiautomator exposes.** Jetpack Compose, WebView, games and
  `FLAG_SECURE` screens can report few or no nodes; those need `tap --xy` plus a
  screenshot.
- **No logcat, no APK install/uninstall, no swipe or long-press.** This package does
  app launching, reading, locating, tapping, typing, waiting and screenshots. For logs
  or gestures, the agent can call `adb` directly — outside this CLI's guarantees.
- **One action at a time.** One device per command, one task per device.
- **`--verify` cannot check password fields** (uiautomator returns masked text); skip it
  there — and per the safety rules, do not type into them at all.
- **`--ascii` is deliberately narrow**: it refuses non-ASCII and shell metacharacters.
  Use ADBKeyboard for anything else.
- **Unicode typing switches the device IME** until `keyboard off`.

## What's in the package

```
SKILL.md                      this file
README.md                     the project readme
LICENSE                       MIT-0
scripts/android_pilot.py      the whole CLI, one file, standard library only
scripts/test_android_pilot.py 37 device-free unit tests
```

Check the install without touching a device:

```bash
python3 scripts/test_android_pilot.py      # 37 tests, all pass
python3 scripts/android_pilot.py --help
```

## About

MIT-0 licensed. Built for agents that have to be right about what happened on the device,
not just confident.
