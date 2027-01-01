---
name: write-link-pitch
description: Use when the user asks BacklinkGPT to write, check or queue a link pitch or its follow-ups, or as the writing step of the BacklinkGPT onboarding or daily routine. General email or outreach writing that does not involve BacklinkGPT does not qualify. Covers list additions, resource pages, link insertions, nofollow upgrades, data pitches to journalists, podcast and interview pitches, and LinkedIn notes. Approved messages are queued through the connected sender. With no sender connected, approved emails can go out from the user's own mailbox instead, sent by the agent through the client's email connector and then logged in the BacklinkGPT workspace with log_manual_touch, recipient and full text included. One checkable fact from their page as the opener, one ask, the deal in plain words (a swap, or open to a paid inclusion), short plain text, and a draft check before anything goes out. BacklinkGPT never drafts, so every message is the agent's.
metadata:
  version: "3.5.1"
  updated: "2027-01-01"
---

# Write a link pitch

The message that gets answered names something true and specific about their page, offers one thing that fits it, asks for one thing, and stops. In BacklinkGPT's outreach data, drafts with one concrete page detail, a plain paid line and short copy got replies from 14 to 27% of recipients; generic drafts got almost none.

**Who writes.** You do. BacklinkGPT never drafts: `create_engagement` starts only with your own `firstMessage`, and the follow-ups are the `followUpSteps` you write. It checks, schedules and sends what you queue.

Email first: prospects contacted on LinkedIn first won a link 0.2% of the time against 2.0% for email. LinkedIn only when there is no email route, or as a second route after a team inbox.

## 1. Gather

