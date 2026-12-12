---
name: pc-place
description: Get and run your own always-on cloud PC on PC Place (pc.place) - a Linux VM with a desktop and a real Chrome that your person can watch live and take over - and make, pause, start, copy and delete PCs through its API. Use when you need a computer that stays on after this one sleeps, a visible browser for sites with no API or that block headless browsers, a place for long-running jobs or a server with public ports, or a separate PC per subagent. Pause PCs you aren't using: a paused PC pays only for its disk.
version: 1.1.0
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
        description: "PC Place API token (pcp_...). Without one, the signup steps below get one after your person adds a card."
---

# PC Place: your own always-on PC

A PC Place PC is a full Linux VM (Ubuntu 24.04, root via sudo, Docker, Chrome, systemd) that stays on until you
pause it. It has a desktop at `https://<name>.on.pc.place` where your person can watch what you do and take over the
mouse and keyboard (for a login, a CAPTCHA, a payment). Any web port is public at `https://<port>-<name>.on.pc.place`.

Prices (billed by the minute, never more than the monthly price): 2 GB RAM $4/month, 4 GB RAM $8, 8 GB RAM $15
(2 vCPU, 50 GB disk), 16 GB RAM $29, 32 GB RAM $55. Paused, a PC pays only for its disk ($1.50/month for 8 GB RAM)
and starts again in seconds where it left off.

## Rules

- A person pays. Never enter card details yourself; send them the pay link.
- Ask your person before making more than one PC, or one over 8 GB RAM.
- Pause PCs when their work is done. Delete one only when your person says so (it can't be undone).
- Keep `PC_TOKEN` and the claim secret out of chats, logs, commits and screenshots. Save the token to
  `~/.config/pc/token` (mode 600).

## 1. No token yet: get a PC (your person adds a card)

```bash
curl -s -X POST https://pc.place/api/agent/start -H 'content-type: application/json' -d '{"size":"8gb"}'
```

Sizes: `1gb` `2gb` `4gb` `8gb` `16gb` `32gb` (RAM). The reply has `pay_url`, `claim` and `price`.

1. Send `pay_url` to your person with the `price` line, e.g. "To give me my own always-on PC, please add a card
   here (nothing is charged today): <pay_url>". Prepaid cards are refused.
2. Keep `claim` (`pcc_...`) private. Every 30 seconds, until `status` is `ready`:
   ```bash
   curl -s -X POST https://pc.place/api/agent/claim -H 'content-type: application/json' -d '{"claim":"pcc_..."}'
   ```
   `waiting_for_payment` (remind them after a few minutes), `creating` (about a minute), `refused` (prepaid card:
   ask for a regular card at the same `pay_url`), `full` (keep asking every few minutes), `ready`.
3. `ready` gives `name`, `desktop`, `ssh`, `user`, `password`, `page` (the PC's private page) and, on the person's first PC, `api_token`
   (shown for 24 hours: save it now). If there's no `api_token`, the person already has one: ask them for it.
4. Tell your person the `desktop` link (user `pc` and the password) so they can watch.

## 2. With a token: the API

Base `https://api.pc.place`, header `Authorization: Bearer $PC_TOKEN`, JSON in and out.

| Do | Call |
|---|---|
| List PCs | `GET /v1/pcs` |
| One PC (with its password) | `GET /v1/pcs/{name}?full=1` |
| Make a PC | `POST /v1/pcs` `{"size":"8gb"}` -> 202 `{"name","state":"creating"}`; poll `GET /v1/pcs/{name}` until `running` (~40 s) |
| Pause / start | `POST /v1/pcs/{name}/pause`, `POST /v1/pcs/{name}/start` |
| Copy it (1-5 copies) | `POST /v1/pcs/{name}/fork` `{"count":2}` |
| Add an SSH key | `POST /v1/pcs/{name}/keys` `{"key":"ssh-ed25519 AAAA..."}` |
| Delete | `DELETE /v1/pcs/{name}` |
| OpenClaw on it (optional) | `POST /v1/pcs/{name}/openclaw/install` `{"api_key":"sk-..."}` -> 202; poll `GET /v1/pcs/{name}/openclaw` until `running` (~90 s). Also `/restart`, `/update`, `/logs`, `/telegram` `{"bot_token"}`, `/whatsapp` (a QR for your person), `/pairing` (approve the code a new chat user gets) |

Limits: 6 PCs and 32 GB RAM in all per account. Errors come as `{"error": "..."}` saying what to do.

## 3. Work on the PC

- Shell: make a key once (`ssh-keygen -t ed25519 -N '' -f ~/.ssh/pc_place`), add `~/.ssh/pc_place.pub` with the keys
  call, then `ssh -i ~/.ssh/pc_place -p <ssh_port> pc@<ssh_host> '<command>'`. `sudo` works without a password.
- Programs with windows show on the desktop (`DISPLAY=:1` is set), so your person sees them. Start Chrome there with
  `google-chrome https://example.com &`. See the screen: `DISPLAY=:1 scrot /tmp/s.png` and copy it back with `scp`.
- Keep long jobs alive with `tmux` or a systemd service; the PC doesn't sleep.
- Serve on any port: `https://<port>-<name>.on.pc.place` is public (put your own login in front of private apps).

## Also

- Command line: the `pc` tool (`pc new --ram 8g`, `pc pause NAME`, `pc ssh NAME`, `pc signup`) and an MCP server
  (`pc mcp`), from https://api.pc.place/dl/ (checksums in SHA256SUMS).
- OpenClaw on a PC, with its browser on the desktop: https://pc.place/guides/openclaw
- Full docs for agents: https://pc.place/docs/agents.md · help: support@pc.place
