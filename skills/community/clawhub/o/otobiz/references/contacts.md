# Contacts

<!-- Generated. Do not edit by hand. -->

When the person says "find Sarah's number", "add this customer", "tag her as VIP", "she asked us to stop messaging her", "show my leads", "what feedback came in".

The rules in [SKILL.md](../SKILL.md) come first.

## Find, add or change a contact

1. `list_contacts`: Find the person by name, phone or email (`q`), or a list of people by tag (`filter`). Two match: ask which.
2. `get_contact`: One person in full: their channels, whether each can be reached now, their consent and tags.
3. `create_contact`: Add a person the brand met elsewhere: `name` and the phone or email they gave. `ifExists` says what to do when one with that phone or email is there already.
4. `update_contact`: Tag them (`addTags`, `removeTags`), or change their name, note or fields. Change only what the person asked.
5. `update_contact_consent`: Record an opt-out the customer asked for (`action: opt_out`) at once. Record an opt-in only with the customer's own words as `evidence`, never on a guess.

## Leads and feedback

1. `list_leads`: Who the brand's messages, comments and automations caught, newest first (`source` says which); and the people its lead forms caught. "This week": narrow with `filter`.
2. `list_contacts`: Feedback an automation asked for is saved on the contact (`testimonial`, or `issue` for a support issue): read them with `include=profile` (`profile.customFields`).
3. `list_ideas`: The ideas visitors shared, newest first; `include=themes` counts them by theme.
