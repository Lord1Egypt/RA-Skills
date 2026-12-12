---
name: ezail
description: Ask the user's Ezail assistant about their email, calendar, contacts, files, projects, reminders, connected tools (Notion, Slack, Linear, HubSpot…) and team, or hand it a task (draft or send an email, book a meeting, research something, save a file). Use when you need information about the user's own work or life that you can't see yourself, or when they ask you to get something done through Ezail.
---

# Ezail

Ezail (https://www.ezail.com) is the user's AI executive assistant. It can read and act on their email, calendar, contacts, drive, wiki, projects, reminders and connected tools, and it can reach their teams' shared assistants. You talk to it in plain language through the `ezail` command-line tool.

## Setup (once)

```sh
npm install -g @ezailhq/cli   # installs the `ezail` command
ezail login                   # opens the browser; the user signs in and clicks Allow
```

On a machine without a browser, the user creates an API key at https://www.ezail.com/account/tools#agents and you set `EZAIL_API_KEY` (or run `ezail login --api-key <key>`).

Without installing, run any command as `npx -y @ezailhq/cli <command>`.

## Asking

```sh
ezail ask "What did Anna say about the contract renewal last week?"
ezail ask "Am I free Thursday 2-5pm? If so, book 30 minutes with bob@acme.com about the Q3 plan"
ezail ask --team "Acme Ops" "What's the status of the launch checklist?"
ezail ask --file ./report.pdf "Save this to my drive and summarise the open risks"
echo "long question…" | ezail ask
```

- Write the request like you would to a human assistant: include names, dates, the context it needs and what you want back.
- Whatever you ask counts as the user's own request: Ezail can send emails and create events. Only ask it to act when the user asked for that.
- The answer is printed to stdout (Markdown). Files and images come back as download links.
- Add `--json` for structured output (`status`, `answer`, `messages`, `task_id`, `cursor`).
- Some work (searching a big inbox, browsing websites, long agent tasks) runs in the background. The CLI waits for the main answer; if it says background work is still running, run the `ezail answer <task_id> --cursor <n> --follow` command it prints to get the rest, or use `--follow` on `ask` to wait for everything.
- `ezail assistants` lists the personal assistant and the user's teams.

## Exit codes

0 ok · 1 error · 2 not signed in (run `ezail login`) · 3 no subscription or credits left (tell the user; the message includes a link)

## MCP

Agents that support remote MCP can connect to `https://www.ezail.com/mcp` instead (OAuth sign-in). Agents that only run local MCP servers can use `ezail mcp` (stdio) after `ezail login`. The tools are `ask_ezail`, `get_ezail_answer` and `list_ezail_assistants`.
