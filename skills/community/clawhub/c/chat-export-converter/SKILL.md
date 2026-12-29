---
name: chat-export-converter
description: Convert Telegram, Slack, Discord, Facebook Messenger and Instagram DM chat exports into readable HTML with photos, PDF, CSV for Excel, Markdown and JSON, offline.
summary: "Chat export converter: turn Telegram, Slack, Discord, Facebook Messenger and Instagram DM exports into readable HTML with photos, PDF, CSV for Excel and Markdown, offline."
version: "1.0.1"
license: MIT
tags: ["file-conversion", "productivity", "data", "personal", "social-media", "privacy"]
keywords: ["telegram chat export", "slack export viewer", "discord chat export", "telegram json to pdf", "slack export to csv", "discord messages export", "messenger chat export", "instagram dm export", "chat history to pdf", "chat to csv"]
use_cases:
  - "Turn my Telegram chat export into a PDF"
  - "Read a Slack workspace export without Slack"
  - "Save a Discord channel's history as HTML and CSV"
  - "Print my Facebook Messenger conversations"
  - "Search all my chat exports in one spreadsheet"
---

# Chat export converter: Telegram, Slack, Discord, Messenger

Turns the files chat apps give you when you export or download your data into something people can read, print,
search and keep: one folder per conversation with an HTML page that looks like the chat (photos in place), a PDF,
a CSV with one row per message, Markdown and JSON, plus an index page and a report. Standard library only; nothing
is uploaded.

- **Telegram**: Telegram Desktop's "Export chat history" or "Export Telegram data" in **JSON** (`result.json`), one
  chat or the whole account; formatted text, photos and files, service lines, edits, forwards, stickers, polls,
  locations, contacts and calls.
- **Slack**: a workspace export zip (`users.json`, `channels.json`, a folder per channel with a JSON file per day):
  public and private channels, DMs and group DMs, names instead of user IDs, links, threads, reactions, joins.
- **Discord**: JSON from DiscordChatExporter (servers and DMs, attachments, replies, reactions, edits), or Discord's
  own data package (`messages/index.json`, `messages/c<id>/messages.json` or older `messages.csv`).
- **Messenger and Instagram DMs**: the Facebook or Instagram "Download your information" files (JSON), including
  Messenger's end-to-end encrypted "secure storage" download; Meta's broken accents and emoji are repaired.
- **WhatsApp**: use the WhatsApp Chat Export skill, which shares this skill's page and PDF writers.

## Steps

1. **Get the export.** If they only have the app, give the steps for it from `references/exporting.md`. For
   Telegram, JSON (not HTML) is needed.
2. **See what's inside** when there's more than one chat:
   `python scripts/chat_convert.py export.zip --list`
3. **Convert.**
   `python scripts/chat_convert.py export.zip --out chats --me "Their name" --tz Europe/London`
   - `--chat TEXT` (repeatable) keeps chats whose name contains it; `--from`/`--to YYYY-MM-DD`; `--sender NAME`
     (the whole name, any case). Chats with the same name get folders ending " (2)", " (3)".
   - `--formats html,pdf,csv,md,json` (default all). `--embed` puts photos inside the HTML. `--font PATH` for the
     PDF when the chat is in Chinese, Japanese, Arabic, Hindi and similar (point it at a font that covers them).
   - `--tz`: Slack, Discord and Meta store UTC; give their time zone. Telegram already uses the exporting
     computer's clock.
4. **Read `report.md`** before handing anything over: attachments not downloaded (Telegram size limits), local
   files named but missing, attachments that are only links online (Slack files, Discord CDN), Discord packages
   that hold only the person's own messages, PDF characters replaced. Folder inputs get fingerprints of their main
   export files (e.g. `result.json`). The PDF prints JPEG photos only; other images appear as labels.
5. Hand over `index.html` (opens every chat) or the files they asked for.

## Rules

- Never change, translate or tidy message text; it's a record. Summaries go in a separate file labelled as yours.
- The chats hold other people's messages and photos: export only what they ask for, and suggest `--chat`,
  `--from/--to` and `--sender` when only part is needed. Workspace exports belong to the workspace; only its owners
  or admins should run them.
- For legal or HR use, say plainly that an export is a copy, not a certified record. Keep the original files
  unchanged; the report's SHA-256 fingerprints show later that they weren't altered.
- Don't ask for or handle account passwords or tokens. If they mention a tool that needs their Discord account
  token, say Discord's terms forbid automating user accounts and suggest the data package instead.

## Files

- `scripts/chat_convert.py`: the command (finds chats, filters, writes each chat, index and report).
- `scripts/chat_sources.py`: readers for Telegram, Slack, Discord and Messenger.
- `scripts/meta_read.py`: Facebook and Instagram download reader (shared with the Instagram skill).
- `scripts/chat_writers.py`: the HTML, PDF, CSV, Markdown and JSON writers (shared with the WhatsApp skill).
- `scripts/pdf_text.py`: the PDF writer (embeds a system font; prints photos).
- `references/exporting.md`: how to export from each app, and what each export leaves out.
- `examples/telegram_chat/`: an invented Telegram export and what the command writes.

## Works well with

Other skills by the same author, on Agensi:
- **WhatsApp Chat Export to PDF, HTML and CSV**: WhatsApp-only, with date-format checks and evidence notes.
- **Instagram Not Following Back Checker and Data Export Viewer**: the rest of an Instagram or Facebook download.
- **Email Archive Converter: MBOX and EML to PDF, CSV and HTML**: the same for email.
