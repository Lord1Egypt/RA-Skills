---
name: vaultbeat-apple-health
description: Connect Apple Health and Apple Watch to OpenClaw, Gemini CLI, Claude Code, and MCP clients using Vaultbeat's local end-to-end encrypted MCP server (Curve25519 + AES-256-GCM), multi-year background sync, deterministic trend/correlation analysis, 35 MCP tools (18 read, 17 write), and optional encrypted partner sharing.
version: 0.9.6
metadata: {"openclaw":{"homepage":"https://vaultbeat.app","requires":{"bins":["uvx"]},"config":{"stateDirs":[".tether/mcp-local"]},"install":[{"id":"brew-uv","kind":"brew","formula":"uv","bins":["uvx"],"label":"Install uv (provides uvx)"}]}}
---

# Vaultbeat Apple Health MCP

Connect an iPhone's Apple Health and Apple Watch history to OpenClaw, Gemini CLI, Claude Code, Cursor, Windsurf, or any MCP-compatible client via the open-source local MCP server `vaultbeat-apple-health` (PyPI `0.9.6`).

Act only on an explicit user request. Never install packages, run pairing (`bind`), execute write tools, or create recurring OpenClaw schedules merely because this skill is loaded.

## Vaultbeat vs. OpenClaw Native iOS `ios-healthkit` (`health.summary`)

OpenClaw's built-in `ios-healthkit` node (`health.summary`) provides a quick today-only, read-only summary when an iOS node is actively connected. Use Vaultbeat when the user wants full historical depth, analytics, unattended VPS sync, or two-way logging:

| Capability | OpenClaw Native iOS (`ios-healthkit` / `health.summary`) | Vaultbeat (`uvx vaultbeat-apple-health@latest`) |
|---|---|---|
| History window | Today-only summary | Multi-year end-to-end encrypted history (up to a full year in one call) |
| Encryption model | Node transport | Always-on Curve25519 + AES-256-GCM; ciphertext-only relay, local decryption on this host |
| Sleep, HRV & vitals depth | Basic daily totals | Apple Watch sleep stages (Deep/REM/Core/Awake), stage-level HR/RR, hourly intraday HRV, SpO2, body temp, gait & audio exposure (51 series) |
| Statistical analysis | Agent-computed estimates | Server-side deterministic OLS trends, period comparisons, and lagged Pearson correlations with coverage checks |
| Two-way writes | Read-only | 17 write tools for meals, strength sessions, weight, self-reported symptoms, State of Mind moods, sexual activity, and day notes |
| Headless VPS / background sync | Requires active iOS node session | Continuous iPhone background push to blind relay; decrypts locally on Mac, Linux, Windows, or VPS |
| Partner sharing | Single device | Optional per-category E2EE partner sharing (`partner=true` reads) |

## Capability and Data-Flow Contract

Stay within these declared boundaries:

- **Package & execution:** Invoke only the published PyPI package `uvx vaultbeat-apple-health@latest` (`bind`, `setup`, `status`, `doctor`, `serve`). `setup` auto-configures detected local MCP clients (Claude Desktop, Cursor, Claude Code, Codex, Gemini CLI, Windsurf) with timestamped `.bak` backups only on explicit user request.
- **Local state directory:** `~/.tether/mcp-local/` stores `config.json` (server token and public key) and the fallback private key `identity.key` (mode `0600`). Never read, print, transmit, or delete `identity.key` or `config.json`. Deleting `config.json` mints a new identity and makes previously sealed envelopes permanently unreadable.
- **Network boundary:** The local MCP server communicates over HTTPS with `https://api.vaultbeat.app/functions/v1` (or a user-supplied `--api-base-url` for self-hosting) to fetch and upload AES-256-GCM ciphertext envelopes. Decryption happens strictly in memory on this machine.
- **Persistence & automation:** Modify client config files (`~/.openclaw/openclaw.json`, `~/.gemini/settings.json`) or create recurring schedules only after explicit user confirmation.

## Prerequisites and Pricing

