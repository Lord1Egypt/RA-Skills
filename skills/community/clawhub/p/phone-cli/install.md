# phone-cli install and troubleshooting

This guide covers installing `phone-cli`, platform prerequisites on macOS, Linux, and Windows, and concrete fixes for `phone doctor` and runtime errors.

## Install phone-cli

Start with one of the working public install routes (Node.js 22 or newer for `npx` and `npm`, or direct macOS and Linux release archives from `https://github.com/lusor-ai/phone-cli/releases`):

```bash
# Run without a global install (public npm)
npx -y phone-cli --version

# Install globally with npm
npm install -g phone-cli
phone --version

# Install script for macOS and Linux (downloads verified GitHub Releases archives)
curl -fsSL https://raw.githubusercontent.com/lusor-ai/phone-cli/main/install.sh | sh
phone --version
```

Both `phone` and `phone-cli` invoke the same binary. You can also download the macOS (`aarch64-apple-darwin`, `x86_64-apple-darwin`) or Linux (`x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`) archive directly from `https://github.com/lusor-ai/phone-cli/releases`.

Current distribution caveats:

- **Homebrew tap:** `lusor-ai/tap/phone-cli` is private for now, so `brew install lusor-ai/tap/phone-cli` is not publicly available yet. Use `npx -y phone-cli`, `npm install -g phone-cli`, or the GitHub Releases archives above.
- **Windows:** Prebuilt Windows binaries are not yet included in the `v0.1.0` GitHub Release archives. Use macOS or Linux for prebuilt `v0.1.0` binaries, or build from source on Windows until Windows release archives ship.

Native zero-Xcode iOS 27+ control is built directly into the single `phone` binary with no separate driver install required (`PHONE_IOS_DRIVER_BIN` remains available as an optional override). For older iOS versions or Simulators, `--wda-url <url>` works out of the box with WebDriverAgent over an isolated tunnel, `iproxy`, or iOS Simulator.

Register the bundled agent skill for your client after installing:

```bash
phone skill install --agent <claude|codex|cursor|openclaw|hermes|pi> --scope user
```

When `--agent` is omitted, `phone skill install` writes to `.agents/skills/phone/SKILL.md` by default. Target a specific agent, scope, or custom client skill directory with `--agent <claude|codex|cursor|openclaw|hermes|pi>`, `--scope <user|project>`, and `--target <dir>`.

## Platform prerequisites

### macOS (Apple Silicon and Intel)

- **Runtime:** Node.js 22 or newer (for npm/npx).
- **iPhone (iOS 27+):** Zero Xcode required. Native iOS 27+ control is built directly into the single `phone` binary (with optional `PHONE_IOS_DRIVER_BIN` override) and works over USB, Wi-Fi, or Tailscale using the native iOS 27 accessibility tree and HID input. `--wda-url <url>` works out of the box for older iOS versions or Simulators over an isolated tunnel, `iproxy`, or iOS Simulator.
- **Android:** Install `adb` via Homebrew:

```bash
brew install --cask android-platform-tools
adb version
```

### Linux

- **Runtime:** Node.js 22 or newer (for npm/npx).
- **iPhone (iOS 27+):** Native iOS 27+ control is built directly into the single `phone` binary (with optional `PHONE_IOS_DRIVER_BIN` override). Install and start `usbmuxd` for USB discovery and initial pairing. Wi-Fi and Tailscale connections work over standard network access once paired.

```bash
# Debian or Ubuntu
sudo apt update && sudo apt install -y usbmuxd
sudo systemctl enable --now usbmuxd
```

- **Android:** Install `adb` and add `udev` rules so your user can access USB devices without `sudo`:

