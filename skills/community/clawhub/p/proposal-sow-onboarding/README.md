# Proposal, SOW, and Onboarding

Turn discovery notes into an insight-led proposal with three
priced options, a scope-locked SOW with change control, and an
onboarding checklist, without inventing a single price or fact.

```text
python3 scripts/sow_check.py check drafts/acme-sow.md
python3 scripts/sow_check.py check drafts/acme-proposal.md --type proposal
python3 scripts/sow_check.py check drafts/change-01.md --type change-order
```

Every price comes from your rates file. Every claim carries its
discovery quote. Signed documents lock. Nothing is ever sent:
you send every draft by hand.

## Why this exists

Setting up a complete client workflow in Dubsado typically takes
a freelancer one to three full working days of trial and error,
and Dubsado automations are rule-based: they do not generate
content. HoneyBook raised its Starter price from $19 to $36 per
month in February 2025, and its AI drafts were reported by a
long-tenured user to carry wrong package prices and wrong dates.
The failure mode is always the same: AI drafting without a
grounding rule. This skill is the grounding rule, as a workflow:
rates file, discovery quotes, clause notes, change log, signed
document lock, draft-only hooks.

## What it does

- **Proposal** from discovery notes: problem in the client's
  words, one insight, three priced options built middle-first,
  open questions, one next step. Prices only from `rates.md`;
  unconfirmed prices carry a `CONFIRM` marker and the math.
- **SOW** with the seven-clause set, explicit exclusions,
  acceptance checks per deliverable, revision cap (two
  rounds, one consolidated list each), change control,
  client dependency shift, deemed acceptance, and an MSA
  versus SOW chooser by project size.
- **Change control**: every post-signature request sorted
  into revision, error correction, or Change Order, with a
  running change log. Signed documents are never edited in
  place.
- **Onboarding checklist and client log**: one log per
  client as the single source of truth for the weekly review.
- **Checker** (`sow_check.py`): required sections, placeholder
  prices, unconfirmed prices, revision cap, change control,
  SIGNED lock notice. Exit 0 clean, 1 findings, 2 usage error.
- **Draft guard** (`draft_guard.py`): PreToolUse hook that
  denies sends and edits to signed documents where hooks run.
  A safeguard, not a security boundary.
- **Red-flag detector** for client-drafted paper, with a
  verbatim quote and clause reference per flag, plus an
  optional AI-output module for AI-assisted work.

## What it never does

It never sends, replies, forwards, posts, or pays anything. It
never invents a price, a date, a status, or a client fact. It
never edits a signed document. It is **not legal advice**: the
disclaimer appears in the SKILL.md, every template, and every
checker report. US defaults (work-for-hire rules, 1.5 percent
per month late fee, dollar thresholds) are labelled as such.

## Layout

```text
SKILL.md                  The workflow and the rules
references/               Clause library, proposal patterns, change control
templates/                Proposal, SOW, change order, checklist, log, rates, profile
examples/                 Five worked chains with fake data, one full chain in files
scripts/                  sow_check.py, draft_guard.py (stdlib only)
hooks/                    Settings fragment for the draft guard
tests/                    Planted-fault suite for the checker and the guard
```

## Setup

```text
cp templates/rates-file.md rates.md
cp templates/profile-file.md profile.md
mkdir -p clients
```

Fill in your real rates and profile, keep both files outside
any public repo, then run the checker on a draft before the
first real client.