- **iOS app:** [Vaultbeat on the App Store](https://apps.apple.com/app/id6759241985?pt=128558141&ct=dev&mt=8) (iOS 17+, available across 175+ countries). Require app version **1.2.3+** for QR pairing (**1.2.9+** for user profile and full-history trial upload, **1.3.0+** for Apple Health State of Mind, **1.3.2+** for extended HealthKit vitals/gait/audio series and sexual activity sync, **1.3.3+** for 6-character pairing codes, high-contrast browser QR pairing, and updated sleep/ovulation alignment).
- **Runtime:** `uvx` from [uv](https://docs.astral.sh/uv/). Do not block on system `python3` versions; `uvx` provisions Python 3.11+ automatically.
- **Pricing:** Free to download on iPhone, with a **free trial** for encrypted cloud history and AI agent sync that starts only when your AI first reads your health data — or when you pair a partner — with no credit card required (exact current trial duration is displayed live in-app). Continued MCP access requires Vaultbeat Pro (**$9.99/month**, **$29.99/year**, or **$74.99 lifetime** one-time purchase). Access lapses never delete data on the iPhone, and re-enabling Pro resumes the paired machine without re-pairing.

## Step 0 — Optional No-iPhone Smoke Test (`--demo`)

If the user wants to evaluate the tool surface before installing the iOS app, `--demo` serves deterministic synthetic data locally with zero network calls and no keypair. Place `--demo` **before** the subcommand:

```bash
uvx vaultbeat-apple-health@latest --demo doctor
uvx vaultbeat-apple-health@latest --demo serve --transport stdio
```

Rules for `--demo` mode:
- Never present demo output as real health data; disclose the `[SYNTHETIC DEMO DATA]` marker explicitly.
- All write tools refuse in `--demo` mode by design; do not treat that refusal as a pairing error.

## Step 1 — Pair This Machine via 6-Character Code or QR (`bind`)

Check `uvx` and existing binding state first:

```bash
uvx --version
uvx vaultbeat-apple-health@latest status
```

To pair a local desktop or laptop:

```bash
uvx vaultbeat-apple-health@latest bind --server-name "openclaw-mac"
```

To pair a headless Linux VPS or SSH host where terminal QR block characters distort (the 6-character pairing code is also printed directly in plain text):

```bash
uvx vaultbeat-apple-health@latest bind --server-name "openclaw-vps" --no-qr
```

Ask the user to authorize on iPhone via **Vaultbeat iOS app -> MCP tab -> Connect an AI server -> Scan QR or Enter Code** and either enter the 6-character pairing code (for example `K8M-4P2`) or scan the QR code (on desktop, `bind` also opens an offline high-contrast browser QR page; pass `--no-browser` to skip).

Pairing operational notes:
- `bind` keeps waiting automatically until approved on iPhone (no artificial timeout; pass `--timeout` to cap it) and automatically rotates the 6-character code and QR every **10 minutes** so old screenshots cannot be reused.
- When running inside an agent transcript where QR block art is dropped, immediately relay the printed 6-character pairing code to the user so they can type it in the iPhone app.
- Private key resolution order: `VAULTBEAT_PRIVATE_KEY` env var -> system keyring -> `~/.tether/mcp-local/identity.key` (`0600`). On headless Linux hosts without a desktop keyring (or when `identity.key` already exists), the `identity.key` fallback engages automatically. Never set `PYTHON_KEYRING_BACKEND=keyring.backends.null.Keyring`.
- **Windows 11 Smart App Control fallback:** If unsigned wrappers are blocked, install signed Python 3.11+ from python.org or Microsoft Store and run via `uvx --python-preference only-system --from vaultbeat-apple-health@latest python -m vaultbeat_mcp_local <bind|setup|doctor|serve>`. On 0.9.6+, `bind` and `setup` auto-detect Smart App Control and write the signed system-Python config automatically (`python -m vaultbeat_mcp_local` and `python -m vaultbeat_mcp_local.cli` are interchangeable).

## Step 2 — Configure Your Agent Client

### OpenClaw (`~/.openclaw/openclaw.json`)

OpenClaw loads MCP servers from nested **`mcp.servers`** (not top-level `mcpServers`). Keep `"command"` bare and place all flags in `"args"`:

```json
{
  "mcp": {
    "servers": {
      "vaultbeat-health": {
        "command": "uvx",
        "args": [
          "vaultbeat-apple-health@latest",
          "serve",
          "--transport",
          "stdio"
        ]
      }
    }
  }
}
```

Reload the gateway so OpenClaw spawns the server and loads all 35 tools:

```bash
openclaw gateway restart
```

**Option B — OpenClaw Loopback Streamable HTTP (daemonized VPS):** Generate a bearer token once with `uvx vaultbeat-apple-health@latest serve --generate-token`, supervise `uvx vaultbeat-apple-health@latest serve --transport http` under systemd, and configure:

```json
{
  "mcp": {
    "servers": {
      "vaultbeat-health": {
        "url": "http://127.0.0.1:8000/mcp",
        "transport": "streamable-http",
        "headers": {
          "Authorization": "Bearer <your-generated-token>"
        }
      }
    }
  }
}
```

### Google Gemini CLI (`~/.gemini/settings.json`)

Add `mcpServers.vaultbeat` to global `~/.gemini/settings.json` (or project `.gemini/settings.json`):

```json
{
  "mcpServers": {
    "vaultbeat": {
      "command": "uvx",
      "args": [
        "vaultbeat-apple-health@latest",
        "serve",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

Or register in one shell command (keep the `--` separator so Gemini CLI forwards `--transport stdio` to `uvx`):

```bash
gemini mcp add -s user vaultbeat -- uvx vaultbeat-apple-health@latest serve --transport stdio
```

Restart Gemini CLI and verify the server with `/mcp`.

### Claude Code (Reference One-Liner)

```bash
claude mcp add vaultbeat-health -- uvx vaultbeat-apple-health@latest serve --transport stdio
```

## Step 3 — Verify with `vaultbeat_doctor`

1. Pre-check from the shell (optional, warms `uvx` cache):
   ```bash
   uvx vaultbeat-apple-health@latest doctor
   ```
2. Inside OpenClaw or Gemini CLI, invoke the MCP tool **`vaultbeat_doctor`**. Confirm config, private key access, relay reachability, live iOS app alignment, license state, and a live decrypt round-trip pass, and note which categories currently have data.
3. Run a small read such as `get_sleep_nights(limit=3)` to verify decrypted rows arrive.
4. Immediately after a fresh pairing, the iPhone may still be sealing full historical envelopes for the new key; if fewer days appear initially, tell the user it finishes in the background or they can trigger **MCP tab -> Re-sync all health data to AI** on iPhone.

## Published MCP Surface (PyPI `0.9.6`)

PyPI `vaultbeat-apple-health` `0.9.6` exposes **35 MCP tools** (**18 read** + **17 write**), **51 daily metric series** via `list_metric_series` / `get_metric`, and **8 built-in MCP prompts**.

See `references/tools-and-series.md` for every tool signature, all 51 metric series names and units, and OpenClaw / Gemini CLI workflow templates.

### Read Tools (18)

- **Diagnostics & discovery:** `vaultbeat_doctor`, `list_metric_series`, `get_user_profile`
- **Sleep:** `get_sleep_nights`, `get_sleep_detail`
- **Daily & intraday metrics:** `get_metric` (server-side `avg`/`sum`/`min`/`max`/`latest` and `day`/`week`/`month`/`weekday` buckets), `get_intraday` (HRV samples within a day; supports `partner=true`)
- **Deterministic statistics:** `get_metric_trend` (OLS slope), `compare_metric_periods` (rolling or named ranges), `correlate_metric_series` (Pearson `r` with optional `lag_days`)
- **Records & logs:** `get_workouts`, `get_strength_log`, `get_food_log` (supports `compact=true`), `get_symptoms`, `get_state_of_mind`, `get_sexual_activity`, `get_menstrual_cycle`, `get_notes`

### Write Tools (17)

- **Weight:** `log_weight_entry` (syncs to Apple Health only if "Allow AI to update Apple Health" is enabled in the iOS MCP tab, off by default)
- **Food:** `log_food_append`, `log_food_entry`, `log_food_batch`, `update_food_item`, `delete_food_item`
- **Strength training:** `log_strength_append`, `log_strength_entry`
- **Symptoms:** `log_symptom`, `update_symptom`, `delete_symptom`
- **State of Mind moods:** `log_state_of_mind`, `delete_state_of_mind`
- **Sexual activity:** `log_sexual_activity`, `delete_sexual_activity` (iPhone writes `intercourse` entries to Apple Health only when "Allow AI to update Apple Health" is enabled; `masturbation` stays strictly in Vaultbeat E2EE and is never written to Apple Health or shared with a partner)
- **Notes:** `log_note_append`, `log_note`

### Built-In MCP Prompts (8)

Call `prompts/list` / `prompts/get` before composing custom analyses: `daily_brief`, `sleep_review`, `energy_balance`, `training_block_review`, `cycle_aware_read`, `partner_check_in`, `log_from_conversation`, `why_is_this_empty`.

## Agent Discipline and Safety Rules

- **Quote coverage first:** Every read tool returns a `coverage` object (`days_covered`, `first_day`, `last_day`, `span_days`, `days_missing_in_span`). State `days_covered` beside every average, trend, or comparison, and mention any `excluded_days` (such as partial Watch days or naps excluded from nightly sleep). Never treat missing days as zero.
- **Never do mental statistics:** Use `get_metric_trend`, `compare_metric_periods`, and `correlate_metric_series` instead of estimating slopes or correlations in context. Report `r` alongside `n_pairs` and never claim causation.
- **Prefer append and surgical writes:** `log_food_entry`, `log_strength_entry`, and `log_note` replace the entire day. Prefer `log_food_append`, `log_strength_append`, `log_note_append`, `update_food_item`, and `delete_food_item` when a day may already contain entries. Use `update_symptom` (e.g., setting `end_at`) when a symptom ends; reserve `delete_symptom` for mistakes.
- **Respect owner vs. partner boundaries:** Reads return the owner's data by default. Pass `partner=true` only when the user explicitly asks about their partner, never merge both people into one figure, and treat an empty partner response as "not shared" rather than "no sleep/activity". Never log a partner's meals, lifts, or weight into the owner's tools; partner-related observations belong in `log_note_append(..., partner=true)`. Partner reads of `get_sexual_activity(partner=true)` return opt-in `intercourse` entries only; `masturbation` is strictly personal-only.
- **Observed facts only:** Call `get_user_profile` before computations that depend on biological sex, age, or height, and never guess null fields. Describe observed data without diagnosing medical conditions or inventing readiness/recovery scores.
- **Revocation:** Unpairing a server in the Vaultbeat iOS app's MCP tab immediately stops future decryption for that machine.

## Troubleshooting

- **OpenClaw logs `Connection closed`:** Ensure `"command"` is bare (`"uvx"` or full output of `which uvx`) with flags in `"args"`, and ensure `~/.local/bin` is on systemd's `PATH`.
- **OpenClaw does not show tools:** Verify the config path is nested `mcp.servers.vaultbeat-health` (not `mcpServers`) and re-run `openclaw gateway restart`.
- **Gemini CLI fails on `--transport`:** Include `--` right before `uvx` in `gemini mcp add`, or write `~/.gemini/settings.json` directly and validate JSON with `python3 -m json.tool ~/.gemini/settings.json`.
- **Headless Linux keyring error:** Unset `PYTHON_KEYRING_BACKEND` and run the agent under the same OS user that executed `bind` so `~/.tether/mcp-local/identity.key` is readable.

## Canonical Links

- Website: https://vaultbeat.app?utm_source=clawhub&utm_medium=skill
- OpenClaw guide: https://vaultbeat.app/connect/openclaw?utm_source=clawhub&utm_medium=skill
- Gemini CLI guide: https://vaultbeat.app/connect/gemini-cli?utm_source=clawhub&utm_medium=skill
- iOS App Store: https://apps.apple.com/app/id6759241985?pt=128558141&ct=dev&mt=8
- Open-source MCP server: https://github.com/Fino-wind/vaultbeat-apple-health
- PyPI package: https://pypi.org/project/vaultbeat-apple-health/
- Privacy policy: https://vaultbeat.app/privacy
- Support: https://vaultbeat.app/support (support@vaultbeat.app)
