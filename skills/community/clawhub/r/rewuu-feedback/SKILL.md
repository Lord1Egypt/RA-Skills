---
name: rewuu-feedback
description: Create and look up forms, read feedback, inspect and add rules, and send business events through Rewuu.
---

# Rewuu feedback

Use the Rewuu tools when the user wants to collect feedback from customers or read what customers said.

- To collect feedback on something new, use `create_form` with a name and a one-sentence purpose, then give the user
  the form's link to share. Each call makes another published form, so call it once for each form the user wants.
- To find a form or its link, use `list_forms`, or `get_form` with the form's id.
- To see what customers said, use `list_conversations` (for one form with `form_id`, or since a date with `since`), then
  `get_conversation` for one in full. Quote customers' own words where it helps.
- Only when the user asks for a rule, say the rule back, then use `add_rule` (to a set from `list_rule_sets`, or to a new
  set). It converts in about a minute: check it with `get_rule_set`, and give the user any other wording it offers.
- Only when the user asks to start a conversation from something that happened (an order delivered, a visit completed),
  use `send_event` with the form, what happened and its facts. Put contact details only in `customer`, never in `details`.
  If a conversation starts, give the user the link to send: Rewuu never messages customers.

The tools never change or delete forms or conversations, and never contact customers themselves. A conversation a customer withdrew is
not listed.
