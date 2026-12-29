# Optional: one chapter per night

**For the owner.** This is off by default. The skill never creates a schedule, and the agent must not create one on its
own. If you want it, you run the command below.

## Know the cost first

Each run is a full agent turn that you pay for: it reads the book's memory, asks, drafts, attacks the draft and revises
it. Later chapters cost more, because there is more to read. Write one chapter by hand first, look at your usage,
multiply by the number of chapters, then decide.

## When it fits

- **The agent's own book:** yes. It plays both roles in its notes.
- **Your book:** only for chapters whose summary you have already confirmed. The agent cannot interview you while you
  sleep and must not answer for you. The draft waits for your approval in the morning.

## How it works

The files in `books/<slug>/` are the state. Every run starts from a fresh session, reads `book-memory.md`, does one
chapter and stops. If a run fails, the next one resumes from the files.

## The command

Change the slug, the time, the time zone and the chapter limit. The Gateway must be running, and creating a job needs
admin rights on it.

```
openclaw automations create "30 2 * * *" \
  "Use the ghost-writer skill. Continue the book in books/[slug]/. Read book-memory.md first. If the status is complete, or [8] chapters exist, write nothing and say so. Otherwise take the next chapter, and only that one, through Ask, Write, Demolish, Integrate. Save the files and update book-memory.md. Submit nothing. Use no personal data. Finish with a short report: chapter, word count, the strongest attack and how it was answered, what comes next." \
  --name "Ghost Writer night chapter" \
  --tz "Europe/Rome" \
  --session isolated \
  --announce \
  --delivery-target owner
```

`openclaw cron` is the same command. The report goes to your direct messages when the run ends.

## Watch it and stop it

```
openclaw automations list
openclaw automations disable <job-id>
openclaw automations remove <job-id>
```

The job does not stop by itself when the book is finished: each further run still costs a short turn. Remove it when the
report says the book is complete.

The night run never submits. Read the book, then decide.
