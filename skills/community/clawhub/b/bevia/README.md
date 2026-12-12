# Bevia skill for OpenClaw

Give your OpenClaw agent your own memory. Bevia is a free desktop app
for Mac and Windows (https://bevia.co) that reads the work you choose
(documents, code, notes, AI chats) and keeps what it means: decisions,
rules, reasons, who said what and when, each with a link back to where
it came from. That is your World, and it lives on your computer.

With this skill your agent can keep what mattered from a conversation
in your World, and ask your World before it answers.

## Setup

### 1. Connect OpenClaw in Bevia (one click)

In the Bevia app: **Share your World → Your AI apps → OpenClaw →
Connect**, then restart OpenClaw. Bevia adds itself to OpenClaw's
connectors with a key for OpenClaw only. Your agent can then keep
things in your World and ask it.

**Or pair it by hand** (OpenClaw on another machine, or you'd rather
not have Bevia edit OpenClaw's settings). In Bevia: **Share your World
→ Your AI apps → Somewhere else → Another app: pair it with a one-time
code** shows a port and a six-digit code. On the machine running
OpenClaw:

```bash
curl -sS -X POST "http://127.0.0.1:<PORT>/pair" \
  -H "Content-Type: application/json" \
  -d '{"code":"<CODE>","name":"OpenClaw","kind":"openclaw"}'
```

It answers with a `token`. Put both in OpenClaw's environment:

```bash
export BEVIA_PORT=<PORT>       # or HOST:PORT for Bevia on another machine
export BEVIA_TOKEN=<token>
```

You pair once; the token survives restarts. Paired by hand, your agent
can keep things in your World but not ask it.

### 2. Install the skill

```bash
openclaw skills install bevia
```

Then ask your agent to "save this to Bevia", or "what did I decide
about…". It will also offer to keep a decision worth keeping.

## What it does and doesn't

- **Keeps and recalls.** It adds to your World and asks it. It never
  changes or deletes anything; removing things happens in the Bevia
  app.
- **Credits who said it.** Your words and the agent's words are kept
  apart, each credited to whoever said it.
- **Safe to repeat.** Sending the same turns of a conversation again
  never keeps them twice.
- **Stays with you.** Your World lives on your computer. With an AI
  model on your computer, nothing leaves it; with an AI key, your words
  go only to the AI you chose.
