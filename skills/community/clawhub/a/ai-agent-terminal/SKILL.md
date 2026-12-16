---
name: ai-agent-terminal
description: Install and run AI Agent Terminal — a self-hosted AI agent in one Docker container with 35 tools, MCP, Playwright browser, Telegram bot, skills and a web UI. Walks the user through setup, free API keys and a verified first task.
version: 1.0.0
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
  a key anyway, do not repeat it; still recommend re-entering it in Settings.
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
    (https://docs.docker.com/engine/install/) and that the user may need to re-login after adding
    their user to the `docker` group.
  - macOS / Windows: ask the user to install Docker Desktop (https://www.docker.com/products/docker-desktop/)
    and start it.
  - Stop until Docker is available; do not continue with a broken environment.
- If `DOCKER_NOT_RUNNING`: ask the user to start Docker Desktop / `sudo systemctl start docker`
  and wait for it to become reachable.

## 2. Install and start the app

Pick an install folder. Default: `~/ai-agent-terminal`. Do not overwrite an existing non-empty folder
without asking (if it already exists and contains a git repo, use `git pull --ff-only` instead).

Check that port `8020` is free (if busy, ask the user or choose another host port, e.g. `8030`).

```bash
cd ~
git clone https://github.com/Matros777/ai-agent-terminal.git
cd ai-agent-terminal
cp -n .env.example .env
docker compose up -d --build
```

If `git` is unavailable, download the official installer script instead of piping to a shell:
```bash
curl -fsSL -o /tmp/ai-agent-install.sh https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/install.sh
bash /tmp/ai-agent-install.sh
```
(Windows PowerShell users can run: `irm https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/install.ps1 | iex`
in PowerShell with Docker Desktop running.)

If the user wants a different port and you had to change `docker-compose.yml` (`ports: - "8030:8020"`),
remember the chosen `HOST_PORT` (default `8020`).

Wait for startup — the first build can take a few minutes (it installs Python 3.12, Node.js 22,
Chromium, ffmpeg and Python packages). Poll the health endpoint for up to ~3 minutes:
```bash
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

- Same machine (desktop): `http://localhost:${HOST_PORT:-8020}`
- Remote server / VPS without a local browser: give `http://<server-ip>:${HOST_PORT:-8020}` **or better**
  suggest an SSH tunnel from the user's computer:
  `ssh -L 8020:127.0.0.1:8020 user@server` → then open `http://localhost:8020`.
- Security: the agent has powerful tools. If the instance is reachable from the internet, recommend
  enabling the optional login (Settings → General → Login: owner email + free Resend API key) and
  putting it behind HTTPS (Caddy/nginx), or keeping it bound to localhost / an SSH tunnel.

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
