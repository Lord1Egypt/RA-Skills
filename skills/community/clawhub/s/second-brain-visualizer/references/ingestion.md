---
title: "Second Brain Visualizer — Ingestion Guide"
version: 1.0.0
---

# Ingestion Guide

## How ingestion works

The parser reads your atom ledger (`memory/second-brain.md`) and converts it to structured JSON. Your job is to get raw ideas from wherever you drop them into that ledger.

There are two approaches:

**Manual (default)** — You write atoms directly into the markdown file, or you copy drops from your channel into it yourself when you choose. This is the default. Nothing reads a channel or runs on a schedule unless you set that up.

**Automated (optional, opt-in, on-demand)** — Only if you ask for it and confirm, an OpenClaw agent reads new messages from one private drop channel you choose and appends them as atoms to the ledger. By default this runs only when you ask for it (on-demand). A recurring schedule is a separate choice that needs its own explicit confirmation (see "Scheduling ingestion" below). If you later confirm a recurring schedule, drops you leave in Slack at 2am can be waiting in your ledger when you wake up. Nothing is read or scheduled unless you set it up and say yes.

**Rules for automated ingestion:**
- Opt-in only. The agent proposes it; it never sets up ingestion or a schedule on its own.
- Scope it to one private channel that you choose and that only you use for drops. Do not point it at shared, public, or multi-channel sources.
- Before the first on-demand run, the agent tells you the channel, which bot key is used, and that message text will be copied into your local ledger, then waits for your explicit yes.
- Before any recurring schedule is created, the agent asks separately and waits for a separate explicit yes to recurring scheduling, naming the exact schedule (for example daily at 8am) and the one private channel. A yes to on-demand ingestion, or to the channel, is not a yes to a schedule. Without that separate yes, no schedule is created.
- Messages in the source channel stay there. Deleting atoms from the ledger does not delete the original messages.

This guide covers the automated path for each major channel.

---

## Atom format (what the parser expects)

Every atom in the ledger looks like this:

```markdown
### ts: 1712034567

- **date:** 2026-04-06T14:00:00 UTC
- **raw:** the idea verbatim
- **type:** thought
- **tags:** [tag1, tag2]
- **signal:** hot
- **actionable:** no
- **nextAction:**
```

Your ingestion script produces this format and appends it to the ledger. The timestamp (`ts`) should be Unix epoch seconds. It's the anchor — don't skip it.

---

## Slack

The most common setup. Create a private channel (e.g. `#sb-inbox`) and drop ideas there throughout the day.

**On-demand read and append (runs only when you ask):**

```javascript
// On-demand — reads new messages from your one private Slack channel
// and appends them as atoms to memory/second-brain.md

const channelId = 'YOUR_CHANNEL_ID'; // the one private channel you chose, e.g. C0AGZG13NFL
const vaultPath = '/path/to/vault/memory/second-brain.md';

// Step 1: Read messages using the message tool
// action=read, channel=slack, channelId=channelId, limit=50, buttons=[]

// Step 2: For each message since last run:
// - Extract text
// - Determine signal (you can prompt an LLM or default to 'warm')
// - Append as atom to second-brain.md

// Step 3: Update last-read timestamp so you don't re-ingest

const atom = [
  '',
  '### ts: ' + Math.floor(Date.now() / 1000),
  '',
  '- **date:** ' + new Date().toISOString().replace('T', ' ').slice(0, 19) + ' UTC',
  '- **raw:** ' + messageText,
  '- **type:** thought',
  '- **tags:** []',
  '- **signal:** warm',
  '- **actionable:** no',
  '- **nextAction:**',
  ''
].join('\n');
```

**Getting your channel ID:** In Slack, right-click the channel name → View channel details → scroll to the bottom. It starts with `C`.

**Schedule:** None by default. Run ingestion on-demand whenever you like. If you later want it to repeat, see "Scheduling ingestion" below; a schedule is added only after your separate explicit yes to that schedule.

---

## Telegram

If you use one private Telegram channel or chat as your drop point.

**Manual (default)** — Telegram capture is manual and on-demand. Nothing in this skill reads Telegram by itself. When you choose, copy the new posts from your one private channel into `memory/second-brain.md` as atoms in the format above. Two easy ways to gather them:

- **Forward:** forward the new posts from your private channel to your own Saved Messages (or another chat only you can see), then copy their text into the ledger.
- **Export:** in Telegram Desktop, open your one private channel, choose Export chat history (JSON or HTML, text only), and copy each message into the ledger as an atom. The export file stays on your machine.

