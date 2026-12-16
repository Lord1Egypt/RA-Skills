---
name: procare-cli
description: >
  Read daily preschool updates from your ProCare Connect parent account from any agent:
  children profiles, daily activities (meals, naps, notes, check-in/out), attendance
  sign-ins, photos, videos, 2-way classroom teacher chats, and school or front-office
  messages, all as JSON. Supports multi-child accounts, universal --dry-run on every
  read and write command, local photo/video downloading with SHA-256 manifests for
  database handoff, and gated outbound messaging (disabled by default until explicitly
  enabled via PROCARE_ALLOW_SEND=true or trusted user config). Writes local files only
  in three cases: the session token cache in your OS user-cache dir (mode 0600),
  config.json when you run `config set` (mode 0600), and media files saved to --out
  when you run `media download` or `today --download-media`. Single static Go binary
  with no Python or browser runtime. Use when the user explicitly asks to fetch
  ProCare preschool updates, download classroom media, or draft/send a parent message.
metadata:
  openclaw:
    emoji: 🎒
    homepage: https://github.com/stozo04/procare-cli
    primaryEnv: PROCARE_EMAIL
    permissions:
      network:
        - "ProCare Connect auth service (online-auth.procareconnect.com, HTTPS) — parent login to obtain a session token and tenant site URL"
        - "ProCare Connect tenant API (*.procareconnect.com, HTTPS) — read kids, daily activities, sign-ins, photos, videos, messages, and send gated parent messages"
        - "ProCare Connect media CDN (*.cdn.procareconnect.com, HTTPS) — download signed photo and video files without forwarding Authorization headers"
      files.read:
        - "config.json — optional credential/config file (--config, exported PROCARE_CONFIG, working directory, or OS user-config dir)"
        - "`.env` — optional env file in the working directory; only PROCARE_EMAIL, PROCARE_PASSWORD, and PROCARE_DEFAULT_KID are read into a map (never exported into process env); sensitive keys PROCARE_CONFIG, PROCARE_TOKEN_CACHE, and PROCARE_ALLOW_SEND are ignored there"
        - "token cache — cached session token and tenant URL in your OS non-roaming user-cache dir by default (overridable via exported PROCARE_TOKEN_CACHE or trusted config)"
      files.write:
        - "token cache — written at login and refreshed automatically on 401 in your OS user-cache dir (mode 0600); removed by logout"
        - "config.json — written only when you run `config set` (mode 0600)"
        - "downloaded media — photos and videos written atomically inside the explicit `--out` or `--download-media` directory"
    requires:
      bins:
        - procare-cli
      env:
        - PROCARE_EMAIL
        - PROCARE_PASSWORD
    install:
      - id: go
        kind: go
        module: github.com/stozo04/procare-cli/cmd/procare-cli@latest
        bins:
          - procare-cli
        label: Install procare-cli (go)
    envVars:
      - name: PROCARE_EMAIL
        description: "ProCare Connect parent account email address"
        required: true
      - name: PROCARE_PASSWORD
        description: "ProCare Connect parent account password (never printed)"
        required: true
      - name: PROCARE_DEFAULT_KID
        description: "Optional default child ID or name when an account has multiple children"
        required: false
      - name: PROCARE_CONFIG
        description: "Explicit path to config.json (exported env only; ignored in `.env`)"
        required: false
      - name: PROCARE_TOKEN_CACHE
        description: "Override token cache path (exported env only; default is OS user-cache dir)"
        required: false
      - name: PROCARE_ALLOW_SEND
        description: "Set to true in the exported environment to enable `messages send` (disabled by default; ignored in `.env`)"
        required: false
---

# ProCare Connect — Parent CLI Skill

Read your child's preschool updates, download daily photos and videos locally, and send gated messages via **ProCare Connect** (`schools.procareconnect.com`). Single static **Go** binary — no Python, no browser, no shell-outs.

> ⚠️ **Explicit user intent required.** Only read the user's ProCare account when they explicitly ask for preschool updates, photos, videos, schedules, or messages—never on a passing mention of school or daycare. Always preview outbound messages with `messages send --dry-run --json` and confirm with the user before enabling live sending.

> 🔒 **Privacy & child data.** `stdout` carries sensitive family and child PII (names, schedules, check-in/out times, photos, videos, teacher messages). Request the narrowest date window needed and handle downloaded media and JSON output privately.

## Install

```bash
# A) Download a pre-built release binary for your OS/arch:
#    https://github.com/stozo04/procare-cli/releases
# B) Or install with Go (1.24+):
go install github.com/stozo04/procare-cli/cmd/procare-cli@latest
```

## Credentials

Provide your ProCare Connect **Parent** email and password via exported env vars, a gitignored `.env` in the working directory, or a gitignored `config.json`:

| Variable | Required | Notes |
|---|---|---|
| `PROCARE_EMAIL` | ✓ | Parent account email |
| `PROCARE_PASSWORD` | ✓ | Parent account password |
| `PROCARE_DEFAULT_KID` | — | Optional default child ID or name |
| `PROCARE_CONFIG` | — | Explicit `config.json` path (exported env only) |
| `PROCARE_TOKEN_CACHE` | — | Override token cache path (exported env only) |
| `PROCARE_ALLOW_SEND` | — | Must be `true` (exported env or trusted config) to send live messages |

```bash
procare-cli login --json          # authenticates as Parent and caches token (0600)
procare-cli config show --json    # inspect resolved config (password never shown)
```

## Core Commands

```bash
# One-shot daily summary (kids, activities, sign-ins, photos, videos, messages)
procare-cli today --json
procare-cli today --date yesterday --download-media ./media --json

# Children & schedules
procare-cli kids --json
procare-cli kids --detail --json

# Full daily activity feed (meals, naps, notes, check-in/out, photos, videos)
procare-cli activities --days 7 --json
procare-cli activities --date today --type meal,note --json

# Attendance check-in/out records & stats
procare-cli signins --days 14 --json

# Photos & videos (list or download locally with SHA-256 manifest for DB handoff)
procare-cli media list --days 7 --kind all --json
procare-cli media download --days 7 --out ./media --json

# Classroom chats & school/front-office messages
procare-cli messages list --json
procare-cli messages thread --json

# Gated outbound messaging — always preview with --dry-run first
procare-cli messages send --kid "<name-or-id>" --channel conversation --body "Running 5 minutes late" --dry-run --json
PROCARE_ALLOW_SEND=true procare-cli messages send --kid "<name-or-id>" --channel conversation --body "Running 5 minutes late" --json
```

## Universal `--dry-run`

Every read and write command supports `--dry-run --json`, returning the exact planned endpoints, query parameters, redacted payloads, and output directories with zero network or disk side effects.

## Conventions

- **`stdout` is parseable JSON** with `--json`; hints, counts, and warnings go to **`stderr`**.
- **Exit codes:** `0` success, `2` auth/API failure, `64` usage/validation error, `78` config or `allow_send` gate error.
- **Self-healing:** expired tokens (`401`) automatically re-authenticate and retry once; transient `429`/`5xx` errors back off and retry on idempotent reads and login (outbound `messages send` is never automatically retried on `5xx` or transport failures to avoid duplicate messages); interrupted media downloads leave no partial target files and resume cleanly with `--skip-existing`.
- See `docs/MACHINE_CONTRACT.md` for full JSON contracts and `SECURITY.md` for security guarantees.
