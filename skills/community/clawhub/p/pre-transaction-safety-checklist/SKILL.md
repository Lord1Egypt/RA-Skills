---
name: pre-transaction-safety-checklist
version: 1.0.1
description: "A pre-signing checklist workflow for crypto transactions: verify the destination, the approval scope, and the simulation result before any signature. Use before signing anything non-trivial."
---

# Pre Transaction Safety Checklist

## Overview

Most wallet drains succeed because a signature happened too fast. This workflow slows the 60 seconds before signing into a fixed sequence of verifications that catches lookalike addresses, unlimited approvals, and mismatched amounts.

## When to use

Before signing any transaction that moves funds, grants an approval, or interacts with a contract you have not used before.

## Workflow

1. **Identify the action** — in one sentence, what does this transaction actually do?
2. **Verify the destination** — compare the address character-by-character against the source you trust; never trust the clipboard alone
3. **Check the approval scope** — is this an unlimited approval? If yes, is that intended, and can it be a bounded amount instead?
4. **Read the simulation** — if the wallet or a simulator shows expected balance changes, do they match the intended action exactly?
5. **Check the context** — did this request come from a site/message you initiated, or did it arrive unsolicited?
6. **Decide** — sign only if every check passes; any single failure means stop and investigate

## Guardrails

- Never sign to 'fix' an error message shown by an unsolicited popup or message
- A deadline or countdown is a pressure tactic, not information
- Approvals are transactions too — this checklist applies in full

## Output format

A short verdict per transaction: action identified, destination verified, approval scope, simulation match, sign / do-not-sign.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
