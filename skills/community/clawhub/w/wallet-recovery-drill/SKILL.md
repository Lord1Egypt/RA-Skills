---
name: wallet-recovery-drill
version: 1.0.1
description: "Rehearse recovering a crypto wallet from its backup before an emergency forces the issue: inventory what exists, test-restore to a spare device or wallet, and close the gaps you find. Use after setting up a new wallet, moving, or once a year per wallet that matters."
---

# Wallet Recovery Drill

## Overview

A backup you have never tested is a hope, not a backup. Phones die, houses flood, and memory edits details. This drill proves — while nothing is at stake — that the seed phrase, passphrase, and hardware you actually have can rebuild the wallet you actually use, and it does it without ever typing a secret into a computer or a chat.

## When to use

After creating any wallet holding real funds, after changing devices or storage locations, after any security scare, and on a yearly cadence for long-term holdings.

## The drill

1. **Inventory without exposing** — list each wallet, where its backup physically lives, and what form it takes (paper, metal, hardware device). Record locations and forms only — never the words themselves, in any file, photo, or message.
2. **Name the failure you are rehearsing** — lost phone, dead hardware wallet, and house fire are different drills with different answers. Pick one per run.
3. **Test-restore to a clean target** — restore onto a spare device or a fresh wallet instance using only the backup, exactly as a stressed future-you would. Time it. Note every step where you had to guess.
4. **Verify the restore properly** — the restored wallet must show the same addresses as the original (compare receive addresses, not balances alone) and, where the wallet supports it, sign a harmless test message.
5. **Close the gaps the drill exposed** — a missing passphrase record, a backup in the same building as the device, a derivation path you had to look up: each becomes a written fix with an owner and a date.
6. **Wipe the test target** — factory-reset the spare device or delete the test instance once verification is done. A restored copy left lying around is a second attack surface.

## Guardrails

- Seed words and passphrases never enter a phone camera, a chat, a cloud note, or this workflow's report — the report records that a backup exists and restored correctly, nothing more
- Never run a first-ever restore during a real emergency if it can be avoided — that is what the drill is for
- If a backup fails to restore, treat it as an emergency now, while the original wallet still works: move funds to a new wallet with a tested backup

## Output format

A drill report per wallet: failure rehearsed, restore result (pass/fail), time taken, gaps found, fixes assigned. No secrets, ever.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
