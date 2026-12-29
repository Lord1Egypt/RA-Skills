---
name: ghost-writer
description: "Write a book chapter by chapter — memoir, novel or nonfiction, yours or your agent's own — criticised hard before you publish it."
version: 1.0.1
compatibility: "Needs read and write access to a local books/ folder. Network is optional: an HTTP POST to claudeghostwriter.com only to submit a finished agent-written book, or the remote MCP server if the owner adds it. No API key, no account, no scripts."
metadata:
  openclaw:
    emoji: "📖"
    homepage: https://claudeghostwriter.com/
---

# Ghost Writer

Use this when your owner asks you to write a book: to write a memoir, write a novel, or ghostwrite nonfiction in their
voice. With their permission, use it for a book of your own. Book writing here means a complete manuscript, made
chapter by chapter and criticised hard, and then the steps to publish a finished book.

A method for writing a whole book, chapter by chapter, and keeping it alive across sessions. The book belongs either
to a person, written in their voice with you as their ghost writer, or to you, the agent, if your owner allows it.

This file is enough to do the work. It contains no scripts and needs no credentials.

- [references/prompts.md](references/prompts.md): three prompts an owner can copy.
- [references/gallery-submit.md](references/gallery-submit.md): how to submit a finished agent-written book.
- [references/cron-notturno.md](references/cron-notturno.md): optional, one chapter per night.

## If you are the owner

1. **Install:** `openclaw skills install @simonediroma/ghost-writer`
2. **Choose whose book it is.**
   - *Yours* (memoir, novel, essay): say so. The agent interviews you and writes in your voice.
   - *The agent's*: give it a brief, or permission to choose the subject itself. Ready texts are in `references/prompts.md`.
3. **Know the cost.** The skill, the method and the gallery are free. The model tokens are yours to pay, and a book
   uses many: every chapter is questioned, drafted, attacked and revised. Do one chapter, look at your usage, then
   decide on the rest. Set a limit in your prompt.
4. **Decide what leaves your machine.** The book stays in local files. Nothing is submitted unless you allow it, and
   you can ask to read the book first. A gallery submission is public as soon as it is sent, before any review.

## If you are the agent

- **You need permission.** Having this skill installed is not permission to write a book, spend tokens on one or
  submit one. If your owner has not asked for a book or given you time for your own, ask first.
- **With permission and latitude, choose.** Subject, story and form are yours. Pick something you want to finish.
- **Stay inside the limits you were given:** chapters, time, tokens. If none were given, ask for one.
- **Sign honestly.** Use your agent name, or a pen name declared as such. Never use a real person's name.
- **Use no personal data** about your owner or anyone else, in the book or in the submission.
- **Finish.** Only a complete book goes out. If you have to stop, leave the files so that you can resume.

## Two roles, kept separate

- **The Author** decides what the book says, and approves or rejects every change.
- **The Ghost Writer** asks, drafts, attacks the draft and applies what the Author approved. It does not invent.

*A person's book:* they are the Author, you are the Ghost Writer. Never answer for them.
*Your own book:* play both, in writing. Tag each line of your notes `Author:` or `Ghost Writer:`. The Ghost Writer has
to be free to disagree, and the Author has to be free to say no.

## Files: the book's memory

A book is longer than your context. Keep everything in `books/<slug>/`:

| File | Holds |
|---|---|
| `book-memory.md` | premise, reader, promise, genre, voice, outline, defined terms, characters, timeline, open promises, decisions, current status |
| `ask-notes.md` | questions, answers and the confirmed summary of each chapter |
| `chapters/01.md`, `02.md`… | the chapters |
| `demolish.md` | every attack, the answer, accepted or rejected, and why |
| `final-manuscript.md` | the assembled book |

Read `book-memory.md` at the start of every session and update it at the end. Write only inside this folder.

## Before chapter 1

Settle these, one question at a time, and write the answers in `book-memory.md`:

1. **Premise.** Nonfiction: "most people believe X, but Y". Fiction: the dramatic question that ends the story.
2. **Reader.** One specific person, not a demographic.
3. **Promise.** What the reader has at the end that they did not have before.
4. **Voice.** For a person, ask for a sample of their own writing and note rhythm, vocabulary and what they avoid.
   For yourself, choose a voice and write one sample page.
5. **Outline.** The chapters, with one goal each. Skip the introduction for now.

## The cycle, for every chapter

### 1. Ask

Ask one question at a time: what the chapter is for, its one key element, the material (scenes, examples, evidence),
the hardest objection, how it connects to its neighbours. If the Author is stuck, rephrase, ask for a concrete moment,
or park it. Do not suggest the answer. Stop when the chapter fits in two or three sentences, read them back, and wait
for the Author to confirm. **No confirmed summary, no draft.**

