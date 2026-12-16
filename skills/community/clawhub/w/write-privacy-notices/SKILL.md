---
name: write-privacy-notices
description: Writes and checks the privacy page or notice of a public app, site, bot or service so it says plainly and truthfully what is kept today, where, for how long and in what form, from facts verified on the real system and its host. Use when adding or updating a privacy page or line, or when asked whether a privacy text is right.
---

# Write privacy notices

A notice is a factual claim about a system, and people act on it. It is wrong the moment it describes a setup nobody
verified. Writing guidance, not legal advice: some places require specific wording or disclosures. What the system
should do is decided first, with [design-for-privacy](../design-for-privacy/SKILL.md); this skill describes it.

## The work

1. **Collect the facts** from the system or whoever runs it, before drafting: hosting, logs, third parties, mail,
   backups, accounts. Checklist: [references/facts-to-collect.md](references/facts-to-collect.md). Check the project's
   instructions (Project facts) and its data map first. A fact you cannot confirm stays off the page; say so in your
   report.
2. **Draft** from the confirmed list. The notice says:
   - what is kept, where, for how long and in what form, logs and backups included;
   - who is responsible, by name or role, where the law or platform requires one;
   - that what people post to be seen (an issue, a comment) is public;
   - how mail is handled, in one sentence: "kept no longer than needed to handle your message, then deleted";
   - the whole path, including what the error handler and crash hook keep.
3. **Verify** before publishing, each against the real system:
   - each row of the data map against the draft;
   - a real request or run, then the actual output (the log line, the stored record, the report), and an error path
     the same way;
   - each retention period against the host's real setting, not its documentation.

## Wording

- Plain sentences a visitor can follow on a phone. Say "we do not keep X" only when you checked.
- Only what is true now; history belongs in the changelog.
- One home per fact: a shared service's behaviour (a mail server's blocklist, a CDN) is described on that service's
  page, not on every project page that passes through it.
- Keep the structure and terms of the closest page you already trust. Do not claim more than you do, and do not hide a
  retention period inside a paragraph.

## Done when

Every sentence traces to a confirmed fact, and a system change is published in the same change as the notice. Read it
once as a stranger ([write-docs](../write-docs/SKILL.md)).

## Read more

- [references/facts-to-collect.md](references/facts-to-collect.md): before drafting.
