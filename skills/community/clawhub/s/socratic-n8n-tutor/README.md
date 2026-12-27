# Socratic n8n Tutor

Learn n8n by answering, not by reading.

This skill runs a Socratic tutoring session for n8n and AI automation.
It diagnoses what you already know, asks one question at a time, checks
real workflow output instead of descriptions, and exports source
checked Anki decks for spaced review. No lectures, no invented facts,
no fake levels.

## How a session works

1. You say you want to learn n8n, or you name a branch. One off
   questions still get straight answers; tutoring starts only when
   you ask for it.
2. A short diagnostic, 3 to 5 questions per branch, places your
   starting level on a 0 to 5 map.
3. The tutor asks one question at a time and waits. Wrong answers
   get narrower questions, not the answer. Right answers get
   pressure tested. Build subskills need a working execution, not a
   correct sentence.
4. Commands anytime: `show progress`, `harder`, `easier`,
   `just tell me`, `save state`, `resume from:`, `make cards`,
   `give me a build`.
5. The course ends with a mixed assessment and one end to end build
   touching every branch.

## What is inside

- A 20 subskill curriculum in 4 branches, with the hard parts named
  and sourced (`references/curriculum-tree.md`).
- A misconception catalog with verified entries only
  (`references/misconception-catalog.md`). A candidate stays out
  until it is verified against n8n docs.
- An exercise bank, one file per branch, where every exercise ships
  with a task, a sample input, the expected output, and the common
  wrong output with its diagnosis (`exercises/`).
- An Anki export chain with a mandatory CSV checkpoint and a
  no added facts rule (`scripts/anki_export.py`).
- Three worked sessions with fictional learners (`examples/`).

## Anki export

Install the one extra dependency once:

```sh
pip install genanki
```

Draft cards go to a CSV first. You review the CSV, delete weak
cards, and only then build the `.apkg` files. Every card answer
must trace to a cited n8n docs page or to your own demonstrated
answer from the session. The script refuses to build when any row
lacks a source. Turn on FSRS in Anki deck options after import.

## Honesty limits

The tutor never invents n8n behaviors, node options, default values,
or version facts. When unsure, it says so and checks the docs. It
never promises an n8n certification. Socratic questioning helps
most on multi step reasoning and retention, and least on short
horizon factual lookup, so factual questions stay factual.

## Version

0.1.0. See `CHANGELOG.md`. License: MIT.
