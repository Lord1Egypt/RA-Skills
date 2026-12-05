---
name: voiceport-highlevel-setup
description: Help users connect Google Voice to HighLevel Conversations with the VoicePort Chrome extension, pair sub-accounts, review unmatched numbers, and import Google Takeout history.
---

# VoicePort setup for HighLevel

[VoicePort](https://voiceport.app) connects a Google Voice number to HighLevel Conversations for 1:1 texts and photos via Chrome on Windows or Mac, and imports Google Takeout history with contacts matched first. Built by [Moosh Works](https://mooshworks.com). Support: [(423) 497-0505](tel:+14234970505) or `support@voiceport.app`.

## Quick start

1. Check [VoicePort](https://voiceport.app) and [VoicePort Support](https://voiceport.app/support) before starting.
2. Install VoicePort on your HighLevel sub-account from the HighLevel Marketplace to generate a 24-hour pairing code.
3. Install the VoicePort Chrome extension in Chrome, Edge, Brave, or Arc on Windows or Mac, open the side panel, and paste the pairing code.
4. Keep `https://voice.google.com` signed in inside Chrome on that computer for live inbound sync, mobile outbound sync, and 1:1 HighLevel replies.
5. Open the **Bridge** tab and approve, link, or ignore unrecognized senders in **Review first** before contacts are created in HighLevel.

## Google Takeout history import

1. Export `Voice` and `Contacts` as a `.zip` archive from [Google Takeout](https://takeout.google.com/settings/takeout/custom/voice,contacts).
2. Keep your HighLevel sub-account tab open so **Pause Guard** can pause published workflows and Conversation AI agents during SMS backfill and restore them afterward.
3. Open the **History Import** tab in the VoicePort side panel and select your `takeout-*.zip` archive.
4. Decide whether to leave **Auto-sort unmatched threads after scanning** checked, or clear that box before choosing the `.zip` file to keep all archive text off TypeSafe prior to HighLevel upload.
5. Historical Group MMS threads import as linked Contact Notes on matched participants. After porting a US or Canada number to LeadConnector (LC Phone), open the **Groups** tab with your HighLevel tab active to create eligible 2 to 9 person native group conversations without sending outbound texts.

## Operational rules

- VoicePort handles 1:1 Conversations replies only; workflow blasts and bulk campaigns are blocked.
- Live group chats are skipped during sync because HighLevel's public Conversations API accepts 1:1 threads only.
- Google account passwords and browser session cookies stay inside Chrome and are not sent to VoicePort servers.
- To revoke access, click **Disconnect** in the side panel or uninstall VoicePort from the HighLevel sub-account.