**Optional: a dedicated bot through your OpenClaw Telegram channel integration.** If your OpenClaw setup already has a Telegram channel connected, you can ask your agent, on demand, to show you the new posts that arrived for your bot and add the ones from your one private channel to the ledger as atoms. This runs only when you ask. Before the first run, the agent tells you which bot and channel it will read and that the message text will be copied into your local ledger, then waits for your explicit yes. A recurring schedule is a separate choice (see "Scheduling ingestion" below).

**Use a dedicated bot.** A Telegram bot can receive updates from every chat it can see, before any filtering happens. So use a bot created only for this one private drop channel, and do not reuse a bot that also talks to other people, groups, or integrations. With a dedicated bot, every update it receives comes from your one private channel. Never point ingestion at a shared bot, and never read unrelated DMs or groups.

**Setup (only if you use the optional dedicated bot):**
1. Create a new Telegram bot via @BotFather, used only for your second brain.
2. Add it only to your one private channel, as a channel admin so it receives channel posts.
3. If your OpenClaw Telegram integration needs the bot key, store it and the ID of your one private chat in `~/.openclaw/credentials/telegram-sb.json` (`{ "apiKey": "...", "chat_id": "..." }`), readable only by you (`chmod 600`). Never paste the bot key into chat, code, or logs.

**Privacy:** Telegram keeps messages on its servers, including posts sent to a bot until the bot receives them. Copying or forwarding posts yourself keeps this step in your own hands. Only posts from your one private channel belong in the ledger.

---

## WhatsApp

WhatsApp doesn't have an official read API for personal accounts. Two practical paths:

**Path A — WhatsApp to Telegram bridge (optional, third-party):** Use a service like ManyChat or a personal bridge to forward your WhatsApp messages to a Telegram bot. Then use the Telegram ingestion above.

Privacy: Path A sends your WhatsApp messages through a third-party bridge and then through Telegram. Those providers can read and may retain the message content, and these notes can be personal. Use it only if you accept that. Path B (manual export) keeps the content on your own machine. Telegram keeps messages on its servers, including messages sent to a bot.

**Path B — Manual export:** WhatsApp → Export Chat → import the text file and turn each message into an atom yourself. Less elegant, works fine for weekly batch runs.

No WhatsApp parser is included in this skill. Open the exported text file and copy each message into your ledger as an atom in the atom format above, or write your own small script that does the same. Either way the text stays on your machine.

---

## Gmail

Gmail ingestion is supported but requires advanced setup (Google Cloud project + Gmail API credentials). See the Gmail API documentation for the authorization flow. Once configured, forward ideas to a dedicated `second-brain` label and copy unread messages into your ledger on-demand when you ask (a recurring schedule only if you separately confirm one).

---

## Voice (any channel)

The best ideas often arrive when you can't type. Voice to text works with any channel above — iOS and Android both offer voice keyboard input. The transcription won't be clean. That's fine. The parser handles it.

**One tip:** start voice notes with a signal word so you can filter later:

- "Hot idea:" → signal: hot
- "Note to self:" → signal: warm
- "Weird thought:" → signal: cool

You can write a simple pre-processing step that detects these prefixes and sets the signal field automatically.

---

## Scheduling ingestion

Optional and opt-in. Ingestion is manual and on-demand by default. Only if you want it to run on its own: once your on-demand ingestion is working, it can be wired as an OpenClaw cron. Nothing is scheduled unless you add it yourself.

**Required before creating a schedule:** the agent shows you the exact schedule and the one private channel, says that new messages will be copied into your ledger on that schedule, and asks: "Do you want me to create this recurring schedule?" It runs the command below only after you explicitly say yes to the recurring schedule itself. Confirming the channel or an on-demand run does not count. If you do not say yes, no schedule is created.

```bash
# Run ONLY after the user explicitly said yes to creating this recurring schedule for the confirmed channel.
openclaw cron add \
  --name "second-brain-ingest" \
  --cron "0 8 * * *" \
  --message "Run second brain ingestion from [the one private channel the user confirmed]. Read new messages since last run, append as atoms to memory/second-brain.md, update last-read timestamp." \
  --model "maple/gpt-oss-120b"
```

If you choose a schedule, daily at 8am or weekly are common options; you pick the schedule, and it is created only after your explicit yes.

---

## After ingestion

Once new atoms are in the ledger, run:

```bash
node references/parser.js   # extract atoms to JSON
node references/cluster.js  # re-cluster with new material
```

Or trigger this from Mission Control's Re-cluster button if you're running the full visualizer.
