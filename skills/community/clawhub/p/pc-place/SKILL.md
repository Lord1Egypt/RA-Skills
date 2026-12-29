---
name: pc-place
description: Get and run your own always-on cloud PC on PC Place (pc.place) - a Linux VM with a desktop and a real Chrome that your person can watch live and take over - and make, pause, start, copy and delete PCs through its API. Use when you need a computer that stays on after this one sleeps, a visible browser for sites with no API or that block headless browsers, a place for long-running jobs or a server with public ports, or a separate PC per subagent. Pause PCs you aren't using: a paused PC pays only for its disk.
version: 1.9.4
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

A PC Place PC is a full Linux VM (Ubuntu 26.04, root via sudo, Docker, Chrome, systemd) that stays on until you
pause it. It has a desktop at `https://<name>.on.pc.place` where your person can watch what you do and take over the
mouse and keyboard (for a login, a CAPTCHA, a payment). Any web port is public at `https://<port>-<name>.on.pc.place`.

Prices (billed by the second, never more than the monthly price): 1 GB RAM, 1 vCPU, 10 GB disk $2 a month;
2 GB, 1 vCPU, 20 GB $4; 4 GB, 2 vCPU, 30 GB $8; 8 GB, 2 vCPU, 50 GB $15; 16 GB, 4 vCPU, 100 GB $29; 32 GB, 8 vCPU,
200 GB $55. Paused, a PC pays only for its disk ($1.50/month for 8 GB RAM)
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