- `get_prospect`: the ask, the target page and the notes from judging.
- Their page, read today if the notes are thin or old (`read_page` or your own fetch). You may only state what the page shows.
- The target page and the site positioning (`list_target_pages`). Describe it only from what it shows.
- The contact (`get_contact`): byline author or not, a real first name or a role word.
- History with this person: `get_contact` (engagements), `list_message_threads` with the `contactId` (every thread, also emails logged from the user's own mailbox, which have no engagement), then `get_conversation`. An imported read-only thread is read with `list_messages` instead. Never pitch twice, honor what they said before.
- `get_workspace_profile`: sender, sign-off, voice, proof points, register per language, money rules. `list_snippets` for reusable lines.

**Skip gate.** No specific, checkable fact about their page, no message. List the page as evaluate with the reason and move on.

## 2. First touch

**Opener**: one checkable fact about their page, so they could check it in five seconds. Pick one: how many entries their list has and two by name exactly as written; the heading of the section where the user would fit, quoted exactly; a dated detail (the year in the title, the update date); a link on the page that now errors. Never a compliment, never a summary of their page back to them, never "I came across". Never say their page is cited by AI: it raises the price.

**Offer** in their format after one short lead-in tied to their page: on a list, the brand plus one factual line shaped like their other entries; on an article, one or two ready-to-paste sentences in its style. Every fact comes from the target page or the profile's proof points.

**The deal**: say in the first message what they get, so they see a serious offer and not a favor. This is how our own daily outreach is written. Use every part the profile allows (the first-pitch offer in `brief.notes`, `pricePolicy`), in two or three short sentences:
1. **Swap**: a link back from a named section of one of the user's own guides (`link-swaps` rules apply).
2. **Stats line**, next to the swap: what the site linking back is worth, as a snippet: `{{stats_line}}` (`set_snippet`), so a refreshed number updates every waiting message.
3. **Paid line**, when the saved offer says yes to it. A saved no, or `maxPerLink` 0, always wins: "If a swap doesn't suit you, we're also open to a paid inclusion." With no swap to offer: "If additions to the page are paid, we're open to that." Once per message and never with an amount. It opens a talk about money and agrees to nothing: every price they name goes through `replies-and-deals`.

What the page rules out, for the first message and every follow-up:

| Page | Swap | Paid line |
| --- | --- | --- |
| University, school, hospital, public body, charity | no | never |
| Journalist, news desk, data-only pitch | no | never |
| Podcast or interview series | no: the guest is the offer | no |
| Links to the user already, or names them without a link | no | no |
| Ask-first competitor (`seed_only`), link agency | yes | never |
| `no_contact` competitor | no pitch at all | no pitch at all |
| A rival nobody classified yet | no pitch: ask the user how to treat it, as a numbered item | no pitch |
| Invisible page (no search traffic, not cited by AI) | no | no: usually not worth a pitch |

Neither a swap nor money decided in the profile: in a chat, ask once ("May first emails offer a link swap and say you're open to a paid inclusion? You still decide every price. What is the most you'd ever pay for one link?") and save the answers. In a scheduled run, leave the deal out and list the question as an item.

**One ask**: one question, or none when the offer is the ask.

**Shape**: 25 to 80 words in the body, up to 120 with the deal; short paragraphs; plain text; no links in the first touch (name the brand; the URL comes when they answer or in the follow-up). Greet by first name; with no real name, greet the site's team by name. Sign off exactly as the profile says. Subject: plain and specific, naming their list or section the way the page does, with the brand; never "Quick", a question hook or an emoji.

**Language and register**: the page's language, written the way that market writes. German cold email: "Sie" and "Hallo Frau <Nachname>" until they write "du"; then "du" and the first name. Never mix them.

**Who wrote it**: "your article" only to the byline author; anyone else gets "the guide on <site>".

**Vary the skeleton.** Across a batch, no two messages share an opener shape, an ask or a closing line. A batch with one first sentence is a template, and template outreach burns the sender's reputation.

### Variants

- **follow_upgrade**: thank them for the specific link, ask once whether it could be a normal followed link, offer a small give-back, say the thanks stands either way. No paid line.
- **link_existing_mention**: quote the mention and ask whether the name could link to the site.
- **resource_link**, **editorial_mention_link**, **guest_contribution**, referral, earlier thread: `references/pitch-examples.md`.
- **Podcast or interview** (`guest_contribution`): name one recent episode or interview, who would speak, what they can bring to it, and one or two topics. Speaker and topics come from the entry `guest-slots` the user answered (`find-link-targets`, source 8); none of the topics fits the show, no pitch. Never say the show hasn't covered something. No link request: once a recording is agreed, ask for the link in the show notes and set a reminder to check it.
- **Fresh figure** for an article that quotes an older one (`data_refresh`): quote their figure with its year, then the user's with its date and who was measured, and ask whether they'd add it with the report as the source. It is a second data point, never a correction. The deal follows the table above.
- **Data-only pitch** for journalists, news desks, public bodies and big media that never sell or "add a link": offer the user's data (report, dataset, statistics page) as free material for their reporting, with the figures exactly as published and their as-of date. No link request, no money, no ask to edit an old article. A link that follows is earned attribution. Follow-up: a narrower cut of the same data or a refreshed figure, never "bumping this".

## 3. Check before anything is queued

1. **Claims.** Every statement about their page must be on the page you read. No absence claims in any language (missing, lacks, doesn't include, fehlt, manque): owners know their pages, and most such claims we audited were false. A named section must exist as a heading. Facts about the target page must match it. A failing claim: rewrite once with nothing beyond their title and topic; still failing: hold it for the user.
2. **Style.** Now load `references/style-check.md` and check the draft against it (not before: reading banned phrases while writing primes them). Fix and check again, up to three rounds.
3. **`check_draft`** (free, nothing stored) on the first message and the follow-ups, with `prospectUrl`, `targetPageUrl` and the contact; `batch_check_drafts` for up to 25 at once. Inspect `pageCheck`. With `no_stored_read` or `no_prospect_page`, even a pass leaves the facts unchecked. Verify against the live text or hold. Remove unsupported comparisons, ratings and placeholders before presenting a sendable draft. Fix every error; weigh the warnings. `asQueued` is the text exactly as it would go out, snippets filled in. Links allowed: the user's own pages, the prospect's own page, booking links; anything else is held.

## 4. Follow-ups

Write them now, as one sequence on the same thread; a human reply cancels every pending step.

- **Bump**, 4 to 5 working days later: two sentences with one new element (a sharper reason it fits, the target URL now, a refreshed figure). Never "just following up". A plain closing question works. Name only what the first message offered: "Swap, paid spot, or not interested? Any answer is fine.", or "Worth adding, or not a fit? Any answer is fine."
- **Last touch**, about 10 days after the first message, only for a visible page: ask their price openly if the first message carried the paid line ("would you consider a paid spot for <brand> in "<title>"? If so, what would you charge?"), or a short exit line otherwise. Big brands and data pitches: no third touch.
- Shorter than the first message. Same register, same sign-off.

## 5. Queue or hand over

**Sender connected**: `create_engagement` (or `batch_create_engagements`, up to 25) with `prospectUrl`, `targetPageUrl`, the contact, `firstMessage` (subject, body and its own `sendAt`, which goes inside `firstMessage`) and `followUpSteps`. Spread send times across the morning send window a few minutes apart; Monday to Thursday first. A refusal is an answer (do-not-contact, competitor, already engaged, cap, check findings): read the note and move on, never retry the same contact the same day. Queued means approved: in a chat show the exact text first; in a scheduled run only a standing approval in the workspace profile covers it, otherwise it is a numbered item.

Later: `set_follow_up_steps` to rewrite pending steps, `queue_touch` / `batch_queue_touches` for one more message (an email follow-up replies in the thread: leave the subject out; for a sequence that ended without a reply, one approved last email in its thread with `reopenStopped: true`, at least 60 days after its last touch, never a new `create_engagement` to the same person), `update_attempt` to fix a queued text or time, `reschedule_attempt`, `cancel_attempt`, `stop_engagement`.

**No connected sender**: approved emails can still go out from the user's own mailbox, through your client's email connector or by hand. Load `references/own-mailbox.md` first and follow it: only in a chat with the user, only a message they approved, history and exclusions checked by you, sent once, then logged with `log_manual_touch`. Before the first one, tell the user that the recipient, subject and full text are stored in their BacklinkGPT workspace, and so are the replies you log. Follow-ups are not queued there, so each one gets a reminder (`create_reminder`). In a scheduled run or in draft-only mode, return the text instead.

**LinkedIn**: the invite note never pitches: no ask, no link, no mention of the email, at most 200 characters (300 on a paid LinkedIn account). After they accept: "Thanks for connecting." without the name, then straight to the point with the page title, the ready-to-paste line and the ask.

## Output

Per prospect: subject, body, follow-ups with delays, the check results, and whether it was queued, held, or handed to the user.
