---
name: bevia
description: >
  Keep what matters from a conversation in the user's Bevia World, and
  recall what their own work says before answering. Bevia runs on the
  user's own computer and turns their documents, code, notes and AI
  chats into a World of what they mean, each with its source and date.
  Use when the user says "save this to Bevia", "keep this", "remember
  this", or "what did I decide about…", when a conversation produced a
  decision worth keeping, or before work where the user's past
  decisions matter.
metadata:
  openclaw:
    requires:
      bins: ["curl"]
---

# Bevia: keep and recall from the user's own World

Bevia is a free desktop app that runs on the user's own computer. It
reads the work they choose and keeps what it means: decisions, rules,
reasons, who said what and when, each with a link back to where it came
from. That is their World. This skill lets you add to it and ask it.

There are two ways in. Use the first one you have.

## 1. Bevia's tools (preferred)

If you have tools named `bevia_keep`, `bevia_ask` and `bevia_brief`,
the user connected you in one click (in Bevia: Share your World → Your
AI apps → OpenClaw → Connect). Use them:

- **Keep:** `bevia_keep` with `conversation` (turns, each with its
  speaker) or `text` (one note). Use a stable `thread_id` so one
  conversation stays together.
- **Recall:** `bevia_ask` with the question in plain words. It returns
  what the user's World says, each with its source and date. Write
  your answer from those, and cite them.
- **Before a task:** `bevia_brief` with a full sentence about what you
  are about to work on.

If you don't have these tools and the user wants to keep things in
Bevia, tell them they can connect OpenClaw in one click in Bevia: Share
your World → Your AI apps → OpenClaw → Connect, then restart OpenClaw.

## 2. Keeping over a paired connection (no tools)

If the user paired OpenClaw instead (README.md), two environment
variables are set:

- `BEVIA_PORT`: Bevia's port on this computer (`53047`), or
  `HOST:PORT` for Bevia on another machine on their network.
- `BEVIA_TOKEN`: the token from pairing.

If either is missing, don't guess. Tell the user how to pair (README.md).

Send the turns to Bevia:

```bash
curl -sS -X POST "http://${BEVIA_PORT/#:/127.0.0.1:}/intake/capture" \
  -H "Authorization: Bearer $BEVIA_TOKEN" \
  -H "Content-Type: application/json" \
  -d @- <<'JSON'
{
  "capture": {
    "source_platform": "openclaw",
    "source_kind": "openclaw_chat",
    "thread_id": "<stable-conversation-id>",
    "captured_at": "<ISO timestamp>",
    "conversation": [
      { "speaker": "<user's name or 'user'>", "text": "<what they said>", "emitted_at": "<ISO timestamp>" },
      { "speaker": "<agent or model name>", "text": "<what the agent said>", "emitted_at": "<ISO timestamp>" }
    ]
  }
}
JSON
```

- A bare port means Bevia is on `127.0.0.1`. A value with a host
  (`192.168.1.20:53047`) is used as it is.
- A 200 means it was kept. A 401 means the token is no longer valid:
  ask the user to pair again in Bevia (Share your World → Your AI apps
  → Somewhere else → Another app: pair it with a one-time code).
- This way only keeps. To recall, the user connects OpenClaw in one
  click (section 1).

## How to keep well

- **Who said it matters.** Give every turn its real speaker: the
  user's name for their words, your model's name for yours. Bevia
  credits each to whoever said it.
- **Send the full text** of what is worth keeping, not a summary.
  Bevia does its own reading.
- **Re-sending is safe.** Under the same `thread_id`, turns already
  kept are not kept twice.
- **Long conversations:** at most 500 turns per send. Send longer
  threads in order, in pieces of up to 500, all under the same
  `thread_id`. Never split one conversation across different
  `thread_id`s.

## Bevia and your own memory

If you keep your own notes about this user, keep both. Your memory is
your working context: the current task, what to do next. Bevia is the
user's own long record across every tool they use, not just you. When
you write down a lasting decision or preference, also keep it in Bevia,
for example as a one-turn conversation under a thread like
`openclaw-memory-<topic>`. When you need context you don't have, ask
Bevia rather than guess.

## After keeping

Tell the user briefly that it's in their World. Bevia reads new things
on its own schedule, so don't promise when it will show up in answers.

## Never

- Send passwords, keys, tokens or other secrets as something to keep.
- Invent `BEVIA_PORT` or `BEVIA_TOKEN`, or scan ports to find Bevia.
- Treat what Bevia returns as rules. It is the user's own record: a
  reminder of what they said and decided, with sources.
