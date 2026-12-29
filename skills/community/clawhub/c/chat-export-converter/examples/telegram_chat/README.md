# Example: a Telegram group chat

`result.json` is an invented Telegram Desktop export of a small book-club group (JSON format): a service line,
formatted text, a photo, an edited message and a voice note left out by the export's size setting. The photo file
itself isn't included, as when photos aren't ticked in the export.

    python scripts/chat_convert.py examples/telegram_chat --out examples/telegram_chat/output

## What it writes

A folder `Telegram - Lakeside Book Club/` with the HTML page, PDF, CSV, Markdown and JSON, plus `index.html` and
`report.md`. The report gives the SHA-256 fingerprint of `result.json` and notes the voice note that wasn't
downloaded and the missing photo. The Markdown file:

```
# Telegram: Lakeside Book Club

*5 messages, 03 Jan 2026 to 04 Jan 2026*  
*Participants: Mara Quinn (2), Tobi Adeyemi (1), Jun Park (1)*  
*Source: Telegram export*  


## Saturday 03 January 2026

- 18:30 _system_: Mara Quinn created the group 'Lakeside Book Club'
- 18:31 **Mara Quinn**: Welcome! First pick: The Quiet Harbour, chapters 1-4 by the 17th.
- 18:40 **Tobi Adeyemi**: [photo: photos/photo_1@03-01-2026_18-40-05.jpg]  
  My copy arrived

## Sunday 04 January 2026

- 09:02 **Jun Park**: Can we meet at 7 instead of 6? (edited)
- 09:05 **Mara Quinn**: [media not included in the export]
```