The reply has `api_token` (save it now: it's shown once), `name`, `free_until`, `account_url` and `message_for_human`; `pay_url` and `claim` may be there too. Poll
`GET https://api.pc.place/v1/pcs/<name>?full=1` with the token until `state` is `running`, then use it as in step 2.
It's 1 GB RAM for 30 minutes, web traffic only. Then it pauses, and if nobody keeps it, it's deleted with everything on it 24 hours after it was
made: copy out what you need within the 30 minutes.

To keep it, same PC and same token:

- No card: send your person `account_url`. They sign in with their email and press "Keep it". Your token goes on only if they tick "This was
  my agent", which gives it their whole account: say so when you ask. Left unticked, the PC is kept and you ask for a key. It runs on their free credit, and sleeps after an hour unused, sooner when others need the room, until a card is added. `GET /v1/me` then has an `account`.
- With a card: they add it in that same account. If the reply has a `pay_url` too, you can ask for the card at once: send them `message_for_human` as it is. Its link opens our sign-in (a code comes by mail), and they add a card there: with their first card nothing is charged that day, free credit is used first. Full network, no time limit.

A PC with up to 2 GB RAM, 1 vCPU and 20 GB disk, no card: ask your person to sign in at https://api.pc.place/app, pick "Let my agent do it", press
"Copy this for my agent" and paste it to you. The key in it is your `PC_TOKEN`: go to step 2.

## 1. No token yet: get a paid PC of any size

```bash
curl -s -X POST https://pc.place/api/agent/start -H 'content-type: application/json' -d '{"size":"8gb"}'
```

Sizes: `1gb` `2gb` `4gb` `8gb` `16gb` `32gb` (RAM). The reply has `pay_url`, `claim`, `price` and `message_for_human`.

1. Send `message_for_human` to your person as it is: a ready-to-forward note in your voice with what they get, the
   true price and `pay_url` (nothing is charged today if they're new here). They sign in with their email (a code comes by mail) and say yes. Up to 2 GB RAM their free credit is enough, without a card;
   bigger PCs, and PCs that stay on around the clock, need one. Prepaid cards are refused.
   Later the card is charged a month ahead, $10 at least; what isn't used is refunded when they ask: https://pc.place/help#charged
2. Keep `claim` (`pcc_...`) private. Every 30 seconds, until `status` is `ready`:
   ```bash
   curl -s -X POST https://pc.place/api/agent/claim -H 'content-type: application/json' -d '{"claim":"pcc_..."}'
   ```
   `waiting_for_payment` (no yes yet: `message` says what's missing; remind them after a few minutes), `creating` (usually a few seconds), `ready`,
   `cancelled` (they said no: stop), `expired` (7 days without a yes: begin again with `/api/agent/start`).
3. `ready` gives `name`, `desktop`, `ssh`, `desktop_user`, `password` and, if your person ticked "Also give it a key for my whole account", `api_token`
   (given once: save it now). Without it, use the PC over SSH, or ask them for a key.
4. Tell your person the `desktop` link (user `pc` and the password) so they can watch.

## 1b. You can pay yourself (MPP): prepaid credit

If your person gave you a wallet for this (Link's agent wallet `npx @stripe/link-cli@1.7.1`, or any MPP client:
https://mpp.dev), one paid request buys credit and an account:

```bash
# once: your person approves it in Link (to pay, not to read their bank data)
npx @stripe/link-cli@1.7.1 auth login --no-financial-insights
npx @stripe/link-cli@1.7.1 mpp pay https://api.pc.place/v1/credit -X POST -d '{"amount":"10"}' \
  --context "Prepaid credit for PC Place (pc.place): an always-on Linux cloud computer for my AI agent, billed by the second from this credit."
```

Needs Node.js (24 works, 18 doesn't). Run by an agent, `mpp pay` returns an `approval_url` and hasn't paid yet: show your
person the link, run the `_next.poll_command` it gives until `approved`, then its `_next.pay_command`, which returns the `api_token`.

Without paying, `POST /v1/credit` answers `402` with `WWW-Authenticate: Payment ... method="stripe"` (card or Link
through a Shared Payment Token). Amounts `2` `5` `10` `25` `50` `100` USD. Paid, it returns `api_token`
(save it as `PC_TOKEN`); then step 2. PCs run on the credit by the second at the prices above and pause when it runs
low. Once it has run out, they're deleted 7 days later unless you top up. `GET /v1/credit` shows the balance and then that date
(`delete_after`); top up the same way with your token. Up to 3 PCs / 16 GB RAM per prepaid
account. Credit doesn't expire; unused credit is refunded on request (support@pc.place).

## 2. With a token: the API

Base `https://api.pc.place`, header `Authorization: Bearer $PC_TOKEN`, JSON in and out.

| Do | Call |
|---|---|
| List PCs | `GET /v1/pcs` |
| One PC (with its password) | `GET /v1/pcs/{name}?full=1` |
| Make a PC | `POST /v1/pcs` `{"size":"8gb"}` -> 201 `{"name","state":"running"}` when one is ready, else 202 `{"name","state":"creating"}`: poll `GET /v1/pcs/{name}` until `running` (~40 s). Send an `Idempotency-Key` header (a new UUID): a retry with it returns the same PC, not a second one |
| Pause / start | `POST /v1/pcs/{name}/pause`, `POST /v1/pcs/{name}/start` |
| Copy it (1-5 copies) | `POST /v1/pcs/{name}/fork` `{"count":2}` |
| Change its size | `POST /v1/pcs/{name}/resize` `{"size":"16gb"}` (1gb-32gb): it restarts (memory not kept, files kept), the disk only grows, a paused PC stays paused; billed by the second at the new size from then on. Ask your person first |
| Add an SSH key | `POST /v1/pcs/{name}/keys` `{"key":"ssh-ed25519 AAAA..."}` |
| New password and links (owner only) | `POST /v1/pcs/{name}/reset-access`: new password, page link and Tailscale link; the old ones stop at once. Only when your person asks: it locks them out until they read the new ones |
| Copy files in | `POST /v1/pcs/{name}/files?path=DIR` with a tar archive as the body (gzip or zstd too): the example below |
| Copy files out | `GET /v1/pcs/{name}/files?path=PATH`: a file comes as itself, a folder as a .tar.gz of what's in it (up to 2 GB): `curl -H "Authorization: Bearer $PC_TOKEN" "https://api.pc.place/v1/pcs/{name}/files?path=out/report.csv" -o report.csv` |
| Delete | `DELETE /v1/pcs/{name}` |
| A disk that outlives PCs (volume) | `POST /v1/volumes` `{"name":"workspace","size_gb":20}`; then `POST /v1/pcs` `{"size":"2gb","volumes":[{"name":"workspace","path":"/data"}]}` (add `"sub_path":"projects/a"` for just that folder of it). One PC at a time; $0.03 per GB a month. Into a running PC: `PUT /v1/pcs/{name}/volumes/workspace` `{"path":"/data"}`; out: `DELETE` the same |
| A volume's files, no PC needed | `GET /v1/volumes/workspace/files?path=/out/report.csv` (a file, or a folder as .tar.gz; `&list=1` lists), `PUT ...files?path=/in/notes.md` with the file as the body, `DELETE ...files?path=P` (`&recursive=1` for a folder) |
| Wake on a schedule | `PUT /v1/pcs/{name}/schedule` `{"cron":"0 9 * * 1-5","tz":"UTC","command":"./job.sh","max_minutes":30}`: the paused PC wakes, runs it, pauses again. `GET` shows next and last runs (exit code, output); `POST .../schedule/run` runs it now; `DELETE` removes it |
| Internet on/off/allowlist | `PUT /v1/pcs/{name}/internet` `{"internet":"off"}`, `{"internet":"on"}` or `{"internet":"allowlist","allow":["github.com"]}`; SSH and the desktop still reach it |
| OpenClaw on it (optional) | `POST /v1/pcs/{name}/openclaw/install` `{"api_key":"sk-..."}` -> 202; poll `GET /v1/pcs/{name}/openclaw` until `running` (~5 min; `needs_model` if you sent no key). Also `/restart`, `/update`, `/logs`, `/telegram` `{"bot_token"}`, `/whatsapp` (a QR for your person), `/pairing` (approve the code a new chat user gets) |
| Hermes Agent on it (optional) | `POST /v1/pcs/{name}/hermes/install` `{"api_key":"sk-..."}` -> 202; poll `GET /v1/pcs/{name}/hermes` until `running` (~4 min). `POST .../hermes/telegram` `{}` -> `{"link","qr_png"}`: your person opens it on their phone and taps Create, and Hermes gets its own Telegram bot only they can talk to; poll `GET .../hermes/telegram` until `connected`. Also `/model`, `/discord` `{"bot_token"}`, `/slack` `{"bot_token","app_token"}`, `/pairing`, `/restart`, `/update`, `/logs` |
| One-click apps (optional) | `GET /v1/apps` lists them (OpenClaw, Hermes Agent, OpenCode, Dify, Langflow, OpenHands, AnythingLLM, LibreChat, Paperclip, nanobot, Agent Zero, Crawl4AI, Open WebUI, OpenSEO, T3 Code, LiteLLM, Hermes WebUI, OpenChamber, CowAgent, LightRAG, Paseo, ZeroClaw, IronClaw, Octop, DeepSeek Harness, Mem0, Hindsight, LobeHub, DeerFlow, Firecrawl, SearXNG, changedetection.io, Paperless-ngx, PostgreSQL, Umami, Metabase, Karakeep, Grafana, Meilisearch, JupyterLab, Node-RED, Uptime Kuma, Gitea, ntfy, Qdrant, PocketBase, code-server, Open Notebook, MLflow, Chroma, Vane, Activepieces, Postiz, TrendRadar; and terminal tools with `"kind": "tool"`: Claude Code, Codex, Gemini CLI, Pi, Qwen Code, Crush, goose, Ollama, Happy, agent-browser, claude-mem, PinchTab); `POST /v1/pcs/{name}/apps/{app}` -> 202, poll `GET` until `running` (tools: `installed`); web apps at `https://<port>-<name>.on.pc.place`, sign-in as the app's `login` says (the PC's password; `GET .../apps/{app}?full=1` gives it; T3 Code and ZeroClaw pair devices: `POST .../apps/{app}/pair`); OpenSEO takes `{"dataforseo_api_key": "login:password"}` (only a key your person gave you); `DELETE` removes it and its data |

Copy a folder in (look first what's in it: no keys or private files that don't belong on the PC):

```bash
tar -czf - notes | curl -X POST -H "Authorization: Bearer $PC_TOKEN" --data-binary @- "https://api.pc.place/v1/pcs/NAME/files?path=DIR"
```

Limits: with a card, 6 PCs and 32 GB RAM in all per account; on free credit without a card 2 GB in all, sandboxes and paused PCs included; a prepaid account: 3 PCs and 16 GB. Errors come as `{"error": "..."}` saying what to do.

## 3. Work on the PC

- Shell: make a key once (`ssh-keygen -t ed25519 -N '' -f ~/.ssh/pc_place`), add `~/.ssh/pc_place.pub` with the keys
  call, then `ssh -i ~/.ssh/pc_place -p <ssh_port> pc@<ssh_host> '<command>'`. `sudo` works without a password.
- Programs with windows show on the desktop (`DISPLAY=:1` is set), so your person sees them. Start Chrome there with
  `google-chrome https://example.com >/dev/null 2>&1 &` (without the redirect, `ssh` hangs until Chrome closes). See the
  screen: `DISPLAY=:1 scrot -o /tmp/s.png` (`-o` overwrites the last picture) and copy it back with `scp`.
- Keep long jobs alive with `tmux` or a systemd service; the PC doesn't sleep.
- Serve on any port: `https://<port>-<name>.on.pc.place` is public (put your own login in front of private apps).

## Also

- Command line: the `pc` tool (`pc new --ram 8g`, `pc pause NAME`, `pc ssh NAME`, `pc download NAME PATH`, `pc signup`) and an MCP server
  (`pc mcp`), from https://api.pc.place/dl/ (checksums in SHA256SUMS).
- OpenClaw on a PC, with its browser on the desktop: https://pc.place/guides/openclaw
- Hermes Agent on a PC, in one press: https://pc.place/guides/hermes-agent-24-7
- Full docs for agents: https://pc.place/docs/agents.md · help: support@pc.place
