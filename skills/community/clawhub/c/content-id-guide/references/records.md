# Private records, earnings and handoffs

Use this page when artists/creators ask for a record, when a roster is involved, or when an earlier case resumes. A single answer can end the conversation.

Before taking an attachment or writing case details in chat, establish who can see the current conversation and intended destination. Ask for a redacted line with names, IDs, contact details and exact earnings covered. In a shared or unknown channel, offer a blank recap to fill in locally. The default OpenClaw storage engine retains conversation transcripts, and people with filesystem access can read them. Redaction after posting cannot remove earlier chat or host copies. [OpenClaw transcript storage](https://docs.openclaw.ai/gateway/security/secrets-and-storage)

Jump to [the recap](#what-to-give-the-person), [platform checks](#where-to-check-the-case), [resuming a case](#build-and-resume-it), [the v1.0 fields](#compatibility-with-the-published-field-guides), or [the batch header](#minimal-batch-intake).

## What to give the person

When the recipient and audience are verified, adapt this hypothetical recap to the facts they checked. Keep a rehearsal explicitly labeled wherever it is shared.

> Hypothetical recap. Suppose Studio showed claim 52 as “Released” and claim 64 still active on another part of the same video. A December statement adjustment for 52 would leave the deposit unconfirmed. The next check would be the current status of claim 64.

Include the work, exact notice label, territory if known, latest confirmed event, who acts next and the open question. State what waiting changes when verified. Give dates with the month named and cite the applicable official passage beside each rule. Put the access date and section with the link. If artists/creators ask for one sentence, use one. A manager can receive a roster summary only for cases they can access.

For each fact someone will rely on, record the source and when it was checked. Use plain wording such as “you checked in Studio today,” “shown in Monday’s notice,” or “awaiting the distributor’s confirmation.” An authorized manager can verify only the cases they can access. Ask for one missing line at a time. If the official account, designated decision notice and payer disagree, record what each says and who can resolve it. A public policy check never changes an account fact to confirmed.

## Where to check the case

Use the row for the decision at hand. Send the person to the official app or site they already use. They keep their login and can read back just the relevant line.

| Where the issue arose | What artists/creators or their authorized manager verify |
|---|---|
| YouTube | Open the affected upload in Studio, then **Content → Restrictions → See details**. Match the claim and segment. Check channel standing separately if the question concerns a strike. [Content ID claim details](https://support.google.com/youtube/answer/6013276?hl=en) · [Copyright strike status](https://support.google.com/youtube/answer/2814000?hl=en) |
| Spotify music | Open the exact release or track for the relevant market. Check the profile in Spotify for Artists. For an unexplained removal, ask the delivering label or distributor for its record. For a payment, check the rightsholder or payer’s statement for the relevant period. [Profile mix-ups](https://support.spotify.com/us/artists/article/music-mixed-up-with-another-artist/) · [Unexpected removal](https://support.spotify.com/us/artists/article/music-unexpectedly-removed-from-spotify/) · [Royalty payment routes](https://support.spotify.com/us/artists/article/understanding-spotify-royalties/) |
| Spotify podcast | Check the episode and its decision email in the account used for the show. Spotify documents an episode-specific email link for appealing a video block. Confirm the decision, relevant market and actual playback separately. [Blocked video episodes](https://support.spotify.com/us/creators/article/video-episode-blocked/) |
| Facebook or Instagram | Open the affected post and that account’s notification. Check each copy of a crosspost separately. When the decision belongs to a rights owner, ask the authorized Rights Manager operator to verify the match and action in their account. [Meta removal notifications](https://www.meta.com/help/policies/3234337743488413/) · [Rights Manager actions](https://business.facebook.com/business/protecting-businesses) |
| TikTok | Open the affected post and read the reason shown. For a removed original sound, first establish who uploaded it and which reused posts are affected. For formal removal, check the account’s notification and current policy for its region. [TikTok copyright policy](https://t.tiktok.com/legal/page/global/copyright-policy/en?lang=en) |
| RightsFlow correspondence | Read the issuer, work, period and account reference on the original document privately. Verify through the contracting organization or its documented successor. A video claim concerning the same recording still needs its own check on the video platform. [YouTube’s RightsFlow acquisition announcement](https://blog.youtube/news-and-events/easier-copyright-management-on-youtube/) |

## Build and resume it

1. Use a private account alias, product, local case reference and platform claim ID if confirmed. A recording, title, claimant or ISRC alone cannot identify a case. An unclear digit stays unclear. Preserve the source event ID if available, event time if known and when it was observed.
2. Read back anything that changes a deadline, payment, legal exposure or decision. Mark facts as confirmed, awaiting confirmation, unknown or inapplicable. A photographed heading may establish an action even if the reason is cropped. When a source and dashboard disagree, retain both observations and check the authority responsible for that event.
3. Apply an event once. A later delivery of an old opening notice leaves a released case closed. A different claim ID gets its own record even on the same recording. If a new decision expressly reopens the same case, confirm the later event and reopen only the affected stage. Without enough identity, hold the update and ask for one identifying line.
4. Separate visible access, original audio, account standing, the underlying rights dispute and money. Keep a dated report period and currency for any private earnings check. A hold, release, accounting adjustment, payment marked issued and money received are separate observations. Use the statement from whoever actually pays the artists/creators. [YouTube explains disputed-period reporting](https://support.google.com/youtube/answer/7000961?hl=en). For direct YPP payments, check [AdSense for YouTube](https://support.google.com/youtube/answer/14728151?hl=en). For Spotify, distinguish [recording and publishing payers](https://support.spotify.com/us/artists/article/understanding-spotify-royalties/).
5. Prioritize a confirmed, imminent legal or removal deadline. Then consider other removal, blocking and earnings consequences. Group related items for review without transferring access, closing related claims or propagating a decision automatically. Confirm with artists/creators what matters to them. For a label or manager, an approved roster recap can use their letterhead. Keep each person’s permitted fields and recipients distinct.
6. Keep raw notices, age, diagnoses or emotional state, personal contact details, exact earnings and household circumstances out of recaps, shared notes and agent memory. Do not send case data to search engines or put it in reusable skills or cross-account memory. Store a minimal recap only by explicit choice using a supported private destination. On deletion, report what the host confirmed and where other copies are controlled.
7. Before preparing a shared copy verify the requester and each named recipient per case. Preview fields, recipients and destination with the artists/creators and obtain approval. Recheck access at sending. If the host cannot verify permission, offer a blank template. Case details belong only in a destination with the right audience. On resumption, quote the recap’s date and recheck the current status. Never advertise file creation, sending or filing without confirmation.

Make intake possible by description, copied text or a redacted crop. Use a person’s chosen language and repeat the exact on-screen term when it helps. Provide a text equivalent for images and diagrams. Any color label also has words. For a rendered UI, target [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/). After a connection drop, offer the last confirmed fact, the open question and the next available check.

## Compatibility with the published field guides

These two published 1.0 shapes are examples of the field vocabulary. Preserve their keys for existing readers. They describe types and choices rather than literal values to send. Use a local case reference when a platform claim ID is unknown. For Spotify, RightsFlow-origin correspondence or another unlisted product, use `other` and set `platform_other_name` to the observed service or issuer. Preserve exact product, role and legal source in the private recap. Keep a court paper separate from any platform clock. Use original notice text and livelihood sensitivity only for the current explanation. Leave both out of saved notes, exported fields and agent memory. Host transcript retention depends on the host and its configuration. Omit or leave unresolved any unsupported entry. An estimate belongs under unconfirmed. For a legacy export, omit an unknown date from the deadlines array and name the missing trigger in the recap. Record zero sibling claims only if the authorized person actually checked. A missing field cannot establish zero.

### ClaimEvent

```text
{
  "schema_version": "1.0",
  "platform": "youtube | meta_facebook | meta_instagram | tiktok | twitch | soundcloud | other",
  "platform_other_name": "string | null",
  "event_type": "content_id_claim | manual_claim | takedown | strike | mute | upload_block | ownership_conflict | unknown",
  "claim_id": "string | null",
  "date_received": "ISO 8601 date | null",
  "matched_asset": {
    "title": "string | null",
    "claimed_owner": "string | null",
    "match_segments": [{ "start": "HH:MM:SS", "end": "HH:MM:SS" }]
  },
  "action_applied": "monetize | block | region_block | track | attribute | removed | muted | none | unknown",
  "rights_layer": "composition | sound_recording | both | unknown",
  "monetization_impact": "revenue_to_claimant | revenue_shared | escrow | demonetized | none | unknown",
  "dispute_stage": "none | disputed | reinstated | appealed | scheduled_removal_pending | counter_notified | resolved_released | resolved_upheld",
  "stage_entered_date": "ISO 8601 date | null",
  "deadlines": [{ "label": "string", "date": "ISO 8601 date", "source": "platform_stated | computed_tier1 | user_stated" }],
  "raw_notice_text": "string | null",
  "channel_active_strikes": "integer | unknown",
  "livelihood_critical": "boolean | unknown",
  "sibling_claims_count": "integer"
}
```

### EvidenceOrganizer

```text
{
  "schema_version": "1.0",
  "summary": "plain-language restatement of what happened, in platform terms",
  "event_classification": "which of the distinct events this is, and which it is not",
  "timeline": [{ "date": "ISO 8601", "label": "string", "kind": "elapsed | deadline | window_opens", "day_unit": "calendar | business | platform_unspecified", "confidence": "confirmed | unconfirmed", "confirm_by": "string | null", "double_check_note": "string" }],
  "badges": [{ "type": "active_strikes | possible_risk | unconfirmed | official_text", "severity": 1, "label": "string", "attached_to": "organizer | timeline_entry | step", "url": "string | null" }],
  "evidence_inventory": { "have": [], "user_described": [], "gaps_to_gather": [] },
  "procedural_options_map": [{ "option": "string", "branches": [{ "outcome": "string", "clock": "string with day_unit", "money_effect": "string, hedged per S-01", "verification": "verified | pattern | unknown" }] }],
  "escalation_notes": "where the qualified-professional pointer applies",
  "artist_facing_summary": "optional 2.3-voice plain explanation per claim or cluster, for the operator's own roster only; never claimant-facing, never a sworn statement",
  "sources": ["platform doc URLs with access dates"]
}
```

For a dated branch add, where the receiver supports it, its case reference, actor, triggering event, original wording, unit, source and verification date. For strict 1.0 readers, keep those details in the plain-text recap. Use an array of ClaimEvent for batches and a per-claim organizer. Check the underlying sources and access for every included case before producing a merged timeline.

### Minimal batch intake

For multiple items, use one row per case in a copy the authorized operator controls. A useful header is below. Use account aliases. Leave unknown fields blank. Never paste a mixed-permission roster into a shared chat.

```csv
account_alias,platform,local_case_ref,notice_label,territory,latest_event,verified_where,checked_at,next_actor,deadline_as_shown,money_status,open_question
```

A spreadsheet can interpret text beginning with a formula marker as a formula. Import notice text as plain text, especially when it comes from someone outside the team. Prefer a short label over a raw notice. Rows sharing a recording or a manager do not inherit one another’s permissions.

### Keep a source current

When a rule matters, open the official page, read the relevant passage for the product and region, record its heading and the actual access date, and compare it with the case. A link checker can flag an unavailable address. A redirect, a successful response or the date of this edition does not verify the substance. If the entry has changed, report the current wording and recheck any decision it could affect. If live verification fails, offer notice-based help and leave the policy question open.