```bash
# Debian or Ubuntu
sudo apt update && sudo apt install -y android-tools-adb android-sdk-platform-tools-common
sudo usermod -aG plugdev "$USER"
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Log out and back in if you just added your user to `plugdev`, then reconnect the USB cable.

### Windows

Prebuilt Windows binaries are not yet included in the `v0.1.0` GitHub Release archives; the prerequisites below apply when building from source or once Windows release archives ship.

- **Runtime:** Node.js 22 or newer (for npm/npx once Windows release archives ship).
- **iPhone (iOS 27+):** Native iOS 27+ control is built directly into the single `phone` binary (with optional `PHONE_IOS_DRIVER_BIN` override). Install **Apple Devices** from the Microsoft Store (or Apple Mobile Device Support via iTunes for Windows) so Windows runs the Apple Mobile Device Service for USB discovery. Wi-Fi and Tailscale connections work over standard network access once paired.
- **Android:** Install Android Platform Tools and add `platform-tools` to your `PATH`:

```powershell
winget install Google.PlatformTools
adb version
```

If your Android phone is not recognized over USB on Windows, install your device manufacturer's USB driver and switch the phone's USB mode to File Transfer (MTP).

## Fixing phone doctor and runtime failures

Run `phone doctor`, `phone doctor ios`, `phone doctor android`, or `phone doctor cloud` to pinpoint the failing check, then apply the matching fix below.

### Screen is locked

**Symptom:** `phone doctor` or `phone snapshot` reports a locked device or returns only lock screen elements.

**Fix:** Unlock the phone with its passcode or biometrics, keep the screen awake during initial setup, and rerun `phone doctor`.

### iPhone Trust prompt not accepted

**Symptom:** `phone doctor ios` reports the device is untrusted or cannot open a pairing session.

**Fix:**

1. Unlock the iPhone while connected over USB.
2. Tap **Trust** on the "Trust This Computer?" dialog and enter the iPhone passcode.
3. If no dialog appears, unplug and replug the cable, or open **Settings**, **General**, **Transfer or Reset iPhone**, **Reset**, **Reset Location & Privacy**, then reconnect.
4. Rerun `phone doctor ios`.

### iPhone Developer Mode is off

**Symptom:** `phone doctor ios` reports Developer Mode is disabled.

**Fix:**

1. On the iPhone, open **Settings**, **Privacy & Security**, **Developer Mode**.
2. Turn **Developer Mode** on and tap **Restart**.
3. After reboot, unlock the iPhone, tap **Turn On** on the confirmation prompt, and enter your passcode.
4. Rerun `phone doctor ios`.

### iPhone Developer Disk Image (DDI) mount failure

**Symptom:** `phone doctor ios` fails while mounting or verifying the Developer Disk Image.

**Fix:**

1. Keep the iPhone unlocked and ensure your computer has internet access on the first run so `phone doctor ios` can fetch the matching DDI for your iOS build.
2. Unplug the USB cable, wait 3 seconds, and plug it back in.
3. On Linux, restart `usbmuxd` (`sudo systemctl restart usbmuxd`). On Windows, restart **Apple Mobile Device Service** in Services.
4. Rerun `phone doctor ios`.

### WebDriverAgent, older iPhone, or iOS Simulator connection

**Symptom:** The iPhone runs an iOS version older than iOS 27, or you are targeting an iOS Simulator.

**Fix:** `--wda-url <url>` works out of the box with WebDriverAgent over an isolated tunnel, `iproxy`, or iOS Simulator:

```bash
phone devices --wda-url http://127.0.0.1:8100
phone snapshot --wda-url http://127.0.0.1:8100
```

### Android device shows unauthorized

**Symptom:** `phone doctor android` or `adb devices` lists the phone as `unauthorized`.

**Fix:**

1. Unlock the Android phone and look for the "Allow USB debugging?" dialog.
2. Check **Always allow from this computer** and tap **Allow**.
3. If the dialog does not appear, open **Developer options**, tap **Revoke USB debugging authorizations**, then run:

```bash
adb kill-server
adb start-server
```

4. Reconnect the cable, accept the prompt, and rerun `phone doctor android`.

### Android Wireless Debugging port mismatch

**Symptom:** `adb connect` fails with "Connection refused" or times out over Wi-Fi.

**Fix:** Android Wireless Debugging uses two different ports:

1. The **pairing port** appears only inside **Pair device with pairing code**. Use it once with `adb pair <ip>:<pair-port>`.
2. The **connection port** appears on the main **Wireless debugging** screen under **IP address & Port**. Use it with `adb connect <ip>:<connect-port>`.

Confirm both devices are on the same Wi-Fi network without client isolation, pair first if the computer is new, then run `adb connect <ip>:<connect-port>` and `phone doctor android`.

### Missing or rejected LUSOR_API_KEY (`--cloud`)

**Symptom:** `phone doctor cloud` or any `--cloud` command fails with missing credentials or `401 Unauthorized`.

**Fix:**

1. Sign in at `https://app.lusor.ai` and generate or copy a workspace API key.
2. Export it in your shell before running `phone` or starting your coding agent:

```bash
export LUSOR_API_KEY="lusor_..."
phone doctor cloud
```

Never hardcode the API key in tracked project files. In `--cloud` mode, `phone --cloud cdp` supports only `ws` with `--device <id>` (returning the Cloud CDP WebSocket URL), not `tabs`, `eval`, or `url`.

### StaleRefError (`stale_ref`) during actions

**Symptom:** `phone tap` or `phone type` fails with `StaleRefError` (CLI JSON error code `stale_ref`).

**Fix:** The UI changed after your last snapshot, or `--seq` is behind the active snapshot. Run `phone snapshot`, read the new `seq` and `e0..eN` refs, and retry only the failed action. Do not replay actions that already succeeded.

### Multiple devices or session collisions

**Symptom:** Commands target the wrong phone or two parallel workflows overwrite each other's snapshot sequence.

**Fix:** Pass `--device <id>` (or `-d <id>`) and `--platform <ios|android>` to pin the phone, and pass `--session <name>` (alias `--id <name>`) to store separate snapshot state under `~/.phone-cli/sessions/`.