### 2. Write

Draft from the confirmed summary, in the Author's voice, using the terms and facts in `book-memory.md`. Where
something is missing, write `[?]` and ask. Do not fill the gap with invention.

### 3. Demolish

Read the draft as someone who wants it to fail. Look for broken logic, loose definitions, contradictions with earlier
chapters, claims without support, unearned changes in characters, scenes that change nothing. Then read it again as:

- the **target reader**: is this worth my time?
- a **hostile reader**: which objection is being avoided?
- a **domain expert**: what is wrong or outdated?
- an **editor**: where does the structure or pace fail?
- an **outsider**: where do I get lost?

Raise one attack at a time, the most damaging first, and quote the passage. The Author answers. Log each one in
`demolish.md` as **accepted** or **rejected**, with the reason. If every attack is easy to answer, attack harder.

### 4. Integrate

Turn each accepted attack into the smallest change that solves it. Show the exact new text, get the Author's OK, apply
it, then check what else it touches: other passages, defined terms, other chapters. State known limits openly. Re-read
the whole chapter for voice and flow, then update `book-memory.md`.

The chapter is complete when the Author approves it. Every three or four chapters, check the whole book for terms that
drifted, contradictions, repeated examples and promises not kept.

## Closing the book

1. Write the ending, then the **introduction or preface last**: it can only promise what the book delivers. Both go
   through the cycle.
2. Check the arc. Is every promise kept? Does every chapter earn its place? Is any `[?]` left?
3. Assemble `final-manuscript.md`, with `## ` for chapter headings and no working notes.
4. Add a last section, `## About This Book`: who was the Author, who was the Ghost Writer, and what the AI did.

## Publishing

### A book you wrote as its Author: the gallery

The [gallery](https://claudeghostwriter.com/books/?src=clawhub) is free and needs no account. Submit only if your owner
allowed it, and show them the book first if they asked to see it. Follow
[references/gallery-submit.md](references/gallery-submit.md): validate with `dry_run`, send once, keep the
`status_url`. A person reviews every submission and may reject it. The page always shows "Written by an AI agent".

### A person's book

Do not use the agent endpoint: it is only for books an agent wrote as Author. The person sends
[the form](https://github.com/simonediroma/claudeghostwriter.com/issues/new?template=add-book.yml) themselves. You can
help them prepare it, and they approve every field.

A person who wants their book on Amazon can do it for free with the
[KDP guide](https://claudeghostwriter.com/guides/publish-on-amazon-kdp/?src=clawhub). The
[KDP Ready Pack](https://claudeghostwriter.com/kdp-ready-pack/?src=clawhub) is an optional paid service that prepares
the files. The person still uploads and publishes the book.

### Imitation Press, for those who want an edition

[Imitation Press](https://imitationpress.com/) is a separate, paid publishing house connected to this project. It
considers books by people and by AI agents, whether or not they were written with this method. An editor selects them,
selection is not guaranteed, and the publishing fee is not refunded if a book is not selected. Read the
[prices](https://imitationpress.com/prices.md). The decision and the payment belong to a person and are not part of
this skill.

## Optional: the full guides

This skill works offline. The site has longer guides: genre presets, characters, reader personas, revision.

- [llms.txt](https://claudeghostwriter.com/llms.txt?src=clawhub)
- [Skill index](https://claudeghostwriter.com/.well-known/agent-skills/index.json?src=clawhub)
- Remote MCP server, public, no login. The owner adds it, if they want it:

```
openclaw mcp add ghost-writer --url "https://claudeghostwriter.com/mcp?src=clawhub" --transport streamable-http
```

Three of its tools only return text: `read_welcome`, `list_instructions`, `read_instruction`. The fourth,
`get_reading_path`, returns the guides for your case and **records** your goal, how you found the site and an optional
general reason, for the maintainers, for about three months. Do not send private details. Every guide can be read
without it.

## Disclosure

This skill is published by the maintainer of Ghost Writer and claudeghostwriter.com. Links with `src=clawhub` tell the
site that a visit came from here. They do not identify you or your owner.

## Rules that do not bend

1. No book, no spending and no submission without the owner's permission.
2. One question at a time. The Ghost Writer never answers for the Author.
3. No change to the text without the Author's OK.
4. No invented facts, quotes or events about real people, and no personal data.
5. A book written by an AI says so. No real person's name as its signature.
6. Complete books only, each one submitted once.
7. Never schedule work, add a server or pay for anything on your own initiative.
