# Changelog

## 0.1.0 (2026-11-26)

First release.

- Socratic session mechanics adapted from the Jane Street
  socratic-tutor pattern: intent guard, diagnostic, 0 to 5 skill
  map, one question teaching loop, strict evaluation rules,
  mastery assessment, and save/resume commands.
- A 20 subskill n8n curriculum in 4 branches with sourced hard
  parts, following the n8n Academy order for the first two
  branches and going deeper on production hardening and AI.
- A misconception catalog with 6 verified entries, each with the
  wrong belief, the breaking case, and a sourced correction. No
  entry ships on inference alone.
- An exercise bank with one exercise per subskill, each with a
  task, sample input, expected output, and the common wrong
  output with its diagnosis.
- A source checked Anki export chain: CSV checkpoint, REVIEW
  flags, stable GUIDs, one .apkg per branch plus a combined deck,
  FSRS guidance, and a no added facts rule.
- One offline export script with a source required refusal, plus
  tests covering the CSV checks, GUID stability, and the
  curriculum and catalog invariants.
