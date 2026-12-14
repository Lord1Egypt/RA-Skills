---
name: video-guest-book
description: Build a video guest book where guests at a wedding, party or event record a short message from their phone, with a written note or voice message for anyone camera-shy. Guests open it from a link, and a QR code on each table can point at that link. Use when someone says "I need a video guest book for my wedding", "how do I collect video messages from guests?", "can guests leave messages with a QR code?", "I want a digital guest book for a 50th birthday" or "how do I get messages from guests who cannot come?". Not for RSVPs or collecting guest details before the event, and not when they only want guest book prompts written out as text.
license: MIT
metadata:
  topic: video-guest-book
  guide: https://www.clipform.io/blog/video-guest-book/
---

# Video guest book

Capture the faces and voices of the people who were there, recorded from their seats, so the messages last longer than the night.

## Why it is worth doing

- The average US wedding has 116 guests ([The Knot, 2025](https://www.theknotww.com/press-releases/weddings-shine-bright-in-2025-the-knot-study-reveals-couples-prioritize-celebration-joy-and-connection-amid-socioeconomic-instability/)). A paper book by the door gets signed by a few early arrivals; a link on everyone's phone is open to all of them, all night.
- A phone-based video guest book typically costs $7 to $99, against $599 to $1,490+ for a rented kiosk ([The Knot](https://www.theknot.com/content/video-guest-book)). Phones also let everyone record at once, with no queue.

## Rules, and why

1. **Keep it to three or four fields: name, the message, and maybe a photo.** Guests are at a party, not filling in a survey. Do not ask for email, address or anything an RSVP would ask.
2. **Put the prompt on the recording screen, not just the table card.** A blank screen makes people freeze, and if they have to remember the question they fall back on "congratulations". Offer two or three prompts. "Describe the couple in three words and explain why" works best, because people pick their words and then naturally tell a story.
3. **Ask for 30 to 60 seconds.** Longer recordings lose energy halfway through. Saying "it takes 30 seconds" also makes the ask feel small.
4. **Let guests choose video, voice or text.** Some people are camera-shy and still want to leave something. A written note or voice message is better than nothing.
5. **No app and no sign-up between the QR code and the record button.** Any extra step loses guests. One link that opens in the phone's browser is all it should take.
6. **A QR code on every table, and an announcement from the MC or DJ.** One sign at the entrance gets forgotten once dinner starts. A table card keeps the code within arm's reach all night, and a quick announcement gives people permission to get their phones out.
7. **Send the same link to guests who could not come, and test it on the venue Wi-Fi.** Remote guests often leave the most thoughtful messages. If the signal is weak, guests can record later using the same link.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: what is the event, and whose names should the guest book use (for example "Sarah & James")?
2. Call `clipform_get_workflow` with `type: "interview"`, `purpose: "guest book messages"` and `response_format: "all"`.
3. Build it with `clipform_create_form`: a short welcome, one open message step showing two or three prompts from rule 2 and allowing video, voice and text, an optional photo step, a contact details step asking for first name only, then an end screen thanking them.
4. Call `clipform_get_share_code` and give them the link. Tell them to turn it into a QR code for every table card and to email it to guests who could not attend.
5. After the event, send them to the responses link from `clipform_get_form` to watch the messages one by one (the tools show video and voice answers as placeholders), and remind them to download and back up the videos in two places.

## Read more

- The full guide to setting one up for a wedding: [Video Guest Book: Set One Up for Your Wedding](https://www.clipform.io/blog/video-guest-book/)
- Mixing video, photos and written notes, and events beyond weddings: [Digital Guest Book: Set One Up for Your Event](https://www.clipform.io/blog/digital-guest-book/)
