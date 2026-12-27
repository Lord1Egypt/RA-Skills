> **Package layout.** In this skill package the CLI lives in `scripts/`.
> Wherever the text below says `python android_pilot.py`, run
> `python scripts/android_pilot.py` from the package root instead.
> Tests: `python3 scripts/test_android_pilot.py`.

# android-pilot

**Drive any Android app from the command line — or from an AI coding agent — over free `adb`.**
No vendor SDK, no paid API, no per-step model billing. Your shell (or Claude Code /
Cursor / Codex) is the brain; android-pilot is the hands.

## Why it exists

Most phone-automation scripts hardcode `tap 540 1900`. They break the instant the
resolution, density, or layout changes — and a single reboot can reset a display
override from 1080p to 1440p and move *every* button. android-pilot never hardcodes:
every selector-based action (`--text`, `--desc`, `--id`, `--cls`) reads the **live UI
tree** from `uiautomator dump`, parses it with a real XML parser, and resolves the
target's current bounds before tapping — so scripts keep working across reboots, devices,
and minor UI updates. Raw `tap --xy X Y` is an explicit opt-in fallback for canvases,
WebViews and games; it sends the coordinates you give (off-screen points are refused)
and carries no such layout-resilience guarantee.

## Features

- **Dynamic locators** — tap/find by `text`, `content-desc`, `resource-id`, or `class`,
  with `--exact` and `--index`. No coordinate math in your scripts.
- **Unicode / Korean typing** — via ADBKeyboard (base64 broadcast); ASCII works with no
  keyboard install.
- **Read the screen** — dump all visible text + content-desc labels in reading order.
- **Screenshots** — binary-safe, PNG-magic-verified.
- **`wait --text`** — block until text appears, with a respected timeout.
- **Fails loudly** — no blind taps; adb errors, offline/unauthorized devices, missing
  activities and empty dumps all surface with a clear message and a non-zero exit code.
- **Cross-platform** — Windows, macOS, Linux. Finds `adb` on PATH or via `ANDROID_HOME`.

## Install

```bash
# 1. Android platform-tools (adb) on PATH or ANDROID_HOME set
# 2. Python 3.9+
# 3. (optional) ADBKeyboard for Unicode input:
python android_pilot.py keyboard install ADBKeyboard.apk   # from github.com/senzhk/ADBKeyBoard (MIT)
python android_pilot.py keyboard on
```

Enable **USB debugging** on the device and authorize the computer
(`adb devices` must show `device`).

## Security & Safety Notice

Read this before you install ADBKeyboard or authorize a computer for USB debugging.
The tool is designed for automation and QA against a device you control — it is not a
hardened production tool, and it can be pointed at any screen the device shows.

- **Use a dedicated test/development device, not a daily phone.** For Unicode typing
  the tool switches the device's default keyboard to ADBKeyboard, an IME that handles
  everything typed on the device while it is active. An authorized USB-debugging host
  also has powerful access to the phone (UI tree, taps, keystrokes, screenshots). Run
  this on a test device and a host computer you trust, and turn both off when done
  (see the cleanup steps below).
- **Unicode typing travels as an Android broadcast.** For Korean, emoji and other
  non-ASCII text, `type` sends each chunk as
  `adb shell am broadcast -a ADB_INPUT_B64 --es msg <base64>`. On Android any app with
  a matching broadcast receiver may be able to observe that broadcast; base64 is
  transport encoding, not encryption. The `--ascii` path uses
  `adb shell input text` instead and is likewise visible to the device's input system.
- **Never type secrets.** No passwords, PINs, pattern locks, one-time codes, card
  numbers, or bank/payment details. The CLI has no secret detection or masking and
  cannot protect what you type on the device, and `--verify` cannot read password
  fields (the UI tree returns masked text). The Safety rules in `SKILL.md` require
  stopping and handing the phone back when a task reaches such a screen. If a test
  account is needed, give it a throwaway credential.
- **ADBKeyboard is a third-party APK.** Install `ADBKeyboard.apk` only from its
  upstream project, https://github.com/senzhk/ADBKeyBoard (MIT). Review or build the
  APK from source and verify its hash before installing. This CLI does not download
  anything; `keyboard install` just runs `adb install -r <the file you pass>`.
- **Restore the original keyboard afterwards.** `keyboard off` is the restore command:
  it sends `adb shell ime reset` and prints `IME reset to device default`.

  ```bash
  python scripts/android_pilot.py keyboard off   # -> "IME reset to device default"
  # equivalent raw adb:      adb shell ime reset
  # check the current IME:   adb shell settings get secure default_input_method
  ```

  If the device had a specific third-party keyboard as its default that `ime reset`
  does not pick back up, choose it in Android Settings → System → Languages & input →
  On-screen keyboard, or set it by IME id yourself, e.g.
  `adb shell ime set <ime-id>` (the CLI uses the same `ime enable` / `ime set` commands
  with `com.android.adbkeyboard/.AdbIME` to switch ADBKeyboard on). To see the
  installed keyboards, use Android Settings → System → Languages & input.
- **Turn debugging back off after testing.** In Developer options, revoke USB
  debugging authorizations or disable USB debugging; uninstall ADBKeyboard from
  Android Settings → Apps if you no longer need it.

## Example

```bash
python android_pilot.py launch com.example.chat
python android_pilot.py type --into --clear --verify "Hello 👋 (Unicode works)"
python android_pilot.py tap --desc "Send"
python android_pilot.py wait --text "Delivered" --timeout 60
python android_pilot.py read
python android_pilot.py screenshot result.png
```

## Environment overrides

| Variable | Purpose |
|---|---|
| `ANDROID_SERIAL` / `--serial` | Pick one device when several are attached |
| `ANDROID_PILOT_ADB` | Explicit path to the `adb` binary |
| `ANDROID_PILOT_IME` | IME component id if not the default ADBKeyboard |

## Limits

- Sees only what `uiautomator` exposes. Some Jetpack Compose, WebView, game, or
  `FLAG_SECURE` screens report few/no nodes — fall back to `tap --xy` + `screenshot`.
- `--ascii` refuses shell metacharacters (injection-safe); use ADBKeyboard for those.
- Automating a third-party app may violate that app's Terms of Service. Use it on your
  own accounts and content.

## License

MIT-0 — see [LICENSE](./LICENSE).
