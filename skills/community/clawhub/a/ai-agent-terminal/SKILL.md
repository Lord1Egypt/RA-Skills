---
name: ai-agent-terminal
description: Install and run AI Agent Terminal — a self-hosted AI agent in one Docker container with 35 tools, MCP, Playwright browser, Telegram bot, skills and a web UI. Walks the user through setup, free API keys and a verified first task.
version: 1.0.6
homepage: https://github.com/Matros777/ai-agent-terminal
metadata:
  openclaw:
    emoji: "🤖"
    requires:
      bins:
        - docker
      anyBins:
        - git
        - curl
      env: []
---

# AI Agent Terminal — install & onboarding

You are helping the user install **AI Agent Terminal** on this machine with Docker, then
explaining clearly (in the user's language) how to open it, which keys to add for free/cheap,
what every key does, and verifying a first task.

**Communication rules**
- Speak the user's language (if the user writes Russian — answer in Russian).
- Keep the user informed step by step, but do not dump raw build logs. Show a short status after
  each step and command output only when something fails.
- Never print, echo, or save API keys, bot tokens, passwords or chat IDs in your reply or in logs.
  Ask the user to paste model keys into the web UI (Settings), not into this chat. If the user sends
  a key in the chat anyway (for example pasted by mistake, or asked you to install with that key):
  do not repeat it and do not use it — tell the user the key is now exposed (it was sent to the model
  provider and kept in the chat history), so they must revoke/regenerate (rotate) that key in the
  provider's dashboard right away and create a new one, then paste the new key only into Settings.
  Optionally suggest deleting the message with the leaked key from the chat history.
- Be practical: do the installation commands yourself, then hand the user a link and clear
  click-by-click instructions.

## 1. Check prerequisites (Docker)

Run:
```bash
docker --version
docker compose version
docker info >/dev/null 2>&1 && echo DOCKER_OK || echo DOCKER_NOT_RUNNING
```

- If `docker` is missing:
  - Linux: explain the official Docker Engine + Compose plugin install
    (https://docs.docker.com/engine/install/). The user runs the install commands themselves and
    re-logs in after being added to the `docker` group; the agent does not run privileged commands.
  - macOS / Windows: ask the user to install Docker Desktop (https://www.docker.com/products/docker-desktop/)
    and start it.
  - Stop until Docker is available; do not continue with a broken environment.
- If `DOCKER_NOT_RUNNING`: ask the user to start Docker Desktop; on Linux with systemd, ask the user
  to start the Docker service themselves from a terminal with their own privileges (the agent never
  runs privileged commands). Wait until it becomes reachable.

## 2. Install and start the app

Ask the user which install folder to use and wait for the answer (default: `~/ai-agent-terminal`).
Do not overwrite an existing non-empty folder (if it already exists and contains a git repo, use
`git pull --ff-only` instead).

Port binding: `docker-compose.yml` in the repository publishes port `8020` on all host interfaces
(`ports: - "8020:8020"`). For a single-machine install (the normal case) bind it to the loopback
interface only, so other machines cannot reach the UI — right after cloning, change that line in
`docker-compose.yml` to `ports: - "127.0.0.1:8020:8020"`. Keep the `127.0.0.1:` prefix for any
other host port too (e.g. `127.0.0.1:8030:8020`); never use a bare `PORT:8020` mapping, which would
expose the UI on every network interface.

Check that port `8020` is free; if it is busy, ask the user which loopback port to use (e.g. `8030`)
instead of choosing silently.

These steps only clone the public project repository into the chosen folder, copy the empty template
`.env.example` to `.env` (no secrets are read or printed), and build/start the containers; nothing
outside the chosen folder is accessed.

```bash
INSTALL_DIR="$HOME/ai-agent-terminal"          # use the folder the user chose
git clone https://github.com/Matros777/ai-agent-terminal.git "$INSTALL_DIR"
cd "$INSTALL_DIR"
cp -n .env.example .env                         # empty template, no secrets inside
docker compose up -d --build
```

If `git` is unavailable, ask the user to install git, or download the project archive manually from
the GitHub page (https://github.com/Matros777/ai-agent-terminal → **Code** → **Download ZIP**) and
extract it into the chosen `INSTALL_DIR` with their file manager. Then run inside that folder:
```bash
cd "$INSTALL_DIR"
cp -n .env.example .env                         # empty template, no secrets inside
docker compose up -d --build
```
No installer script is downloaded or executed by the agent. The repository also contains
`install.sh` / `install.ps1`; the user can read and run them manually if they prefer.

If the user wants a different port, change only the host side in `docker-compose.yml` and keep the
loopback prefix — `ports: - "127.0.0.1:8030:8020"` (never `"8030:8020"`). Remember the chosen
`HOST_PORT` (default `8020`). A wider binding is only for an instance the user explicitly wants to reach from other machines,
and then the optional login must be enabled first (see section 3).

Wait for startup — the first build can take a few minutes (it installs Python 3.12, Node.js 22,
Chromium, ffmpeg and Python packages). Poll the health endpoint for up to ~3 minutes:
```bash
# local health check on the loopback interface only (no data leaves this machine)
for i in $(seq 1 60); do
  code=$(curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:${HOST_PORT:-8020}/auth/state" || true)
  [ "$code" = "200" ] && break
  sleep 3
done
```
Also check:
```bash
docker compose ps
```
If the container is not up or the port never answers 200, show `docker compose logs --tail=80`,
explain the likely cause (port busy, Docker daemon, build/network issue) and fix it before moving on.

## 3. Give the user the web link

- Same machine (desktop): open the UI in the browser on **localhost** — `http://localhost:${HOST_PORT:-8020}`
  (loopback interface only, not reachable from other machines).
- Remote server / VPS without a local browser: keep the container bound to loopback on the server
  (`ports: - "127.0.0.1:8020:8020"`), do **not** suggest opening the UI or typing API keys over plain
  HTTP on a public IP. Use an SSH tunnel from the user's computer instead:
  `ssh -L 8020:127.0.0.1:8020 user@server` → then open `http://localhost:8020` (loopback over an
  encrypted SSH connection). If a permanent public address is needed, enable the optional login first
  and put the app behind an HTTPS reverse proxy (Caddy/nginx with a TLS certificate) on the same
  server that proxies to `127.0.0.1:8020`.
- Security: the agent has powerful tools. Keep the instance bound to localhost / an SSH tunnel or
  behind HTTPS with login enabled; never expose it over plain HTTP on a public IP.

API keys are pasted only into the AI Agent Terminal web UI over this localhost / SSH-tunnel / HTTPS
connection: they are stored locally in the app's Docker volume and are sent only to the provider they
belong to.

Tell the user to open the link and click the **⚙ gear** in the top bar — this opens Settings.

## 4. Explain which keys to add (quick & free/cheap)

The agent needs **one LLM provider key** to answer and use tools. Everything else is optional.
Recommend the easiest option first; do not force all of them. In the UI: **⚙ Settings → Providers**.

**Recommended quick start (free tier): OpenRouter**
1. Create a free account at https://openrouter.ai/ and generate an API key (Keys → Create Key).
2. In AI Agent Terminal: ⚙ Settings → **Providers** → choose preset **OpenRouter**
   (base URL `https://openrouter.ai/api/v1`) → paste the key → **Save**.
3. Press **Fetch models** / load models, pick a free model (models ending with `:free`, e.g. the ones
   in the list) → add it → press **Use**.
   Free OpenRouter models are often rate-limited (HTTP 429): just pick another free model or wait a minute.

**Alternatives (mention briefly):**
- **DeepSeek** (very cheap, strong agent): API key at https://platform.deepseek.com/ ; preset **DeepSeek**
  (base URL `https://api.deepseek.com/v1`), add a DeepSeek model from the list.
- **Groq** (free tier, fast): https://console.groq.com/keys ; preset **Groq**
  (base URL `https://api.groq.com/openai/v1`).
- **Ollama (fully local, free)**: install Ollama on the host and pull a model
  (`ollama pull qwen2.5:7b` or another model with tool-calling support). In Settings → Providers use
  custom base URL `http://host.docker.internal:11434/v1` (Docker Desktop on macOS/Windows). On Linux
  use the host IP or add `extra_hosts: ["host.docker.internal:host-gateway"]` to `docker-compose.yml`
  and recreate the container. No API key required (`ollama`). Weak local models may handle tools poorly.

**Privacy — tell the user clearly before they paste a cloud key:** with a cloud provider
(OpenRouter, DeepSeek, Groq, ASI1, etc.) the conversation content sent to the model — your prompts,
attached text, and any tool results included in the model context — is processed by that external
service under its own terms. Chats, files, memory, keys and settings themselves stay locally in the
app's Docker volumes. If prompts or tool results must never leave the machine, use a local model via
**Ollama** (or LM Studio / vLLM / llama.cpp) instead of a cloud provider.

**Optional keys (only if the user wants those features — explain in one line each):**
- **Exa — semantic web search** (`exa_search`): free API key at https://exa.ai/ →
  Settings → **General** → *Exa API key* → Save. Without it `exa_search` reports a missing key;
  `web_fetch`, `news_search`, crypto and SEO tools work without it.
- **Image generation** (`generate_image`): Settings → **General** → *Image API URL / model / key*
  (ASI1 image API or any OpenAI-compatible image endpoint). If the user adds the ASI1 provider key,
  image generation can reuse that key.
- **Telegram bot (optional, very handy):** create a bot in @BotFather (`/newbot`) → copy the token;
  send `/start` to your bot → get your numeric chat ID from @userinfobot. In Settings → **General** →
  *Telegram bot*: paste token and Owner Chat ID → Save. The bot auto-starts, sets its own avatar,
  name, description and commands, and works with all tools, photos (vision) and voice messages;
  Telegram sessions appear in the web History with a Telegram badge. The same token/chat ID is
  used for scheduled task reports in Settings → **Tasks**.
- **Login protection (optional):** Settings → General → *Login*: owner email + free Resend API key
  (https://resend.com/, 3,000 emails/month) → enables email OTP + PIN login.
- **No keys needed:** Playwright MCP (headless Chromium + 25 browser tools) is preinstalled in the
  Docker image; MCP servers are managed in Settings → MCP (or ask the agent in chat to connect one);
  scheduled tasks, skills and chat history are built in.

If the user asks “what can it do?” — briefly list: 35 built-in tools (web search/fetch, BTC analytics,
SEO keyword core, files/shell/git, images, memory, chat history, skills, cron), MCP servers,
Playwright browser with screenshots in chat, Telegram bot with voice/photos, cron tasks with reports,
EN/RU web UI as PWA, Docker + data stored locally.

## 5. Verify with a first task

After the user adds a model and presses **Use**, ask them to send this message in the chat:
```
Привет! Покажи курс BTC и сделай скриншот https://example.com
```
(or the same in English). Explain what should happen: tool calls appear as a compact timeline,
the answer comes with BTC price and a screenshot of example.com.
If they get HTTP 429 — another model in the selector or wait; if a tool says a key is required,
point them to the matching optional key above.

## 6. Useful operations (tell the user only when relevant)

Stop / start / update (run inside `~/ai-agent-terminal`):
```bash
docker compose down          # stop (data in Docker volumes is kept)
docker compose up -d         # start again
git pull && docker compose up -d --build   # update to latest version
docker compose logs -f       # logs
```
Data lives in Docker volumes: `aat-data` (settings, chats, keys, MCP/cron configs),
`aat-workspace` (agent files, uploads, skills, screenshots), `aat-generated` (generated media).
Never suggest `docker compose down -v` unless the user explicitly wants to delete all data.

## Human preview

For people (not the agent) — screenshots and overview:

![AI Agent Terminal — cover](https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/assets/og-cover.jpg)

![AI Agent Terminal — interface](https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/assets/ui.png)

Full overview with more screenshots and links: [PREVIEW.md](https://github.com/Matros777/ai-agent-terminal/blob/main/PREVIEW.md)
