# Approval by number

The run's output is the only thing the user reads. Everything they need to decide is in it, inline: never point them to a file or a link for the content. Deliver only to the user's approved private chat, Slack DM, Telegram DM or personal email. For a legacy shared destination, withhold the entire report and ask privately for a new destination. If authorized to post a notice there, say only "Approval pending in private chat."

## Template

```markdown
# Link building <YYYY-MM-DD>: <n> sent · <n> replies · <n> need you
<one sentence: the headline, and whether the user must act>

## Needs you
Reply with the numbers, e.g. `LB1 yes, LB2 skip, LB3 counter 80`.

**LB1 <contact name>** · `<domain>` · DR <n> · site <n>/mo · page <n>/mo · AI <n> citations (<n> last 7 days, cited <d> of 9 days, or <r> of the last 4 weekly runs)
"<page title>" <page URL> · <contact email, and whether it is personal, a team inbox or unverified> · <from: the address, when it would go out from the user's own mailbox>
- They wrote (<date>): <2 to 4 bullets: what they ask, their price, their conditions>
- We last sent (<date>): <one line>
**Recommendation:** <one line: send / send with my change / counter at X / skip / close, and why>
> <the full draft, every line quote-prefixed, subject first>

**LB2 ...**

**To pay:** <publisher, amount and currency, link verified live on <date>, invoice: received, not reviewed / verified / missing / needs a fix>

## Done
- Replies answered: <who, one line each>
- Follow-ups sent: <n> (<who>)
- New pitches scheduled: <site · DR · page traffic · AI citations · send day>
- Review queue: <approved / fixed / rejected, with names>
- Links won: <site → target page, followed, verified>

## Waiting on them
<who · their last message date · what they promised>

## Numbers
Last 7 days: <sent> sent, <replies> replies, <bounces> bounces, <links> links won. First messages queued, next 5 send days: <Mon 6 · Tue 5 · ...>. Spend this run: <amount> of <budget>.
```

Leave out an empty section. No items for the user: drop "Needs you" and the reply line. Nothing happened and nothing broke: the whole output is `[SILENT]`.

## Rules

- **Numbers.** One running count across the whole "Needs you" section, never restarting per group. Reserve the original numbers of held chat approvals and pending pairs first and skip them when numbering new items. The `LB` prefix keeps the numbers distinct when several outputs land in one chat. Order: replies, then review-queue drafts, then follow-ups and new pitches, then payments.
- **Every item carries full page metrics**, fetched fresh for this run, never copied from state: the domain's rating and organic traffic, the exact page's organic traffic (and keywords or linking sites when they matter), and the AI citations of that exact URL (total, last 7 days, days cited) when AI visibility is set up. A number you could not read is written as "not measured", never left out and never guessed. A page with no measured traffic is never called strong.
- **Drafts in full**, in `>` quote blocks (code blocks do not wrap on phones), subject included. Never shorten an item to a one-line verdict: the user decides from the numbers and the draft.
- **Own mailbox.** When an item would go out from the user's own mailbox, say once above the items that the recipient is saved as a contact in their BacklinkGPT workspace, and that the subject and full text of the sent email, and of replies, are logged there. If the user doesn't want an email logged, send nothing, leave them the text and close the item like `park`, so it is never proposed or executed again.
- **Names and gender** from the thread's own signature, never from memory.
- **Length**: around 10,000 characters at most. Items and drafts always in full; shorten "Done" to counts and names first, except in the first week of run mode, when every sent or queued message is shown in full. If the items alone overflow, show the first ones in full and say how many more wait for the next run.
- Under each priced draft, state whether it includes billing details. For any disclosure, including an invoice correction, show a separate numbered item in private to the user with the exact draft, recipient address and each billing field and value. Warn that the publisher will receive those details. Ask for the actual item number followed by `yes`. Link it to the reply item and send the reply once only after both approvals. Save the linked pair as shown in `state.md`.

## Draft-only jobs

