# Exporting chats from each app

Menu names move between app versions; these are the usual routes.

## Telegram

Only **Telegram Desktop** (Windows, macOS, Linux) exports; the phone apps and the "lite" macOS app don't.

- One chat: open it, the three-dot menu, **Export chat history**.
- Everything: **Settings > Advanced > Export Telegram data**.
- Choose **Machine-readable JSON** as the format (HTML exports can't be read here). Tick photos and files if they
  should appear, and raise the size limit if videos matter; files over the limit ("File not included" or "File
  exceeds maximum size") are counted in the report as not downloaded. Polls (with vote counts), locations, shared
  contacts and call details are written as text lines; deleted accounts show as "Deleted account".

The export is a folder with `result.json` and subfolders for media. Pass the folder (or a zip of it).
Times are those of the computer that exported.

## Slack

Exports are run by workspace **owners or admins**: Workspace settings, **Import/Export Data**, **Export**.

- Every plan can export **public channels**.
- **Business+** and **Enterprise** plans can also export private channels and DMs (Business+ owners apply for it).
- The zip holds `users.json`, `channels.json` (plus `groups.json`, `dms.json`, `mpims.json` when included) and a
  folder per conversation with one JSON file per day. Files are links back to Slack, not the files themselves
  (the link is kept in the attachments column); deleted files can't be fetched, and deleted messages show as
  "(deleted message)".
- Retention settings decide what's left: messages already deleted by a retention policy aren't exported.

Times are stored in UTC; pass `--tz`.

## Discord

Discord has no "export this channel" button.

- **Your data package**: User Settings, **Data & Privacy**, **Request all of my data**. It arrives by email (Discord
  says it can take up to 30 days) and holds **only your own messages**, one folder per channel or DM, with
  `messages/index.json` naming them.
- **DiscordChatExporter** (a free third-party program) writes full channel history as JSON. Choose the JSON format
  and "Download assets" to keep attachments. Using it with a bot in a server you run is fine; using it with your
  own account's token is automating a user account, which Discord's terms forbid.

## Facebook Messenger and Instagram DMs

Accounts Center, **Your information and permissions**, **Download your information**, choose the profile, tick
**Messages**, format **JSON**. Big downloads come in parts; pass every part.

End-to-end encrypted Messenger chats aren't in that download. In Messenger: Settings, **Privacy & safety**,
**End-to-end encrypted chats**, **Message storage**, **Download secure storage data**.

Times are stored in UTC; pass `--tz`.

## WhatsApp

WhatsApp exports are read by the WhatsApp Chat Export skill (same pages and PDFs, plus date-order checks and
evidence notes).

## Using an export as evidence

An export is a copy made by the app, not a certified record. Keep the original download unchanged. The report gives
each input file's SHA-256 fingerprint so anyone can later check it's the same file. For a folder input it
fingerprints the main export files the chats came from (such as `result.json`), not every media file; zip the
folder and pass the zip for one fingerprint of everything.
