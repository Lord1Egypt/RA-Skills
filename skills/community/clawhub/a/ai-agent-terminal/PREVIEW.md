# AI Agent Terminal — preview

**Self-hosted AI agent in one Docker container — 35 built-in tools, MCP servers, a headless Playwright browser, a Telegram bot, scheduled tasks, skills and a web UI. Open source (AGPL-3.0), no telemetry.**

![AI Agent Terminal — cover](https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/assets/og-cover.jpg)

## What it is

AI Agent Terminal is a ready-to-use local-first AI agent for developers and technical users: one
Python process, one Docker container, a terminal-style web interface (installable PWA, English and
Russian) and a battery of working tools. Bring your own provider key — OpenRouter, DeepSeek, Groq,
ASI1 or any OpenAI-compatible endpoint — or run fully local with Ollama, LM Studio, vLLM or
llama.cpp. Chats, files, memory and keys stay in local Docker volumes.

![AI Agent Terminal — interface](https://raw.githubusercontent.com/Matros777/ai-agent-terminal/main/assets/ui.png)

## Highlights

- **35 built-in tools, ready to use** — shell and files, web fetch/search, Exa semantic search,
  BTC analytics (BTC Observer), SEO keyword core, memory, git, image generation, SSH tunnel,
  skills and cron.
- **MCP servers** — stdio and streamable HTTP; presets: playwright, filesystem, memory,
  sequential-thinking, everything, btc-observer. The agent can propose installing or removing a
  server with a confirmation card right in the chat.
- **Playwright MCP preinstalled** — headless Chromium inside the container: open pages, inspect the
  DOM, click, fill forms, run JS, read console and network, take screenshots; screenshots appear
  in the chat.
- **Telegram bot** — the same agent in your messenger: text, photos (vision), voice messages,
  commands `/start`, `/help`, `/new`, `/id`; every session is saved in the web History.
- **Scheduled tasks (cron)** — 5-field cron; each run is saved to its own chat and sent to Telegram.
- **Skills and memory** — reusable markdown recipes in `workspace/skills/`, facts memory
  (`remember` / `recall` / `forget`), full-text chat search.
- **Any provider, local models too** — model picker in the composer with context window labels;
  a JSON ReAct loop that also works with modest local models.
- **Terminal-style web UI** — streaming answers, tool timeline, edit or return a sent message,
  built-in file viewer with syntax highlighting, voice input, attachments, EN | RU, PWA.
- **Safe by default** — file tools limited to `workspace/`, shell runs as an unprivileged `sandbox`
  user, full access off; optional email OTP + PIN login; no telemetry.

## Screenshots

![AI Agent Terminal — chat and files panel](https://raw.githubusercontent.com/Matros777/ai-agent-terminal-landing/main/assets/chat-2.webp)

![AI Agent Terminal — English UI](https://raw.githubusercontent.com/Matros777/ai-agent-terminal-landing/main/assets/chat-3.webp)

## Links

- Source code, issues and releases: https://github.com/Matros777/ai-agent-terminal
- README (English): https://github.com/Matros777/ai-agent-terminal/blob/main/README.md
- README (Russian): https://github.com/Matros777/ai-agent-terminal/blob/main/README.ru.md
- Article about the project: https://x402-ai-agent.space/blog/ai-agent-terminal

## Install

The `SKILL.md` in this folder walks an OpenClaw agent through the Docker setup; the manual quick
start (4 commands) and configuration details are in the project README.