These jobs never execute a send, even after a numbered yes. Keep each valid approval in `routine` / `needs-you` with its original number, report date, recipient, exact draft, linked items and approval evidence. Use the version read and carry it forward without reusing its number. Show "Approved, waiting for a private chat run" and tell the user to ask their agent in private chat to execute the dated items. Apply the disclosure rules below before treating any approval as valid. Only an authorized interactive run may act on these held approvals after all checks below. If the recipient, thread or draft changed, request fresh approval. Never treat a hold alone as permission.

## How the user answers

Billing disclosures override all general rules below. Only an explicit yes to that exact numbered disclosure authorizes it. Standing approvals, price approvals, bulk answers and edits with a go do not qualify. If the recipient, draft or fields change, present a fresh item and wait for approval. Before sending a priced draft, recheck the current limit in `replies-and-deals`, even after a user edit.

- By number: `LB1 yes`, `LB2 skip`, `LB3 counter 80`, `LB4 park`, `LB5 send with "Hi Anna"`. `LB 1` means LB1.
- `yes` / `send` / `ok`: run `check_draft` again. A placeholder such as `[your name]` always sends nothing, and so does any other error the item did not show: fix it, show the new text and ask again. A message the output check holds (a link, an address, wording) can only be approved as it is by a person in the BacklinkGPT inbox: `approve_attempt` refuses it from a chat. Say that, ask them to approve it there, or offer a version without the flagged part as a new item, and mark the item `held`. Never take the part out and send without showing the new text. Otherwise execute (`reply_to_conversation`, `approve_attempt` with the agreed `scheduledAt` and edits, `create_engagement`, `queue_touch`). Without a connected sender, in a chat with the user, send it from their own mailbox and log it (`write-link-pitch` → `references/own-mailbox.md`). The yes must be to an item that named that address. If it didn't, name it and ask.
- A change plus a go ("LB2 make it 100, send"): apply it to the stored draft, `check_draft`, send.
- `redraft` or a change without a go: apply it, show the new draft with its full header, send nothing.
- `skip` / `no`: send nothing; `set_reply_state` done if it was a reply.
- `park` / `close`: no reply; `stop_engagement`, and mark the item so it is never proposed again.
- A question about an item: answer it, act on nothing.
- "Do all of it": apply the latest recommendations except items that require separate disclosure approval. A category answer ("skip the lawyers, rest ok") is applied by filtering the list; when it leaves doubt, ask once.
- An answer that maps to no item, or to more than one: ask one short question, act on nothing.

## Executing an answer

1. Load the items: `get_agent_state` namespace `routine`, key `needs-you`. A fresh session finds them there even when the output was posted days ago.
2. Act only on current items, including unchanged pending pairs carried forward. For a linked pair, persist each explicit approval with the version read and wait for both. The disclosure item never sends a message itself. Verify the reciprocal links, both approved statuses, the unchanged draft, current recipient and each approved value against the workspace and outgoing text. If anything is missing, changed or ambiguous, hold both and request fresh approvals in private. A skip or rejection holds the entire pair. Only the reply can be sent, once, after the remaining checks below. An answer to an older one: check whether the item was replaced or already sent, and say so ("LB3 replaced, see today's list").
3. Before each send, read the thread again (one that runs in the user's own mailbox: in that mailbox, BacklinkGPT does not see new messages there). A message that landed after the draft was written means: send nothing, redraft, and return it as a new item.
4. An item already sent is never sent twice: answer "already sent".
5. Write the outcome back onto each item (both items together for a sent pair) (`status: sent` with the attempt id, or the `conversationId` for an email logged from the user's own mailbox, `held` with why, or `unclear` when a send may have gone out: an `unclear` item is never executed again without a fresh yes) with `set_agent_state` and the version you read. For a first pitch from onboarding also write the `outcome` of its draft key (`SKILL.md`, health check, open first pitches).
6. Answer in one line per number: `LB1 sent`, `LB2 skipped`, `LB3 failed: <error>`. Say that money moves only after acceptance, a verified live link and a correct invoice.
