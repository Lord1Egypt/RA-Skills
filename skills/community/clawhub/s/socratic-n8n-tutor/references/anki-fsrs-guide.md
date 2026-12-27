# Anki and FSRS Guide

How the export chain works, and what the scheduler does. The skill
does not implement scheduling. It exports decks and tells the
learner to turn FSRS on in deck options.

## FSRS, the scheduler Anki uses

Anki has two schedulers as of version 23.10 (October 2023): the SM-2
based scheduler and FSRS (Free Spaced Repetition Scheduler). FSRS
became the default for new installations starting with the 25.07
generation. Source: Anki FAQ, docs.ankiweb.net, updated 9 Oct 2026.

FSRS models each card with three values, the DSR memory state:

- Retrievability (R): the probability of successful recall right now.
  It falls every day.
- Stability (S): the days needed for retrievability to fall from 100
  percent to 90 percent. A stability of 365 means a year before
  recall odds drop to 90 percent.
- Difficulty (D): how hard it is to make the memory more stable. Hard
  cards gain stability more slowly.

R changes daily. S and D change only when the card is reviewed. FSRS
schedules the next review for the day predicted retrievability hits
the desired retention, default 90 percent. The FSRS-6 model has 21
trainable parameters (w0 to w20), fitted to the learner's own review
history by an optimizer. Users must not hand tweak parameters; the
setting that matters is desired retention. Anki guidance: reoptimize
about once a month, and FSRS works poorly with only a few hundred
reviews. Developers estimate 20 to 30 percent fewer reviews for the
same retention versus SM-2 (secondhand estimate from FSRS authors,
reported by activerecalling.com, October 2026).

Session review (this skill retesting earlier subskills without
warning) and Anki review are different layers. Name them differently
so learners do not confuse them.

## genanki mechanics

genanki is a Python 3 library for generating Anki decks
programmatically. It is not affiliated with the Anki project.
Source: PyPI project page, pypi.org/project/genanki, read
2026-11-24.

- Note: the basic unit, one fact. A Note holds fields (HTML encoded)
  and generates one or more Cards.
- Model: defines fields and card templates for a Note type. Fields
  have names. Templates have a name, a qfmt (front) and an afmt
  (back). A css argument supplies custom styling. The model_id must
  be unique per Model, generated once with random.randrange(1 << 30,
  1 << 31) and then hardcoded. Reusing the model_id across decks of
  the same format keeps them under one Note Type; changing it
  creates duplicate Note Types.
- Deck: a collection of notes. deck_id must be unique and hardcoded.
  Deck name with "::" creates subdecks (for example "n8n::Expressions"
  sits under "n8n"). Use one subdeck per branch.
- Package: genanki.Package(deck).write_to_file('output.apkg').
  Import in Anki desktop with File, then Import. Media files ride on
  Package.media_files with relative or absolute paths.
- Note GUID: identifies the note. Importing a note with the same GUID
  as an existing note overwrites it when models match, so a fixed
  GUID derived from the question text lets re-exports update cards
  in place and keep review history instead of duplicating. The
  solvinc pipeline builds the GUID from deck name plus question text
  for exactly this reason. Source: blog.solvinc.io, October 2026.

This skill's script uses fixed constants: one model_id, one deck_id
per branch deck plus one for the combined deck, and GUIDs as the
first 64 bits of the SHA-256 of deck name plus question text. The
constants live in `scripts/anki_export.py` and must never change
between releases for the same deck format.

## The CSV checkpoint pattern

From the solvinc pipeline (PDFs to Anki flashcards with Gemini and
Python, blog.solvinc.io, October 2026):

1. Generate cards into a CSV first, never straight into Anki.
2. Each card carries the exact source sentence that supports its
   answer. A Python check verifies the sentence appears in the
   source text. Cards that fail are marked REVIEW and are not
   trusted.
3. A human reviews the CSV in a spreadsheet, deletes weak cards, and
   only then builds the .apkg with genanki.
4. Every answer shows its source (file, pages, quote) in small grey
   text on the card back.
5. In deck options, turn on FSRS (built in since Anki 23.10).

This skill's adaptation: the "source" for a card is either a cited
n8n docs page or the learner's own demonstrated session answer. The
CSV checkpoint is mandatory: the agent drafts cards, writes the CSV,
shows it for learner approval, then builds the .apkg. No silent
export. The script enforces the checkpoint mechanically: any row
without a source refuses the whole build.

## No added facts rule

Every card answer must trace to one of two sources and to nothing
else: (a) a cited n8n docs page, with the citation stored on the
card, or (b) the learner's own demonstrated answer from the
session, quoted as their words. If neither source exists, the card
is not made. The tutor must never invent n8n behaviors, node
options, default values, or version facts. When unsure about an n8n
fact, the tutor says so and checks the docs before asserting it.

## Card design rules

- One fact per card. A card that needs "and" in the answer is two
  cards.
- Questions must be answerable from the fact alone, with no hidden
  context. Prefer "what does X do" and "predict the output" forms
  over "explain X" forms.
- Distractors are forbidden on cards. A card teaches one true thing.
- Tags per card: branch, subskill, and source type (docs or
  session).
- Cloze cards only for syntax recall (for example expression
  forms), and only with the exact syntax from docs.
- Dedupe on GUID before export. Duplicate questions collapse to one
  card.
- Every answer shows its source in small grey text on the card back.
