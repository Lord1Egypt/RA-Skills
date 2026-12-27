---
name: write-link-pitch
description: Write the first outreach message and follow-ups for a backlink request, check them, and queue or hand them to the user. Use when drafting a link pitch, an "add us to your list" email, a resource page or link insertion request, a nofollow upgrade, a data pitch to a journalist, a follow-up sequence, a LinkedIn note, or as the writing step of the daily routine. One checkable fact from their page as the opener, one ask, short plain text, no links in the first touch, no em dashes, a different skeleton for every message, snippets for reusable lines, check_draft or batch_check_drafts before anything is queued, create_engagement or batch_create_engagements with follow-up steps. BacklinkGPT never drafts, so every message is the agent's.
metadata:
  version: "3.1.1"
  updated: "2026-12-20"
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
- History with this person (`get_outreach_history`, `get_conversation`): never pitch twice, honor what they said before.
- `get_workspace_profile`: sender, sign-off, voice, proof points, register per language, money rules. `list_snippets` for reusable lines.

**Skip gate.** No specific, checkable fact about their page, no message. List the page as evaluate with the reason and move on.

## 2. First touch

**Opener**: one checkable fact about their page, so they could check it in five seconds. Pick one: how many entries their list has and two by name exactly as written; the heading of the section where the user would fit, quoted exactly; a dated detail (the year in the title, the update date); a link on the page that now errors. Never a compliment, never a summary of their page back to them, never "I came across". Never say their page is cited by AI: it raises the price.

**Offer** in their format after one short lead-in tied to their page: on a list, the brand plus one factual line shaped like their other entries; on an article, one or two ready-to-paste sentences in its style. Every fact comes from the target page or the profile's proof points.

**What they get** (only what the profile allows; one or two at most):
- a link swap from a named section of one of the user's own guides (`link-swaps` rules apply)
- the stats line, as a snippet: `{{stats_line}}` (`set_snippet`), so a refreshed number updates every waiting message
- a paid line, when the profile's `maxPerLink` is above 0 and the site is not an institution, an ask-first competitor or an invisible page: one plain sentence, no amount ("If additions to the page are paid, we're open to that.")

**One ask**: one question, or none when the offer is the ask.

**Shape**: 25 to 80 words in the body, 120 at most; short paragraphs; plain text; no links in the first touch (name the brand; the URL comes when they answer or in the follow-up). Greet by first name; with no real name, greet the site's team by name. Sign off exactly as the profile says. Subject: plain and specific, naming their list or section the way the page does, with the brand; never "Quick", a question hook or an emoji.

**Language and register**: the page's language, written the way that market writes. German cold email: "Sie" and "Hallo Frau <Nachname>" until they write "du"; then "du" and the first name. Never mix them.

**Who wrote it**: "your article" only to the byline author; anyone else gets "the guide on <site>".

**Vary the skeleton.** Across a batch, no two messages share an opener shape, an ask or a closing line. A batch with one first sentence is a template, and template outreach burns the sender's reputation.

### Variants

- **follow_upgrade**: thank them for the specific link, ask once whether it could be a normal followed link, offer a small give-back, say the thanks stands either way. No paid line.
- **link_existing_mention**: quote the mention and ask whether the name could link to the site.
- **resource_link**, **editorial_mention_link**, **guest_contribution**, referral, earlier thread: `references/pitch-examples.md`.
- **Data-only pitch** for journalists, news desks, public bodies and big media that never sell or "add a link": offer the user's data (report, dataset, statistics page) as free material for their reporting, with the figures exactly as published and their as-of date. No link request, no money, no ask to edit an old article. A link that follows is earned attribution. Follow-up: a narrower cut of the same data or a refreshed figure, never "bumping this".

## 3. Check before anything is queued

1. **Claims.** Every statement about their page must be on the page you read. No absence claims in any language (missing, lacks, doesn't include, fehlt, manque): owners know their pages, and most such claims we audited were false. A named section must exist as a heading. Facts about the target page must match it. A failing claim: rewrite once with nothing beyond their title and topic; still failing: hold it for the user.
2. **Style.** Now load `references/style-check.md` and check the draft against it (not before: reading banned phrases while writing primes them). Fix and check again, up to three rounds.
3. **`check_draft`** (free, nothing stored) on the first message and the follow-ups, with `prospectUrl`, `targetPageUrl` and the contact; `batch_check_drafts` for up to 25 at once. Inspect `pageCheck`. With `no_stored_read` or `no_prospect_page`, even a pass leaves the facts unchecked. Verify against the live text or hold. Remove unsupported comparisons, ratings and placeholders before presenting a sendable draft. Fix every error; weigh the warnings. `asQueued` is the text exactly as it would go out, snippets filled in. Links allowed: the user's own pages, the prospect's own page, booking links; anything else is held.

## 4. Follow-ups

Write them now, as one sequence on the same thread; a human reply cancels every pending step.

- **Bump**, 4 to 5 working days later: two sentences with one new element (a sharper reason it fits, the target URL now, a refreshed figure). Never "just following up". A plain closing question works: "Swap, paid spot, or not interested? Any answer is fine."
- **Last touch**, about 10 days after the first message, only for a visible page: ask their price openly if the profile allows paying ("would you consider a paid spot for <brand> in "<title>"? If so, what would you charge?"), or a short exit line otherwise. Big brands and data pitches: no third touch.
- Shorter than the first message. Same register, same sign-off.

## 5. Queue or hand over

**Sender connected**: `create_engagement` (or `batch_create_engagements`, up to 25) with `prospectUrl`, `targetPageUrl`, the contact, `firstMessage` (subject, body and its own `sendAt`, which goes inside `firstMessage`) and `followUpSteps`. Spread send times across the morning send window a few minutes apart; Monday to Thursday first. A refusal is an answer (do-not-contact, competitor, already engaged, cap, check findings): read the note and move on, never retry the same contact the same day. Queued means approved: in a chat show the exact text first; in a scheduled run only a standing approval in the workspace profile covers it, otherwise it is a numbered item.

Later: `set_follow_up_steps` to rewrite pending steps, `queue_touch` / `batch_queue_touches` for one more message (an email follow-up replies in the thread: leave the subject out), `update_attempt` to fix a queued text or time, `reschedule_attempt`, `cancel_attempt`, `stop_engagement`.

**No sender**: give the user the text (or a draft in their mailbox if your connector can), and once sent, log it with `log_manual_touch` (the contact must exist: `create_contact`). Put the follow-up date in a reminder (`create_reminder`).

**LinkedIn**: the invite note never pitches: no ask, no link, no mention of the email, at most 200 characters (300 on a paid LinkedIn account). After they accept: "Thanks for connecting." without the name, then straight to the point with the page title, the ready-to-paste line and the ask.

## Output

Per prospect: subject, body, follow-ups with delays, the check results, and whether it was queued, held, or handed to the user.
