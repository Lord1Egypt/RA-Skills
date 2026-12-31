---
name: cold-email-writer
description: "Cold outreach copy in Russian: three variants of one email plus a pre-send check. Use when asked to write a cold email, outreach message, prospecting or follow-up letter. Keywords: cold email, outreach, prospecting, lead email, first contact."
license: MIT
---

# Cold Email RU

Writes Russian cold-outreach letters and checks them before sending.

## When to use

- Someone asks for a cold email, a letter to an unfamiliar client, outreach or a follow-up.
- Three variants of the same letter are needed: short, medium, soft CTA.
- A draft must be checked before sending: CTA, spam wording, placeholder facts.
- Facts (price, name, case) are missing and placeholders are required instead of invented data.

## How to use

Script: `scripts/cold_email.py` (Python 3.12, standard library only).

```bash
python3 scripts/cold_email.py --generate --input letter.json
python3 scripts/cold_email.py --check --input letter.json
python3 scripts/cold_email.py --demo
```

Install the skill from the shared npm package:

```bash
npx -y skills add Stason1985/st-skills --skill cold-email-writer -a claude-code
```

Input is JSON:

```json
{"product": "...", "recipient": "...", "facts": {"price": "..."}, "cta": "..."}
```

## Rules

- Never invent facts: unknown values become `[УТОЧНИТЬ]`.
- One CTA per letter.
- Spam wording, invented facts, placeholders and length are checked before sending.
- Sending stays with a human.

## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
