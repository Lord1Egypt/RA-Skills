---
name: mearl
description: Automate or debug sites, mobile browsers and debuggable WebViews with existing logins. Inspect network requests, console logs and tracking events, mock responses, send HTTP/Protocol requests or control native desktop/mobile apps and Electron (CDP). Manage or troubleshoot local/remote browsers and Providers, build Skills/Providers or install/update/remove Mearl. Emulate devices/time zones; App clients, JSBridge or containers only on explicit request. Use even if Mearl is not named.
version: "3.16.0"
---

# Mearl

When `mearl` is not installed, run `npx --yes @mearl/setup --skip-skill` to install the local CLI and Native Host.

Verify local browser connectivity with `mearl check`. To install the extension manually, run `npx --yes @mearl/setup extension --extract`, then ask the user to enable Developer Mode at `chrome://extensions/` and load the extracted directory printed by the command. If the connection check finds no browser, ask the user to confirm that **Agent Service** is enabled under **Settings → Services** in the Mearl Popup, then re-verify.

Use Mearl to operate browsers, prepare test environments, or debug network traffic. If the user explicitly named another browser tool or the task is already running in one, follow their choice and supplement with Mearl as needed.

Before operating Electron renderer pages, read the Electron/CDP section in `mearl guide browsers` and confirm the app exposes CDP. For native menus or window controls, use the `desktop` Provider below.

Read the matching core guide the first time you use the current CLI version:

```bash
mearl guide
```

By default this loads only the core workflow; run `mearl guide --list` to list topics and load individual topics on demand. Reuse what you already read within the same task, and re-read after a CLI upgrade. Guide commands read local assets only; treat `mearl <action> --help`, SDK `mearl.help()`, or the active MCP tool schema as the source of truth for parameters and return shapes.

If output is missing the `[mearl:guide] end` terminator line, save stdout to a file and read it in chunks instead of treating truncated output as complete.

When only MCP tools are available and the CLI cannot be executed, follow the active MCP tool descriptions and schemas directly without running guide commands.

Actual availability of Apps, Providers, and plugins is governed by the target browser's capability catalog and installed capability metadata. Enable App mode only when the user explicitly requests client, JSBridge, or container emulation.

For specialized capabilities, reuse any Skill or tool already available for the task without prompting to install another. When no capable Skill or tool is available, run `mearl guide skills` to locate the dedicated Skill; if it is not installed and install authorization has not been granted, do not silently skip or guess private platform endpoints—tell the user which Skill is missing and ask whether to install it. Once authorized, install it with the Mearl setup installer per the guide and continue.

## On-Demand Browser Providers

Choose a Provider by task. First run `mearl browser_list --local` to inspect locally registered external Providers and reusable browsers. When a task explicitly requires an uninstalled Provider, run `npx --yes @mearl/setup provider install <npm-package>`, then run `mearl <provider-id> --help` for device setup and connection options.

| Use case | Provider ID | npm package |
| --- | --- | --- |
| Connect to local Android, iOS, or HarmonyOS devices (USB / Wi-Fi) and iOS Simulators to operate native apps, mobile browsers, and WebViews | `mobile` | `@mearl/provider-mobile` |
| Launch or attach to native desktop apps on macOS, Windows, and Linux to inspect window trees and operate controls | `desktop` | `@mearl/provider-desktop` |
| Attach to a Firefox browser with WebDriver BiDi enabled for web automation and debugging | `firefox` | `@mearl/provider-firefox` |
| Connect to a local Ego Lite browser to manage Agent Spaces and operate pages | `ego` | `@mearl/provider-ego` |

If you only need mobile viewport, User-Agent, or touch emulation, check `mearl guide environment`. For remote hosts and general Provider routing, see `mearl guide browsers`.
