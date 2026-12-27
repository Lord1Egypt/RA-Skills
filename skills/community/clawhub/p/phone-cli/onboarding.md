# phone-cli onboarding

Follow this walkthrough step by step when helping a user install `phone-cli`, connect a real iPhone or Android phone, and verify the first live screen read. Keep each step short and confirm one question at a time.

## Step 1: Check the CLI and local environment

Run both checks first:

```bash
phone --version
phone doctor
```

If `phone` is not installed yet, install it with npm and recheck:

```bash
npm install -g phone-cli
phone --version
phone doctor
```

You can also run commands without a global install by prefixing with `npx -y phone-cli`, or install macOS and Linux release archives from `https://github.com/lusor-ai/phone-cli/releases`.

If `phone doctor` reports a missing platform dependency or permission error, open `https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/install.md` and resolve it before continuing.

## Step 2: Choose one connection path

Ask the user which phone they want to connect first, then follow only that branch:

1. **iPhone (iOS 27+, no Xcode needed)** over USB, Wi-Fi, or Tailscale.
2. **Android phone or emulator** over USB, Wireless Debugging (Wi-Fi), or Emulator.
3. **Lusor Cloud Phone (`--cloud`)** with no local phone required.

### Path A: iPhone (iOS 27+, no Xcode needed)

Native zero-Xcode iOS 27+ control is built directly into the single `phone` binary with no separate driver install required (`PHONE_IOS_DRIVER_BIN` remains available as an optional override). It works on macOS, Linux, and Windows over USB, Wi-Fi, or Tailscale without Xcode or WebDriverAgent.

Walk the user through these steps:

1. Connect the iPhone over USB for first-time pairing (or confirm it is already paired on the same Wi-Fi network or Tailscale tailnet).
2. Unlock the iPhone and tap **Trust** on the "Trust This Computer?" prompt, then enter the passcode.
3. Enable Developer Mode on the iPhone if it is off: open **Settings**, **Privacy & Security**, **Developer Mode**, toggle it on, restart the iPhone, and confirm the prompt after reboot.
4. Run the iOS diagnostic check, which also checks automatic Developer Disk Image (DDI) status:

```bash
phone doctor ios
```

If `phone doctor ios` flags an issue (locked screen, Trust prompt, Developer Mode, DDI mount, or host service), check `https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/install.md` for the exact fix.

For an older iPhone (pre-iOS 27) or an iOS Simulator, `--wda-url <url>` works out of the box with WebDriverAgent over an isolated tunnel, `iproxy`, or iOS Simulator.

### Path B: Android (USB, Wireless Debugging over Wi-Fi, or Emulator)

Android local control works on macOS, Linux, and Windows with no Mac and no account.

Pick the user's preferred Android connection:

- **USB debugging:** On the phone, open **Settings**, **About phone**, tap **Build number** 7 times, then open **Settings**, **System**, **Developer options** and enable **USB debugging**. Plug in the phone, unlock it, and tap **Allow** on the RSA debugging prompt.
- **Wireless Debugging (Wi-Fi):** Ensure the computer and phone share the same Wi-Fi network. In **Developer options**, enable **Wireless debugging**, tap **Pair device with pairing code**, and run `adb pair <ip>:<pair-port>` with the displayed code. Then connect to the main port shown on the Wireless Debugging screen with `adb connect <ip>:<connect-port>`.
- **Android Emulator:** Start an emulator instance so it appears in `adb devices`.

Run the Android diagnostic check:

```bash
phone doctor android
```

If `adb` is missing, shows `unauthorized`, or hits a Wireless Debugging port mismatch, check `https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/install.md` for the exact fix.

### Path C: Lusor Cloud Phone (`--cloud`)

Lusor Cloud Phones run device commands on hosted Cloud iPhones and Cloud Androids without local hardware. In `--cloud` mode, `phone --cloud cdp` supports only `ws` with `--device <id>` (returning the Cloud CDP WebSocket URL), not `tabs`, `eval`, or `url`.

1. Have the user create or copy a workspace API key from `https://app.lusor.ai`.
2. Export the key in the current shell environment (do not print it back or commit it to a file):

```bash
export LUSOR_API_KEY="lusor_..."
```

3. Run the cloud diagnostic check:

```bash
phone doctor cloud
```

## Step 3: Verify one live screen

Confirm the device is visible and read one real accessibility tree snapshot:

```bash
# Local iPhone or Android
phone devices
phone snapshot

# Or for Lusor Cloud Phone
phone devices --cloud
phone snapshot --cloud
```

If more than one device is listed, pass `--device <id>` (or `-d <id>`). Confirm that `phone snapshot` returns a monotonic `seq` number and `e0..eN` element refs. Report the device platform, element count, and ready status to the user.

## Step 4: Optional MCP server setup

Once `phone snapshot` succeeds, ask the user if they also want `phone mcp` configured in their coding agent so `phone_*` tools appear natively alongside CLI commands.

- For local zero-account MCP, configure `phone` with command `phone` and args `["mcp"]`.
- For Lusor Cloud MCP, configure `phone` with command `phone` and args `["mcp", "--cloud"]` with `LUSOR_API_KEY` in the environment.
- Read `https://github.com/lusor-ai/phone-cli/blob/main/skills/phone/setup-prompt.md` for exact Claude Code, Codex, Cursor, OpenClaw, Hermes, and Pi setup commands and configs.
