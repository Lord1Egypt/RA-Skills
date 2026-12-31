# AgentBox Configuration Recipes

Reference presets for `~/.agentbox/config.toml` based on host RAM and notification preferences.

## 1. Memory Guard Presets by Host RAM

### 1–2 GB RAM (Raspberry Pi 3/4 2GB, Phicomm N1, $5 Micro VPS)
```toml
[memory_guard]
standby_min_mb = 450
standby_keep_mb = 220
standby_after_turn_sec = 1200
standby_oom_score_adj = 850
```
- Keep at most 1–2 concurrent active agent windows.
- Always wrap `ffmpeg`, Playwright/Chromium, LibreOffice, or builds with `heavy`.

### 4 GB RAM (Raspberry Pi 4/5 4GB, Standard VPS)
```toml
[memory_guard]
standby_min_mb = 800
standby_keep_mb = 400
standby_after_turn_sec = 1800
standby_oom_score_adj = 800
```

### 8 GB+ RAM (Mini PC, Dedicated Homelab Server)
```toml
[memory_guard]
standby_min_mb = 1500
standby_keep_mb = 700
standby_after_turn_sec = 3600
standby_oom_score_adj = 700
```

---

## 2. Pluggable Notification Hooks (`[notify]`)

AgentBox sets these environment variables when invoking `hook_cmd`:
- `AGENTBOX_EVENT` (`turn_complete`, `until`, `fail`, `change`, `timeout`, `lost`)
- `AGENTBOX_TITLE`
- `AGENTBOX_MESSAGE`
- `AGENTBOX_WINDOW`

Store tokens in a `chmod 600` file (for example `~/.agentbox/notify.env`) loaded by your service environment rather than hardcoding them in `config.toml`.

### Telegram Bot Webhook
```toml
[notify]
hook_cmd = '''curl -sS -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
  -d "chat_id=${TELEGRAM_CHAT_ID}" \
  --data-urlencode "text=${AGENTBOX_MESSAGE}" >/dev/null'''
```

### Slack / Feishu / Generic JSON Webhook (Python stdlib)
```toml
[notify]
hook_cmd = '''python3 -c '
import json, os, urllib.request
payload = {"msg_type": "text", "text": os.environ["AGENTBOX_MESSAGE"], "content": {"text": os.environ["AGENTBOX_MESSAGE"]}}
req = urllib.request.Request(
    os.environ["AGENTBOX_WEBHOOK_URL"],
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
)
urllib.request.urlopen(req, timeout=15)
' '''
```

### `cc-connect` IM Bridge (WeChat / Telegram / Slack)
```toml
[notify]
hook_cmd = 'cc-connect send -p box -s "${CC_SESSION_KEY}" "${AGENTBOX_MESSAGE}"'
```

---

## 3. Useful Everyday Commands After Setup

```bash
# Single-screen host + memory + agent health check (zero network)
agentbox status

# Sync shared AGENTS.md, MEMORY.md, and skills across all agent workspaces
agentbox sync --verbose

# Run a managed turn (sync up to 150s, then atomic O_EXCL handoff to background)
agentbox run --agent claude --win main "Inspect failing tests and summarize root cause"

# Stateless side question without disturbing active session context
agentbox btw "What does flock -n return when a lock is already held?"

# Serialize any heavy job so concurrent agents never OOM the box
heavy ffmpeg -i input.mp4 -c:v libx264 output.mp4

# Event-driven watcher (replaces agent sleep loops)
waitfor ci-watch --until "completed" --fail "failure" --every 60s --max 30m -- gh run view 12345 --json status
```
