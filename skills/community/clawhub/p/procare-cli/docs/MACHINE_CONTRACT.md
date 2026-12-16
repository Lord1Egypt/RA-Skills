# ProCare CLI Machine Contract

This repository ships `procare-cli`, a single static **Go** binary for reading ProCare Connect parent data, downloading classroom photos and videos locally, and sending gated parent messages.

## 1. Setup

Download a binary from [Releases](https://github.com/stozo04/procare-cli/releases) or install with Go (1.24+):

```bash
go install github.com/stozo04/procare-cli/cmd/procare-cli@latest
```

## 2. Configuration & Precedence

Resolution order (highest first): **CLI flags → exported environment variables → `.env` (allowlisted keys only) → `config.json` → defaults**.

- `config.json` discovery: `--config` → exported `PROCARE_CONFIG` → `./config.json` → `<user-config-dir>/procare-cli/config.json`.
- Trusted-only keys (`PROCARE_CONFIG`, `PROCARE_TOKEN_CACHE`, `PROCARE_ALLOW_SEND`, and JSON `token_cache_path` / `allow_send`) are ignored if supplied from an implicit working-directory `config.json` or `.env`, emitting a `stderr` warning.
- Token cache default: `<user-cache-dir>/procare-cli/token.json` (non-roaming, mode `0600`).

## 3. Agent Consent & Safety Rules

- Only invoke read commands when the user explicitly requests ProCare preschool updates, schedules, photos, videos, or messages.
- Before invoking `messages send`, always run `messages send --dry-run --json` and confirm the recipient channel, child, and message text with the user.
- Live `messages send` fails fast with exit `78` unless `allow_send` is explicitly enabled via exported `PROCARE_ALLOW_SEND=true` or trusted user config.
- **Retry semantics:** Idempotent reads (`GET`) and parent login (`POST /sessions`) automatically back off and retry on `429`/`5xx`/transport failures. Outbound `messages send` is **never** automatically retried on `5xx` or transport errors (preventing duplicate message delivery); it only re-authenticates once on `401` (where the server rejected the unauthenticated request). On a `5xx` or transport error during `messages send`, check `messages thread` before deciding whether to resend.

## 4. Universal `--dry-run` Contract

Every command accepts `--dry-run --json`, makes zero network requests and writes zero files, redacts secrets, and emits:

```json
{
  "dry_run": true,
  "command": "messages send",
  "gated": true,
  "allow_send_enabled": false,
  "requests": [
    {
      "method": "POST",
      "url": "https://api-school.procareconnect.com/api/web/parent/conversations",
      "payload": {
        "message": {
          "kid_id": "<resolved_kid_id>",
          "text": "Running 5 minutes late"
        }
      }
    }
  ],
  "notes": ["..."]
}
```

## 5. Command Surface & Exit Codes

| Command | Purpose | `--json` | `--dry-run` |
|---|---|---|---|
| `login` | Authenticate as Parent and cache session token | ✓ | ✓ |
| `logout` | Remove cached session token | ✓ | ✓ |
| `kids [--detail]` | List children, sign-in status, and schedules | ✓ | ✓ |
| `today [--date D] [--kid K] [--download-media DIR]` | One-shot daily summary bundle | ✓ | ✓ |
| `activities [--date D \| --days N \| --from/--to] [--kid K] [--type T] [--raw]` | Full daily activity feed | ✓ | ✓ |
| `signins [--date D \| --days N \| --from/--to] [--kid K]` | Attendance check-in/out logs & stats | ✓ | ✓ |
| `media list [--date D \| --days N] [--kid K] [--kind photo\|video\|all]` | List photos & videos with signed URLs | ✓ | ✓ |
| `media download --out DIR [--date D \| --days N] [--kid K] [--kind ...]` | Download media atomically; emit SHA-256 manifest JSON | ✓ | ✓ |
| `messages list [--kid K] [--channel all\|conversations\|school\|admin] [--unread]` | Classroom inbox + school/front-office messages | ✓ | ✓ |
| `messages thread [--kid K] [--page N] [--all-pages]` | Full 2-way classroom chat history | ✓ | ✓ |
| `messages send --body TEXT [--kid K] [--channel conversation\|admin] [--subject S]` | Gated outbound message (requires `allow_send`) | ✓ | ✓ |
| `config show \| path \| set <key> <value>` | Manage configuration | ✓ | ✓ |
| `version` | Build metadata | ✓ | ✓ |
| `completion <shell>` | Shell completions (`bash`, `zsh`, `fish`, `powershell`) | — | — |

### Exit Codes

- `0` — success
- `2` — authentication or ProCare API failure
- `64` — invalid arguments, date format, or ambiguous multi-child target
- `78` — missing credentials, config error, or `allow_send` gate disabled
- `1` — unexpected runtime/I/O error

### `media download --json` Manifest Shape

```json
[
  {
    "id": "uuid",
    "kid_id": "uuid",
    "kid_name": "Child Name",
    "kind": "photo",
    "date": "2026-12-15",
    "created_at": "2026-12-15T15:30:00Z",
    "caption": "Art time",
    "source_url": "https://mobile.cdn.procareconnect.com/...",
    "local_path": "/abs/path/to/2026-12-15/child_name_153000_uuid.jpg",
    "content_type": "image/jpeg",
    "bytes": 310792,
    "sha256": "...",
    "status": "downloaded"
  }
]
```

`status` is `"downloaded"`, `"skipped_existing"`, or `"planned"` (under `--dry-run`).
