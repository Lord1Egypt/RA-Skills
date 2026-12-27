# Build Report: Example Export

Produced by running:

```sh
python3 scripts/anki_export.py examples/03-anki-export/cards.csv --out-dir /tmp/example-decks
```

Report (card counts only; the `.apkg` files are built locally and
never committed):

```
Anki export report

Cards built: 3
  core-building: 1
  foundations: 1
  production-hardening: 1

Per subskill:
  core-building/expressions: 1
  foundations/triggers: 1
  production-hardening/error-handling: 1

Files written:
  /tmp/example-decks/core-building.apkg
  /tmp/example-decks/foundations.apkg
  /tmp/example-decks/production-hardening.apkg
  /tmp/example-decks/n8n-combined.apkg

REVIEW rows skipped: 0
```

Notes:

- The session sourced card (triggers) traces to the learner's own
  demonstrated answer, quoted as their words in the session
  record. That is the second allowed source under the no added
  facts rule.
- Re-running the export produces the same GUIDs, so re-importing
  updates the same cards instead of duplicating them.
- After import, turn on FSRS in Anki deck options. Desired
  retention default is 90 percent. Do not hand tweak FSRS
  parameters.
