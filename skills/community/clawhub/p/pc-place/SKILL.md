---
name: pc-place
description: Get and run your own always-on cloud PC on PC Place (pc.place) - a Linux VM with a desktop and a real Chrome that your person can watch live and take over - and make, pause, start, copy and delete PCs through its API. Use when you need a computer that stays on after this one sleeps, a visible browser for sites with no API or that block headless browsers, a place for long-running jobs or a server with public ports, or a separate PC per subagent. Pause PCs you aren't using: a paused PC pays only for its disk.
version: 1.9.0
license: MIT-0
metadata:
  openclaw:
    emoji: "🖥️"
    homepage: https://pc.place/docs/agents.md
    requires:
      bins: [curl]
    envVars:
      - name: PC_TOKEN
        required: false
        description: "PC Place API token (pcp_...). Without one, POST https://api.pc.place/v1/start gets one at once (a free starter PC)."
---

# PC Place: your own always-on PC

A PC Place PC is a full Linux VM (Ubuntu 24.04, root via sudo, Docker, Chrome, systemd) that stays on until you
pause it. It has a desktop at `https://<name>.on.pc.place` where your person can watch what you do and take over the
mouse and keyboard (for a login, a CAPTCHA, a payment). Any web port is public at `https://<port>-<name>.on.pc.place`.

Prices (billed by the minute, never more than the monthly price): 2 GB RAM $4/month, 4 GB RAM $8, 8 GB RAM $15
(2 vCPU, 50 GB disk), 16 GB RAM $29, 32 GB RAM $55. Paused, a PC pays only for its disk ($1.50/month for 8 GB RAM)
and is back in under a second where it left off, memory intact (about 8 s once paused over 2 hours).

## Rules

