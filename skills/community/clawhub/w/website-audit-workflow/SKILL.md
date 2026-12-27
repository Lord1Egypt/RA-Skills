---
name: website-audit-workflow
description: Inspect a public website for redesign opportunities and static form markup evidence. Use for a quick website audit, lead research, or a non-submitting contact form sanity check.
---

# Website audit workflow

Install: `npx skills add Wandersport/wandersport-agent-skills --skill website-audit-workflow`

Synthetic input: A fictional public page has horizontal overflow at 390px and two forms: a newsletter form with `action="#"` and no detected handler, and a contact form with an explicit submission endpoint. Neither form was submitted, and no runtime check was run.

Expected output: Flag the mobile overflow, classify the newsletter form as `BROKEN` (pending manual verification) and the contact form as `WORKING_HANDLER` without claiming delivery, set the page category to `BROKEN` by precedence, and separate static observations from unverified runtime behavior.

1. Inspect only public pages in scope. Note visible layout problems, mobile overflow and unclear calls to action, with page URLs and evidence.
2. Inspect public form markup without filling or submitting the form. Record visible labels and the apparent handler or action. Describe evidence using these cautious categories:
   - `WORKING_HANDLER`: a valid explicit destination, recognizable form embed or submission handler is present. This does not prove delivery.
   - `BROKEN`: an explicitly dead destination (such as a fragment or placeholder domain) with no detected handler for that form. Record the evidence and verify manually before asserting failure.
   - `UNKNOWN_JS`: no form, or no decisive evidence. An absent or empty action alone is not a defect.
   - For multiple forms, report each separately. For the page, a broken form takes precedence, then a detected handler, then unknown.
3. Report observations and uncertainty separately. Do not send messages, submit forms, infer actual conversion rates or treat static markup as proof of end-to-end behavior.
