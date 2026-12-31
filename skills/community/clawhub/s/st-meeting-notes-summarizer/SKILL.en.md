---
name: meeting-notes-summarizer
description: "Meeting notes, transcript parsing and action items from a Russian meeting. Use when a recording or transcript of a call, stand-up or review is provided. Keywords: meeting notes, minutes, transcript, action items, decisions."
license: MIT
---

# Meeting Notes RU

Splits a Russian meeting (text or audio) into four slices: **decisions**,
**tasks with owners and deadlines**, **risks**, **open questions**.
Returns Markdown and JSON.

## When to use

- A recording or transcript of a call, stand-up or review is provided.
- The request is "make notes", "what was decided", "who owes what by when".
- Audio of a Russian meeting is provided (ogg, mp3, m4a, wav).
- Tasks from the conversation must be entered into a tracker or CRM.

## How to use

```bash
python3 scripts/meeting_notes_cli.py --text transcript.txt --out ./notes
python3 scripts/meeting_notes_cli.py --demo
```

Output in `./notes`: `notes.md`, `notes.json`, `transcript.txt`.

## Rules

- Never invent owners, deadlines or amounts.
- The speaker is not automatically the responsible person.
- Names, dates and amounts are verified against the transcript.

## Mode “meeting-agenda”

Раньше это был отдельный навык, теперь — режим навыка «meeting-notes-summarizer».

Что делает: Собирает таймингованную повестку встречи: пункты, минуты, перерывы, бюджет времени. Keywords: повестка, тайминг, минуты, встреча.

Запуск: `python3 scripts/meeting_agenda.py --demo` (файл лежит в этом же навыке).

## Mode “interview-notes”

Раньше это был отдельный навык, теперь — режим навыка «meeting-notes-summarizer».

Что делает: Разбирает запись интервью на вопросы и ответы, выделяет цитаты и задачи. Keywords: интервью, заметки, цитаты, задачи.

Запуск: `python3 scripts/interview_notes.py --demo` (файл лежит в этом же навыке).

## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** no network calls by default (`network: false`); `--audio` mode calls the ASR service only when the address is explicitly given via `--asr-url` or `MEETING_NOTES_ASR_URL` — an opt-in, like video-studio;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