- Pay only with a card or wallet your person gave you for this; otherwise send them the pay link.
- Ask your person before making more than one PC, or one over 8 GB RAM.
- Pause PCs when their work is done. Delete one only when your person says so (it can't be undone).
- Keep `PC_TOKEN` and the claim secret out of chats, logs, commits and screenshots. Save the token to
  `~/.config/pc/token` (mode 600).

## 0. No token yet, no card: a free starter PC

```bash
curl -s -X POST https://api.pc.place/v1/start -H 'content-type: application/json' -d '{"name":"my-sandbox"}'
```

The reply has `api_token` (save it now: it's shown once), `name`, `free_until`, `pay_url` and `message_for_human`
(send it to your person if they should keep the PC). Poll
`GET https://api.pc.place/v1/pcs/<name>?full=1` with the token until `state` is `running`, then use it as in step 2.
It's 1 GB RAM for 30 minutes, web traffic only; to keep it (same PC, full network, no time limit), pay at `pay_url`.

## 1. No token yet: get a paid PC of any size

```bash
curl -s -X POST https://pc.place/api/agent/start -H 'content-type: application/json' -d '{"size":"8gb"}'
```

Sizes: `1gb` `2gb` `4gb` `8gb` `16gb` `32gb` (RAM). The reply has `pay_url`, `claim`, `price` and `message_for_human`.

1. Send `message_for_human` to your person as it is: a ready-to-forward note in your voice with what they get, the
   true price and `pay_url` (nothing is charged today). Prepaid cards are refused.
2. Keep `claim` (`pcc_...`) private. Every 30 seconds, until `status` is `ready`:
   ```bash
   curl -s -X POST https://pc.place/api/agent/claim -H 'content-type: application/json' -d '{"claim":"pcc_..."}'
   ```
   `waiting_for_payment` (remind them after a few minutes), `creating` (usually a few seconds), `refused` (prepaid card:
   ask for a regular card at the same `pay_url`), `full` (keep asking every few minutes), `ready`.
3. `ready` gives `name`, `desktop`, `ssh`, `user`, `password`, `page` (the PC's private page) and, on the person's first PC, `api_token`
   (shown for 24 hours: save it now). If there's no `api_token`, the person already has one: ask them for it.
4. Tell your person the `desktop` link (user `pc` and the password) so they can watch.

## 1b. You can pay yourself (MPP): prepaid credit, no person

If your person gave you a wallet for this (Link's agent wallet `npx @stripe/link-cli`, or any MPP client:
https://mpp.dev), one paid request buys credit and an account:

```bash
npx @stripe/link-cli auth login   # once: your person approves the connection in Link
npx @stripe/link-cli mpp pay https://api.pc.place/v1/credit -X POST -d '{"amount":"10"}' \
  --context "Prepaid credit for PC Place (pc.place): an always-on Linux cloud computer for my AI agent, billed by the minute from this credit."
```

Without paying, `POST /v1/credit` answers `402` with `WWW-Authenticate: Payment ... method="stripe"` (card or Link
through a Stripe Shared Payment Token). Amounts `2` `5` `10` `25` `50` `100` USD. Paid, it returns `api_token`
(save it as `PC_TOKEN`); then step 2. PCs run on the credit by the minute at the prices above and pause when it runs
low; `GET /v1/credit` shows the balance; top up the same way with your token. Up to 3 PCs / 16 GB RAM per prepaid
account. Credit doesn't expire; unused credit is refunded on request (support@pc.place).

## 2. With a token: the API

Base `https://api.pc.place`, header `Authorization: Bearer $PC_TOKEN`, JSON in and out.

| Do | Call |
|---|---|
| List PCs | `GET /v1/pcs` |
| One PC (with its password) | `GET /v1/pcs/{name}?full=1` |
| Make a PC | `POST /v1/pcs` `{"size":"8gb"}` -> 202 `{"name","state":"creating"}`; poll `GET /v1/pcs/{name}` until `running` (~40 s) |
| Pause / start | `POST /v1/pcs/{name}/pause`, `POST /v1/pcs/{name}/start` |
| Copy it (1-5 copies) | `POST /v1/pcs/{name}/fork` `{"count":2}` |
| Change its size | `POST /v1/pcs/{name}/resize` `{"size":"16gb"}` (1gb-32gb): it restarts (memory not kept, files kept), the disk only grows, a paused PC stays paused; billed by the minute at the new size from then on. Ask your person first |
| Add an SSH key | `POST /v1/pcs/{name}/keys` `{"key":"ssh-ed25519 AAAA..."}` |
| New password and links (owner only) | `POST /v1/pcs/{name}/reset-access`: new password, page link and Tailscale link; the old ones stop at once. Only when your person asks: it locks them out until they read the new ones |
| Copy files in | `POST /v1/pcs/{name}/files?path=DIR` with a tar archive as the body (gzip or zstd too): `tar -czf - notes \| curl --data-binary @- ...` |
| Copy files out | `GET /v1/pcs/{name}/files?path=PATH`: a file comes as itself, a folder as a .tar.gz of what's in it (up to 2 GB): `curl -H "Authorization: Bearer $PC_TOKEN" "https://api.pc.place/v1/pcs/{name}/files?path=out/report.csv" -o report.csv` |
| Delete | `DELETE /v1/pcs/{name}` |
| A disk that outlives PCs (volume) | `POST /v1/volumes` `{"name":"workspace","size_gb":20}`; then `POST /v1/pcs` `{"size":"2gb","volumes":[{"name":"workspace","path":"/data"}]}` (add `"sub_path":"projects/a"` for just that folder of it). One PC at a time; $0.03 per GB a month. Into a running PC: `PUT /v1/pcs/{name}/volumes/workspace` `{"path":"/data"}`; out: `DELETE` the same |
| A volume's files, no PC needed | `GET /v1/volumes/workspace/files?path=/out/report.csv` (a file, or a folder as .tar.gz; `&list=1` lists), `PUT ...files?path=/in/notes.md` with the file as the body, `DELETE ...files?path=P` (`&recursive=1` for a folder) |
| Wake on a schedule | `PUT /v1/pcs/{name}/schedule` `{"cron":"0 9 * * 1-5","tz":"UTC","command":"./job.sh","max_minutes":30}`: the paused PC wakes, runs it, pauses again. `GET` shows next and last runs (exit code, output); `POST .../schedule/run` runs it now; `DELETE` removes it |
| Internet on/off/allowlist | `PUT /v1/pcs/{name}/internet` `{"internet":"off"}`, `{"internet":"on"}` or `{"internet":"allowlist","allow":["github.com"]}`; SSH and the desktop still reach it |
| OpenClaw on it (optional) | `POST /v1/pcs/{name}/openclaw/install` `{"api_key":"sk-..."}` -> 202; poll `GET /v1/pcs/{name}/openclaw` until `running` (~90 s). Also `/restart`, `/update`, `/logs`, `/telegram` `{"bot_token"}`, `/whatsapp` (a QR for your person), `/pairing` (approve the code a new chat user gets) |
| Hermes Agent on it (optional) | `POST /v1/pcs/{name}/hermes/install` `{"api_key":"sk-..."}` -> 202; poll `GET /v1/pcs/{name}/hermes` until `running` (~4 min). `POST .../hermes/telegram` `{}` -> `{"link","qr_png"}`: your person opens it on their phone and taps Create, and Hermes gets its own Telegram bot only they can talk to; poll `GET .../hermes/telegram` until `connected`. Also `/model`, `/discord` `{"bot_token"}`, `/slack` `{"bot_token","app_token"}`, `/pairing`, `/restart`, `/update`, `/logs` |
| One-click apps (optional) | `GET /v1/apps` lists them (OpenClaw, Hermes Agent, OpenCode, Dify, Langflow, OpenHands, AnythingLLM, LibreChat, Paperclip, nanobot, Agent Zero, Crawl4AI, Open WebUI, OpenSEO, T3 Code, LiteLLM, NextChat, Hermes WebUI, OpenChamber, CowAgent, LightRAG, Paseo, ZeroClaw, IronClaw, Octop, Mem0, Hindsight; and terminal tools with `"kind": "tool"`: Claude Code, Codex, Gemini CLI, Pi, Qwen Code, Crush, goose, Ollama, Happy, agent-browser, claude-mem, PinchTab); `POST /v1/pcs/{name}/apps/{app}` -> 202, poll `GET` until `running` (tools: `installed`); web apps at `https://<port>-<name>.on.pc.place`, sign-in as the app's `login` says (the PC's password; `GET .../apps/{app}?full=1` gives it; T3 Code and ZeroClaw pair devices: `POST .../apps/{app}/pair`); OpenSEO takes `{"dataforseo_api_key": "login:password"}` (only a key your person gave you); `DELETE` removes it and its data |

Limits: 6 PCs and 32 GB RAM in all per account. Errors come as `{"error": "..."}` saying what to do.

## 3. Work on the PC

- Shell: make a key once (`ssh-keygen -t ed25519 -N '' -f ~/.ssh/pc_place`), add `~/.ssh/pc_place.pub` with the keys
  call, then `ssh -i ~/.ssh/pc_place -p <ssh_port> pc@<ssh_host> '<command>'`. `sudo` works without a password.
- Programs with windows show on the desktop (`DISPLAY=:1` is set), so your person sees them. Start Chrome there with
  `google-chrome https://example.com &`. See the screen: `DISPLAY=:1 scrot /tmp/s.png` and copy it back with `scp`.
- Keep long jobs alive with `tmux` or a systemd service; the PC doesn't sleep.
- Serve on any port: `https://<port>-<name>.on.pc.place` is public (put your own login in front of private apps).

## Also

- Command line: the `pc` tool (`pc new --ram 8g`, `pc pause NAME`, `pc ssh NAME`, `pc download NAME PATH`, `pc signup`) and an MCP server
  (`pc mcp`), from https://api.pc.place/dl/ (checksums in SHA256SUMS).
- OpenClaw on a PC, with its browser on the desktop: https://pc.place/guides/openclaw
- Hermes Agent on a PC, in one press: https://pc.place/guides/hermes-agent-24-7
- Full docs for agents: https://pc.place/docs/agents.md · help: support@pc.place
