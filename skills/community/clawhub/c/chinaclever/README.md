# ChinaClever skill

Decision rules for foreign travellers in mainland China, packaged as an agent
skill: passport bookings, entry cut-offs, card acceptance, 12306, airline and
security limits, and the failure paths behind the common mistakes.

- `SKILL.md` — the rules, written to be applied rather than admired.
- `references/booking-windows.md` — generated table of what needs booking, with
  a generated date. Prices excluded on purpose.
- `references/fix-paths.md` — the same failures in the traveller's words, each
  pointing at one page.

## Why it is generated

Every fact here is produced by a script from the data that builds the website,
so the skill and the pages cannot disagree. A stale rule shipped inside someone
else's agent cannot be recalled; that is the one failure mode worth engineering
against.

## Install

Copy `chinaclever/` into your skills directory (`~/.claude/skills/` for Claude
Code), or point your agent at `SKILL.md`.

## Licence

CC BY 4.0 — reuse freely, keep the attribution to [chinaclever.com](https://chinaclever.com).
