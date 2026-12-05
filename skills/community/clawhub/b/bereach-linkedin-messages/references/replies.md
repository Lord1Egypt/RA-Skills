# Replies

Credit: Neil Rackham (*SPIN Selling*, 1988): only a benefit tied to a need the buyer stated goes with a
sale. His firm's own observed calls, not independently replicated. Claude knows the method (feature,
advantage, benefit, and "so what?" asked until the answer is their week); what follows is when and how here.

**Use when:** the person answered. Who waits: `bereach_inbox`, one-to-one conversations (`groupChat` false)
where `lastMessage.senderProfileUrn` is the other person. Then `bereach_brief` (with `historyVerbatim: 200`
for their exact words): no word of an answer exists before their last message is on screen.
**Not when:** in a first message or a follow-up. A benefit pitched at someone who stated no need is the
pitch this pack avoids.

**The order a conversation follows:** listen (their words back in a clause, one follow-up question on what
is hard or next), then, once they name a need the offer meets, one permission question with an easy no, and
the offer only after their yes or their own ask. Their answer is not a yes to the offer; a polite or warm
reply is a reason to keep talking about them, not to pitch.

Answer the same day when it can be done. A fact only the user knows (a price, a date, how the work is done)
is asked of the user, never written.

| They wrote | Answer |
|---|---|
| An answer about their aim | A clause of their words, one follow-up question on the part that is hard or next. No offer yet |
| A need the offer meets, in their words | One sentence tying it to what the user does, then a permission question with an easy no |
| Interest: they ask what the user does, or yes to the permission question | Answer in one plain sentence, or send the smallest real thing offered; then one next step as a yes/no question. Nothing else added |
| An objection | Their own words named, what that changes for them in one sentence, one next step as a yes/no question. As long as theirs. One real customer only if it fits this reader |
| A thanks, a thumbs up | One short, real next step, chosen after reading what they do |
| "Send me some information" | One question on what they would use it for, then what fits from memory's `offering`. Never a document the user does not have |
| "Not now", "later" | One line of thanks and one question on when to come back. Tag the month: `bereach_contact_update`, `tags: { add: ["back:YYYY-MM"] }`. Nothing is sent before it |
| "Not me, ask [name]" | One sentence of thanks. The named colleague is a new person: brief, then a first message whose first line says who pointed to them, in the referrer's words. Nobody else at that firm |
| A plain no | No answer proposed. `bereach_contact_update` with `doNotContact: true` when they ask not to be written to |

From the first working day of a tagged month, `bereach_contacts` with `tag: "back:YYYY-MM"` lists who is due:
brief, then one message tied to what they said.

**Illustrations, never to copy** (invented):
- Interest ("Yes, send it. Does it work for teams under ten?"): "Here it is. It was built on teams of six
  to fifteen, so yes. Would it help if I marked the three steps that matter most at your size?"
- Objection ("We already use a spreadsheet for this"): "A spreadsheet covers the plan; what it does not
  show is who changed it on Friday night, which you said costs you Mondays. Shall I show you that one view?"

**Near miss:** "Great question! Our platform has 40 features, including AI scheduling. When can we hop on a
call?" Features nobody asked about, nothing of their words, and a call in place of an answer.
