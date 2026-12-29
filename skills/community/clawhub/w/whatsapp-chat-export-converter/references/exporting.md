# Exporting a WhatsApp chat

## iPhone

1. Open the chat (or group), tap the name at the top.
2. Scroll down and tap Export Chat.
3. If the chat has media, choose With all media, With selected media..., or Without media.
4. Save to Files, AirDrop to a Mac, or email it. The result is a `.zip` named "WhatsApp Chat - Name.zip" holding
   `_chat.txt` and the media files.

## Android

1. Open the chat, tap More options (three dots), More, Export chat.
2. Tap Without media or Include media.
3. Share to Google Drive, email or Files. The result is "WhatsApp Chat with Name.txt" plus media files (often as a
   `.zip` when saved to Drive).

## Limits and gaps

- Exports are capped. WhatsApp's help pages don't give a figure, but caps of about 10,000 recent messages with media
  and 40,000 without are widely reported. Older messages beyond the cap aren't included; exporting without media
  gets the most text.
- Email attachments are limited in size, so a big chat with media may fail by email; save to Files or Drive.
- Not included: reactions on many versions, polls' votes, call history, read receipts, view-once media (Android
  writes it as "null"; the converter shows `[view-once media]`), and messages that disappeared before the export.
- In the PDF only JPEG photos are printed; PNG, WebP, GIF and HEIC files appear as `[photo: name]` labels (the HTML
  shows PNG, WebP and GIF).
- The date format follows the phone's region settings at export time, which is why the same chat can export as
  14/02/2025 on one phone and 2/14/25 on another.
- Large media (long videos) may be left out of an export even with media attached; the report counts attachments named in the chat but missing from the files.

## Using an export as evidence

An export is a plain-text copy made on a phone; it can be edited before anyone else sees it, so courts and
tribunals often want more than the export alone. Good practice:

- Keep the original `.zip` exactly as exported, and note when and on which phone it was made.
- Record its SHA-256 (the report shows it) so you can show later that the file hasn't changed.
- Keep the phone itself, or screenshots of the key messages showing the contact's number.
- Ask a lawyer what their court or tribunal expects; this skill produces readable copies, not certified records.
