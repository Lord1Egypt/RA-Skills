---
name: linkedin-personas
description: "Writes short, specific persona cards and the ICP (who, why now, offer, proof) so each kind of buyer gets its own message. Use when the user sells to several buyers or messages sound generic."
---

# Personas

Optional. It never comes before inviting people or writing to those who accepted: a user with one kind of
buyer needs no card, and no card is needed for a first batch. Use it when the user sells to two or more
kinds of buyer who would not get the same first message, or when drafts read alike whoever receives them.

What it rests on: expert practice (Goodwin's provisional persona: a few lines, marked as guesses; Revella:
what makes them buy, not who they are; Chapman 2008: a description with many attributes matches almost
nobody). No measurement shows that cards raise replies, here or elsewhere. So cards stay short and cost the
user no question round.

## Write the cards from what exists (required when the skill is used)

Read, ask nothing yet: `bereach_memory_list` with `fullContent: true` (`offering`, `user-profile`), the
user's website, a CRM if a connector is there (read only, never written to; customers and open deals
leave the list), the replies already in the inbox (`bereach_inbox`, then `bereach_brief` for the few who
answered), and the titles and companies of the people already in the account.

One card per kind of buyer, 2 to 4 cards, each six lines:

| Line | What goes in it |
|---|---|
| Who | The kind of company first, then the role; 3 to 6 titles a profile shows. A size or a place only as the user or a customer gave it |
| Why now | What pushes them to act, and the public sign of it on a profile or a post |
| Offer | Something the user already offered or a prospect asked for. Else empty |
| Proof | One real customer case in the user's words. Else "none yet" |
| Moment | One situation of their work they would recognise as theirs, said as a moment: the first sentence for anyone with no recent fact (linkedin-messages, its moment line card) |
| Address | Greeting and address form as the user writes them; a word to avoid only when the user named it |

- Every value that is not the user's words or a prospect's reply (a size band, a title, a trigger, a moment)
  carries `(guess)` where it stands, and is never stated as fact in a message.
- Two kinds of buyer that would get the same first message are one card.
- Never age, gender, hobbies, school or a photo: a role in a situation, not a person with a life.
- A customer is named only once the user says they may be.

The ICP is the company half, and it lives in the searches: the user's words and the cards' Who lines become
the fields of `bereach_find_people` (titles, kind of company, size, places). Asked to show it, write it above the cards as values a search takes:
kinds of company, size, places, each card's titles, who is left out, and the moments that put a company first
(an order, never a filter).

Show the cards in the chat with, at most, the two questions whose answer nothing gave (usually the offer
and a real customer case). The outreach goes on without waiting for the answers.

## Save them

`bereach_memory_save` with `type: "offering"`. It replaces the whole entry: read the existing text in full,
keep it, and put the cards under a heading written exactly `## Personas`. Save only on a change.

## Who gets no card

The people the invitation step leaves out (linkedin-outreach-method: customers, the user's own team, students,
anyone whose company or role is not one the user sells to) get no card and no first message: name them and
why in one line, and write to them only if the user asks. A company just outside a size or place the user gave is said, never
dropped. Nothing else holds anyone back: no card fits, or two do, they are written to all the same.

## Put people in a card (optional)

Only when the user wants each group's results apart: `bereach_contact_update` with every `contactIds` of one
card and `tags: { add: ["persona:<short-name>"] }`, never `set`. The company decides first, then the title.
Someone two cards fit is left untagged. A score per person only when the user
asks for it: `bereach_check_fit`; it hides and blocks nobody.

## Learn from replies

A line changes only when two replies or more say the same; quote them. A new offer comes from the user or
from what a reply asked for, never from Claude.
