---
name: support-ticket-triager
version: 1.0.1
description: "Triage incoming support tickets or user reports: severity, category, owner, and first response. Use for any inbox, helpdesk, or community support queue."
---

# Support Ticket Triager

## Overview

Triage is not solving — it is making sure the right problem reaches the right person fast, and that nobody waits in silence. This workflow classifies consistently so queues stay honest.

## When to use

For product support inboxes, community Discords/Telegrams, or GitHub issue queues.

## Workflow

1. **Read for the actual problem** — restate it in one sentence; if you cannot, the first response asks one clarifying question
2. **Set severity** — S1 broken for everyone / money or safety at risk; S2 broken for some; S3 degraded; S4 question or cosmetic
3. **Categorize** — bug, how-to, billing, account, feature request, abuse/security
4. **Route** — one owner per ticket; security and payment issues jump the queue by rule, not by who shouted
5. **First response fast** — acknowledge, state what happens next and when; a fast honest 'we are looking, update by X' beats silence
6. **Track patterns** — three tickets with the same root cause is a product bug, not three tickets

## Guardrails

- Never promise a fix date in a first response
- Never ask for secrets, keys, or passwords as part of triage — ever
- Close the loop: the reporter hears the outcome, even when the answer is no

## Output format

A triaged queue: per ticket — restated problem, severity, category, owner, first-response status.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
