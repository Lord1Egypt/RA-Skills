# Plex Media Server Manager

An OpenClaw skill for managing Plex Media Server via its HTTP API, with optional Nvidia Shield device management via ADB.

## Features

- **Server discovery** — auto-find all Plex servers on your account, no manual IP needed
- **Rich media search** — search your library with full metadata: resolution, codec, bitrate, audio languages, subtitles, genres, ratings
- **Active session monitoring** — see who's watching what, with progress and device info
- **Library management** — list libraries, trigger scans for new content
- **Health checks** — Plex server status + active sessions
- **Optional ADB** — if your Plex server runs on an Nvidia Shield, manage the device too (reboot, restart Plex, system health)

## Quick Start

### 1. Get your Plex token

You need your Plex authentication token. Here's how to find it:

**Method A — From any media item (easiest):**
1. Open [Plex Web](https://app.plex.tv) in your browser
2. Navigate to any movie or TV episode in your library
3. Click the **"⋯"** (three dots) menu on the media item
4. Select **"Get Info"** → **"View XML"**
5. Look at the URL in your browser's address bar — find `X-Plex-Token=`
6. Copy everything after `X-Plex-Token=` until the next `&` or end of URL

**Method B — From browser developer tools:**
1. Open [Plex Web](https://app.plex.tv) and sign in
2. Press `F12` to open Developer Tools
3. Go to **Application** tab → **Local Storage** → `https://app.plex.tv`
4. Find the key `plexToken` (or search for `myPlexAccessToken`)
5. Copy its value

**Method C — From a Plex XML response:**
1. Visit `https://app.plex.tv/desktop` in your browser
2. Open Developer Tools → **Network** tab
3. Refresh the page and look for any request to `plex.tv`
4. Check the request headers or query parameters for `X-Plex-Token`

> ⚠️ **Important:** Your Plex token grants full access to your account and all servers. Treat it like a password: never paste it into a chat with the agent, and never put it on a command line (shell history and process lists can expose it). The skill stores it in `~/.openclaw/shield/config.json` with `chmod 600` permissions and sends it only in the `X-Plex-Token` header, never in a URL.

### 2. Make the token available

The token is never passed as an argument. The CLI takes it from, in this order:

1. the `PLEX_TOKEN` environment variable;
2. stdin, if you add `--token-stdin` (for automation and password managers);
3. a hidden prompt, when you run the command yourself in a terminal.

With none of these (for example, the agent runs it without `PLEX_TOKEN`), it stops with exit code 2.

**In OpenClaw (recommended):** set `PLEX_TOKEN` in the skill's config, where it is declared as a secret, or keep it in the gateway environment file and reference it as `"${PLEX_TOKEN}"`.

**For one terminal session**, without the token ending up in your shell history:

```bash
# Linux / macOS
read -rs PLEX_TOKEN && export PLEX_TOKEN
```

```powershell
# Windows (PowerShell 7)
$env:PLEX_TOKEN = Read-Host -MaskInput 'Plex token'
```

Or skip the variable and let `setup` prompt for it in step 4.

### 3. Discover your servers

```bash
node scripts/shield-cli.js discover
```

This lists all Plex Media Servers associated with your account, showing:
- Server name, product, version, platform
- Local and remote connection URLs
- Server index (for multi-server setups)

### 4. Configure

```bash
# Single server — auto-discovers and configures
node scripts/shield-cli.js setup

# Multiple servers — pick by index
node scripts/shield-cli.js setup --server 0   # first server
node scripts/shield-cli.js setup --server 1   # second server
```

From a password manager, pipe the token in instead of typing it (Bitwarden CLI shown; the item name is an example). The same line works in bash and PowerShell 7:

```bash
bw get password "Plex token" | node scripts/shield-cli.js setup --token-stdin
```

That's it! No username, no password — the token is the universal key for all Plex API calls.

`setup` stores the chosen server's HTTPS address (`https://…plex.direct:32400`). If the server
offers only plain HTTP, it stops and explains; `--allow-http` accepts plain HTTP, but the token then
travels unencrypted on your network, so turn on "Secure connections" in Plex instead when you can.
`setup` configures ADB only when you pass `--shield-ip`.

> **Upgrading to 1.2.0:** existing `config.json` files keep working. Re-running `setup` now picks
> HTTPS and sets `shield_ip` only from `--shield-ip` (a target stored by an older setup is cleared):
> add `--shield-ip` if you use the Shield commands, and `--allow-http` if your server has no HTTPS
> connection.

> **Upgrading from 1.0.x:** the token can no longer be passed as an argument (`discover <token>`, `setup <token> ...`, `configure <ip> <token>`). Existing `config.json` files keep working unchanged; only re-running setup uses the new syntax above.

## Usage

### Search Media

```bash
node scripts/shield-cli.js search "Indiana Jones" | node scripts/shield-cli.js format
```

Output includes:
- 🎞️ Type and library
- ⏱️ Duration · 🏷️ Genres · 🏢 Studio · 🎬 Content rating
- ⭐ Rating · 👁️ View count
- 📺 Video quality (resolution, codec, bitrate, container, file size)
- 🔊 Audio tracks (codec, channels, language)
- 💬 Subtitles (codec, language)
- 📝 Plot summary

### Active Sessions

```bash
node scripts/shield-cli.js sessions
```

Shows who's currently streaming, what they're watching, progress, device, and transcoding status.

### Library Management

```bash
# List all libraries
node scripts/shield-cli.js libraries

# Scan a library for new content
node scripts/shield-cli.js scan 1
```

### Health Check

```bash
node scripts/shield-cli.js health
```

Reports Plex server status, version, and active sessions. Only if `shield_ip` is configured does it also connect over ADB and run read-only shell diagnostics on the Shield (uptime, memory, disk, the Plex process, battery); without it, `health` runs no `adb` at all. For a check that never touches the Shield, use `plex-status`.

### Recently Added

```bash
node scripts/shield-cli.js recently-added
```

### Check for Plex Updates

```bash
node scripts/shield-cli.js updater-status
```

## Optional: Nvidia Shield ADB Setup

If your Plex server runs on an Nvidia Shield TV, you can enable device management features (reboot, restart Plex, system health).

### Prerequisites

1. **Enable Developer Options** on your Shield:
   - Go to **Settings** → **Device Preferences** → **About**
   - Click **Build** 7 times until "You are now a developer!" appears

2. **Enable USB Debugging**:
   - Go to **Settings** → **Device Preferences** → **Developer options**
   - Enable **USB debugging**
   - Enable **Debugging over network** (note the IP and port shown, usually `5555`)

3. **Authorize the connection** (one-time):
   ```bash
   adb connect 192.168.70.2:5555
   ```
   A dialog will appear on your Shield TV — check **"Always allow from this computer"** and click **OK**.

> **What this grants.** Network debugging gives full shell access to the Shield to any computer
> it has authorized: install and remove apps, read app data, reboot. "Always allow" stores this
> computer's ADB key on the Shield, so the access stays until you revoke it, and anyone who gets
> that key (`~/.android/adbkey`) gets the same access. Enable it only on a trusted home network,
> keep the ADB port off the internet, and when you stop using the ADB commands, turn off
> **Debugging over network** and use **Revoke USB debugging authorizations** in Developer options.
> The skill only runs the four ADB commands listed below, and only when you ask for them.

### Configure with ADB

```bash
node scripts/shield-cli.js setup --server 0 --shield-ip 192.168.70.2
```

`--shield-ip` is your Shield's IP address. The ADB port defaults to `5555`. The `adb` processes never receive the Plex token: it is removed from their environment.

### ADB Commands

| Command | Description |
|---------|-------------|
| `connect` | Connect ADB to the Shield |
| `adb-health` | Device health: uptime, memory, disk, battery |
| `reboot` | Reboot the Shield |
| `restart-plex` | Force stop and restart the Plex app |

> 💡 **Tip:** Use a DHCP reservation on your router to give your Shield a fixed IP address. Otherwise the IP may change and ADB will stop working.

## Configuration

All settings are stored in `~/.openclaw/shield/config.json`:

```json
{
  "shield_ip": "192.168.70.2",
  "adb_port": 5555,
  "plex_token": "your-token-here",
  "plex_url": "http://192.168.70.2:32400"
}
```

The file is created with `chmod 600` (owner read/write only). `setup` and `configure` store the token they used in `plex_token`, whatever its source (`PLEX_TOKEN`, the prompt or stdin). At runtime, a set `PLEX_TOKEN` takes precedence over `plex_token` and does not update the file.

## Requirements

- **Node.js** ≥ 18 (uses the built-in `fetch`; `curl` is no longer needed)
- **ADB** (optional, only for Shield device management) — install via `apt install adb` or Android SDK Platform Tools

## How It Works

### Server Discovery

The skill calls `https://plex.tv/api/resources` with your token in the `X-Plex-Token` header. Plex returns an XML document listing every device and server on your account, including local IP addresses and ports. The skill parses this to find your Plex Media Server automatically — no manual IP entry needed.

### Media Search

Search uses three Plex API calls per local result:
1. `/search?query=` — basic search with title, year, type, summary
2. `/library/metadata/<id>` (JSON) — quality metadata: resolution, codec, bitrate, container, file size, duration, studio, rating, genres
3. `/library/metadata/<id>` (XML) — stream-level details: audio language, subtitle language, codec per track

The `format` command renders this into human-readable text with emoji, suitable for any chat platform (Discord, WhatsApp, Telegram, etc.). Labels are Italian by default; use `format --lang en` or set `PLEX_FORMAT_LANG=en` for English.

### Code Layout

`scripts/shield-cli.js` is the entry point and the only file you run. It checks the config and the
token, then hands each command to a small module under `scripts/lib/`:

- `lib/config.js` (config file and token lookup), `lib/validate.js` (host, port, URL and token
  checks), `lib/args.js` (flags and token input for `discover`/`setup`/`configure`)
- `lib/plex-http.js` (requests to plex.tv and your server, token in a header only),
  `lib/adb.js` (adb helpers), `lib/output.js` (redaction of everything printed), `lib/usage.js`
- `lib/cmd-setup.js`, `lib/cmd-plex.js`, `lib/cmd-search.js`, `lib/cmd-adb.js` (the commands)

`scripts/plex-resources.js` parses the plex.tv device list, `scripts/plex-format.js` renders
`format` output and `scripts/secret-input.js` reads the token. Only Node.js built-ins are used.

## Troubleshooting

**"No Plex servers found"**
- Verify your token is correct (try Method A above)
- Make sure your server is online and claimed to your Plex account

**"Could not determine local IP"**
- Your server might be remote (not on the same network). Use `configure` for manual setup:
  ```bash
  node scripts/shield-cli.js configure --shield-ip SERVER_IP --plex-url http://SERVER_IP:32400
  ```
  The token comes from `PLEX_TOKEN`, a hidden prompt or `--token-stdin`, as in step 2.

**"Positional arguments are no longer accepted"**
- You used the pre-1.1.0 syntax with the token as an argument. Use the flags shown above; the token is never an argument.

**ADB connection fails**
- Make sure USB debugging and network debugging are enabled on the Shield
- Verify the Shield's IP hasn't changed (use DHCP reservation)
- Re-authorize: `adb disconnect && adb connect 192.168.x.x:5555`

**Search returns no results**
- Verify the Plex server is running and reachable
- Check that your libraries are properly configured in Plex

## License

MIT
