---
name: lineport-highlevel-setup
description: Help users install LinePort from the HighLevel Marketplace, pair their Mac Messages app, configure iMessage and SMS forwarding, and reply through LinePort in HighLevel Conversations.
---

# LinePort setup for HighLevel

[LinePort](https://lineport.app) connects selected 1:1 conversations between Messages on a Mac and HighLevel Conversations. Built by [Moosh Works](https://mooshworks.com). Support: [(423) 497-0505](tel:+14234970505) or `support@lineport.app`.

## Quick start

1. Check [LinePort](https://lineport.app) and [LinePort Support](https://lineport.app/support) before starting.
2. Install LinePort from the HighLevel Marketplace onto one business sub-account (`https://lineport.app/install`). One paired Mac serves one business account.
3. On the Mac signed into **Messages**, download LinePort from the HighLevel setup page and move it to **Applications**.
4. In the HighLevel setup page, click **Open LinePort to pair** (or copy the 24-hour single-use pairing code into the LinePort menu-bar app).
5. Grant **Full Disk Access** in **System Settings → Privacy & Security → Full Disk Access**, then quit and reopen LinePort.
6. Approve **Automation** for **Messages** (`Allow Messages` in the LinePort menu) and wait for **Online**.
7. Open **Connect conversations** in the LinePort menu to link 1:1 threads to HighLevel contacts.

## Choosing LinePort in HighLevel Conversations

When a HighLevel sub-account has no HighLevel phone number attached, the conversation composer defaults to **SMS** and shows **No Phone Number Added**.

1. Open **Conversations** in the sub-account where LinePort is installed and select the contact.
2. Open the channel selector at the bottom of the composer.
3. Change **SMS** to **LinePort**, write your 1:1 reply, and send.

If **LinePort** is missing from the channel list, check **Settings → Conversation Providers** in that sub-account to confirm LinePort is installed.

## Routing and messaging rules

- Phone-number sends use iMessage when reachable, or green SMS when **Text Message Forwarding** is enabled on the iPhone (`Settings → Apps → Messages → Text Message Forwarding`) for the paired Mac.
- Email handles (Apple Account) are iMessage-only.
- To choose the default number for new conversations on the Mac, open **Messages → Settings → iMessage** and set **Start new conversations from**. Existing threads can keep their prior sending identity; LinePort cannot force a different sending alias per reply on an existing thread.
- LinePort supports human-written 1:1 replies only. Automated workflow blasts, bulk campaigns, and group iMessage chats are blocked or skipped.
- Attachments (up to five files, 5 MB each) support `JPEG`, `PNG`, `GIF`, `WebP`, `HEIC`, `HEIF`, `PDF`, `MP4`, and `M4A`, `MP3`, or `WAV` audio. Text and files send separately.
