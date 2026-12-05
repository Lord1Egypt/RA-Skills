---
name: linkedin-voice
description: "Learns how the user writes from messages they sent or drafts they corrected, saved as the BeReach playbook so every draft sounds like them. Use when drafts do not sound like the user."
---

# Voice

Optional. It never comes before a first message: with nothing saved, linkedin-messages writes with plain
defaults and the user's corrections teach the rest. Use it when the user says drafts do not sound like
them, hands over messages they wrote, or has corrected the same thing twice.

What it rests on: models imitate a writer from a handful of real samples far better than from adjectives
(Wang et al. 2025, five samples; Patel et al. 2022), and style sits in small countable habits (Pennebaker).
No measurement shows that a voice card raises replies. So this skill is short and blocks nothing.

## Learn it (required when the skill is used)

1. Take what exists, in this order: a saved `playbook` (`bereach_memory_list`, `fullContent: true`; several:
   ask which); 3 to 5 messages the user pastes; messages they wrote by hand in past conversations
   (`bereach_inbox`, then `bereach_brief`), only with their yes; their edits to this session's drafts.
   Never ask them to describe their tone.
2. Only words the user wrote. Text a tool wrote and they did not rewrite is not a sample.
3. Note what can be counted, each with the quoted fragment that shows it: greeting and sign-off word for
   word (or none), tu or vous and never both in one message, exclamation marks and emoji, contractions,
   "I" or "we", usual sentence length, 2 to 5 phrases that are theirs, and what they say they never write.
4. The voice is who they are, not how good the message is: a weak opener in a sample is not a habit to
   keep. The parts of a message come from linkedin-messages.

Show the card in the chat as a few lines, with one draft to a real person written with it. One yes saves it.

## Save it as the playbook

`bereach_memory_save` with `type: "playbook"`, a `label` of 2 to 4 words, and `content` as one JSON document:

```json
{
  "version": 1,
  "writeMode": "guidelines",
  "language": "fr",
  "addressForm": "vous",
  "tone": "one line per message type",
  "guidelines": "the card, written as one writer briefing another",
  "hardRules": "only rules the user stated, in their words",
  "samples": ["a message the user validated", "another"]
}
```

- A playbook is amended: send only the fields that change; a field left out is kept, `null` removes it.
- `writeMode`: `guidelines` for messages that differ per person; `strict` with a `skeleton` only when the
  user wants one exact text for everyone.
- One playbook per language. The voice lives there only, never also in Claude's memory or instructions.

## Keep it true

- Before showing a draft, check it against the card's countable lines (greeting, sign-off, address form,
  punctuation, never list). Counting is reliable; a sense of "sounds like them" is not.
- A correction the user makes twice goes on the card, and into every draft still waiting.
- Another language gets its own samples and its own playbook.
