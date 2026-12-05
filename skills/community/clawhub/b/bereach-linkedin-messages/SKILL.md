---
name: linkedin-messages
description: "Writes LinkedIn first messages, follow-ups and replies that open a conversation on what the person works on now and bring the offer only when welcome. Use for any LinkedIn message or reply."
---

# LinkedIn messages

Anything beyond one message (a session's start, who waits, invitations): linkedin-outreach-method first.
Every sentence of yours is in the language of the user's last message; only the messages are in each
person's language.

Everyone who accepted gets a message today. A first message opens a conversation about what the person is
working on now: that aim, in their own words, is the reason to write, and the offer waits until they want
it. Who is written to mattered more than how; the craft never holds a batch back.

## Rules (required)

1. **Brief first.** `bereach_brief` for each person before each message (their list's `campaignId`, no
   `include`, `maxAgeDays` left alone). A brief that failed or holds nothing about them: say so in their row,
   never a draft on a guess. Someone already written to gets a follow-up or a reply, never a first message;
   any reply, theirs or a colleague's at the same firm, ends the follow-ups.
2. **Nothing invented** about the person, the user or a customer: no fact, date, result, figure, feeling or
   offer the user never gave. A site's figure is not proof; a customer is named only with the user's consent
   and a result. No placeholder, no legal, opt-out or data-source line. Seller and offer: memory's
   `offering` (linkedin-outreach-method, "Who the user is").
3. **Never correct, explain or apologise** to a contact for an earlier message unless the user asks.
4. **Their way of writing**: the saved `playbook`, read once (`bereach_memory_list`, `fullContent: true`);
   else their greeting, address form and sign-off from their messages or the name they sign with, on every
   draft (French: "vous" and "Bonjour Prénom,"; German: "Sie"). Their edits apply to the rest of the batch.

## 1. Their aim, first

From the brief, one line per person, the table's first column: what they are trying to do now, in their
words, with its date ("hiring a first sales rep, post of 12 Nov"). In order: something they wrote, said or
commented, under 6 months; a dated event of theirs or their company's (new role, launch, raise, hiring);
else "no aim found", and the first message uses their persona's moment line (`references/moment-line.md`).
A post of their company page, a colleague's words or a profile line is not their aim. They reacted to the
user's own post: `references/reacted-to-your-post.md`.

## 2. The conversation, turn by turn

| Where it stands | The message | Never |
|---|---|---|
| **First message** | Their aim, named by its content, the tense true to its date; one short question on that aim they can answer in a line (how it goes, what comes next, what decides it). 2 or 3 sentences | The product, the offer, a call, a link, who the user is or helps, praise alone, a generic question ("how do new clients find you?") |
| **They answered** | Their question first, answered plainly from memory only (who you are: one sentence; what memory does not hold is asked of the user, never guessed). Then what they said, in a few of their words, and one follow-up question on the part that is hard or next for them | A pitch in answer to an answer; two questions; a question dodged |
| **They named a need the offer meets**, said or implied (stuck, no time, nobody to carry it), or two exchanges passed without one | One sentence tying their words to what the user does; a permission question with an easy no ("Want me to show you how? No problem if not.") | The offer before the yes; a third question in a row about them |
| **They said yes, or asked for it** | The smallest real thing the user offers that fits what they said (memory `offering`: an example, a sample, a call), one next step as a yes/no question. The price only if asked, from memory | Features nobody asked about; a call when something smaller would do |
| **Not now / no** | Not now: thanks, ask when, tag `back:YYYY-MM`. A plain no: nothing more; `doNotContact` when they ask | Arguing; one last pitch |

The conversation may never reach the offer: that is fine, and never forced. Replies in detail, objections
and referrals included: `references/replies.md`.

## 3. Follow-ups, when they are silent

Two, 4 then 6 days after the previous message, never asked about. Each brings one new angle on the same aim
(a thought from their field, an easier question, something useful offered by permission) in 1 or 2
sentences; the last closes the loop with an easy no. Never "just checking in", never the offer pushed, never
a pitch the conversation has not earned. Who is due and other rhythms: `references/follow-ups.md`.

## 4. Check the batch once (required)

Before showing, one pass, these six by name; fix what fails.

1. **Only them**: the first sentence, with another name on it, would no longer make sense.
2. **Nothing invented**: every fact about them is in their brief, dated and theirs (not a colleague's, not
   their company page's), in the post's own tense: no time word (today, yesterday, this week, soon) the
   post does not carry, and an event announced has not happened yet; every word about the user, a
   customer or a result is in memory or their words.
3. **No pitch before the yes**: no product, offer, call or link in a first message or a follow-up, nor in a
   reply before they named a need and said yes, or asked.
4. **One question**, about them, answerable in a line.
5. **Varied**: never the same opening in every draft, nor more than one thanking for the connection in any
   language; no two closing questions share their first six words.
6. **Theirs**: greeting, address form and sign-off as the user writes; the language of the person it goes
   to; no em dash, blank or bracket.

## 5. Show, then put them in BeReach

The table: their aim, name, the message in full as it will be sent; 10 rows, the rest counted ("N more are
kept"). Headings, the lines around it and every sentence of yours in the user's language; only the messages
in the contact's. More than about 10 drafts: also a page (`references/pages.md`). The answer ends on one
question that approves them all ("Send all 16? Name any to drop."). A yes names sending: "looks good" or
"go on" sends nothing, and "do not send" holds until the user says send.

- **First messages**: `bereach_draft_dm` per person (`contactId` copied exactly; `null`: save them with
  `bereach_get_profile`). On the yes, `bereach_approve_drafts` for all, edits in `editedMessages`; a message
  leaves once its person is connected. Then `bereach_outbox` once: a row cancelled as not part of the list
  goes with `bereach_send_dm` once they are connected.
- **Follow-ups and replies** are not drafted in BeReach: shown, then on the yes `bereach_send_dm`, one per
  person. `queued` with `sendsAt`: tell the user when, never send again.
- A draft asked again returns the old one (duplicate: true): change its words with bereach_approve_drafts and
  editedMessages alone, which keeps it waiting, or cancel it and draft again.
- LinkedIn not connected: the sends refuse with a link; give it once, and still write and show the drafts.

Not for cold email: the cold-email skill. An invitation note, only when asked: `references/invitation-note.md`.
