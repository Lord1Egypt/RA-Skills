# Sending from the user's own mailbox

For a workspace without a connected email sender, when your client has its own email connector (for example Gmail in ChatGPT or Claude). BacklinkGPT does not see that mailbox. It sends and schedules nothing there, notices no reply or bounce, and none of its refusals run: exclusions, do-not-contact, competitors, one thread per person, the wait between touches. You make those checks and record what happened.

A connected sender stays the recommended setup for steady outreach: it adds warm-up, daily caps and follow-ups that stop when someone answers. Email only. The user sends LinkedIn messages by hand: log those with `channel: "linkedin"`.

## When it is allowed

All of these, or return the text as a draft:

- **A chat in which the user asked for this outreach.** A scheduled or unattended run never sends this way, even with a standing approval. It returns numbered drafts for the chat.
- **Approval of this message.** Show the recipient, subject, full body and the address it goes out from, and get a yes to exactly that. A standing approval counts only when it names sending from the user's own mailbox and covers this message. One written for a connected sender does not.
- **No draft-only restriction** in the request or the workspace brief. It wins over every approval: say so and offer to change it. "No automatic sends" is not draft-only, it still allows a message the user approves.
- **No connected email sender** (`list_senders`), for a new pitch. With one, queue there. If one needs a reconnect, ask for that first. A thread that already runs in the user's mailbox stays there.
- **Not already in BacklinkGPT** as a draft in review or a queued message (`list_inbox_items` with `mailbox: "review"` and `"queue"`): it could go out twice. Settle that one there first.
- **Within the brief's daily limit** of new conversations, counting everything sent today: the mailbox's own sent mail, plus today's rows in `list_inbox_items` with `mailbox: "sent"`. The KPIs don't count these sends.

**Say what gets stored.** When you ask for the first approval in a chat, add one line: "The recipient is saved as a contact in your BacklinkGPT workspace. Once the email is sent, I log its subject and full text there, and the replies too." It belongs to the approval you ask for anyway. It is not a second one, and later messages in the same chat don't repeat it. A numbered list with such an item and a standing approval for the user's own mailbox carry the same line, so the yes to them covers it. If a yes came without it, say it before the first send, without asking again. It also applies when the user sends the text by hand and you log it. If they don't want the messages stored, send and log nothing, and leave them the text. Tell them the contact is already saved. If they send it anyway, BacklinkGPT doesn't know about it and won't hold back another pitch to that person.

## Before every first message

1. **Person.** `create_contact` with their address and the `prospectUrl` (it sends nothing; the page must be saved first, with `create_prospect`). Stop on `doNotContact: true`. The address must be verified or published by the site (`judge-link-targets`, contact choice).
2. **History.** An earlier pitch to this person or an open thread with this site means no new pitch. Check all of these:
   - The person: `get_contact` for engagements, `list_message_threads` with the `contactId`.
   - The site: `list_prospects` with the domain as `query`, then `list_contacts` with each page's `prospectUrl`, then `list_message_threads` for each of those contacts. Follow `nextCursor` to the end of each list. This is the check that finds an author pitched at a private address, but only contacts linked to a page: link one who isn't with `create_contact` and the `prospectUrl`.
   - As an extra, `list_inbox_items` with `mailbox: "sent"` and the domain as `searchQuery`. It only matches names, addresses and message text, so an empty result proves nothing.
   - The mailbox itself, sent and received, for the address and the domain.
   - Drafts from onboarding: `get_agent_state` in namespace `setup`, key `first-campaign`, and the draft keys its `drafts` step lists. One for this page that reads `handed over` or `unclear` may be out already: ask the user first.
3. **Site.** `list_exclusions` and `list_competitors`. Excluded and `no_contact` stop here. `seed_only` needs the user's explicit yes to contact that company, and never an offer of money.
4. **Copy.** `check_draft` with `prospectUrl`, `targetPageUrl` and `contactEmail`. Fix every error. Send the text in `asQueued`, where snippets are filled in. If it differs from what the user approved, show it again.

## Send once, then log

1. Send one message to one recipient from the approved address.
2. When the connector confirms the send, call `log_manual_touch` before anything else: `contactEmail`, `channel: "email"`, `direction: "outbound"`, the subject, the body as sent and `occurredAt`. This stores the subject, the full text and the time on that person's thread in the workspace. A draft saved in the mailbox is not a send. Never log ahead of it.
3. Keep the returned `conversationId` and set the follow-up reminder (below). Then start the next message.

**The send errored or you can't tell.** Never retry. Look in the mailbox's sent mail for that recipient and subject. Found: log it. Not found, or you can't look: log nothing, tell the user, and send again only after they checked and said yes. If it was a numbered item, set its status to `unclear`: the old yes is used up.

**The log errored.** The email is out, so never send it again. Log it again with the same `occurredAt`, subject and body: a message that was stored after all is not stored twice (`alreadyLogged`). With another time, subject or text it is a second message. If it still fails, tell the user which email is not recorded.

**The connector only saves drafts, or there is none.** Make the same checks, then give the user the text, or save it as a draft in their mailbox if they want that. They send it. Log it once they confirm it went out, with the text they actually sent. Until then, set a reminder to ask: an unconfirmed message is neither sent nor free to send again.

## Follow-ups

BacklinkGPT queues nothing on these threads: `followUpSteps`, `set_follow_up_steps` and `queue_touch` need a connected sender. A reminder is the only memory, so without one the follow-up is forgotten.

1. After each logged message, `create_reminder` with the `conversationId`, the date of the next step, and a note with everything a new session needs: "Bump 1 of 2 to anna@example.org, sent from sam@example.com. Page: https://example.org/tools. Target: https://example.com/. Look for a reply in that mailbox first." One open reminder per thread.
2. When it is due (`list_reminders` with `due: true`), search the mailbox first, for an answer and for a later message of ours (this bump may have gone out without being logged: then log it, don't send it again).
   - **They answered**: log it with `direction: "inbound"`, which stores its subject and full text in the workspace, and tell the user you logged it. The thread then shows in `list_conversations`. Mark the reminder done and follow `replies-and-deals`.
   - **Out of office**: not an answer. Snooze the reminder until they are back.
   - **It bounced**: log the bounce notice with `direction: "inbound"` so the dead address stays on record, close it with `set_reply_state` done, mark the reminder done, no follow-up. Find another contact.
   - **They opted out**: mark the reminder done, `update_contact` with `doNotContact: true`, no more pitches or bumps.
   - **Nothing**: write the next touch from the sequence in the skill. Check it with `check_draft` and the same `prospectUrl`, `targetPageUrl` and `contactEmail`, and set `inThread: true` on each message (not at the top level, where it is ignored). Leave `conversationId` out: this thread carries no pitched page, so the check would reject the user's own link. Get approval as for the first message, reply in the same mailbox thread, log it, mark the reminder done and set the next one.
3. After the last touch, set no new reminder.

A scheduled run may read these reminders and prepare the drafts. If it cannot search that mailbox, it says so on each item: "check for a reply first".

## If a sender is connected later

- BacklinkGPT refuses new outreach to a person for 180 days after a logged message to them, and holds a first message that was already waiting for them. You can't override it: follow up in the thread where it started. It covers only that person and only what was logged, so still run the history check above for colleagues at the same site and for emails nobody logged.
- Finish running threads in the mailbox they started in.
- Connecting does not authorize queueing earlier drafts.
