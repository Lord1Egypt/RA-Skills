# Turn study into something reusable

Start from the requested use and language. Preserve original references and IDs. Keep the learner's words separate from edits or tutor synthesis. Remove empty template prompts and unnecessary sections. Deliver in chat when that suffices. Use a file when requested and possible, then check it in the intended format.

| Goal | Useful output | Essential checks |
| --- | --- | --- |
| Capture | Outline, lecture notes, Cornell notes | Questions point to supporting details. Covering the detail leaves usable cues. |
| Compress | One-page summary, chapter recap, cheat sheet | Essential conditions and common exceptions survive compression. Verify actual pagination for a one-page file. |
| Look up | Formula sheet, glossary, contrast table | Define variables, units, terms, scope and a small use case. |
| Remember | Recall, cloze, paired-direction or mistake cards | One clear retrieval target. New cue, delayed answer, context on the reverse. |
| Apply | Practice set, workbook, mock exam | Solvable items, original IDs, matching keys and agreed reveal policy. |
| Review | Mistake notebook, gap report, queue | Evidence, assistance, corrected records and a concrete next check. |
| Navigate | Reading guide, study plan, course, knowledge map or timeline | Distinguish sequence, relationship, coverage and actual performance. |
| Continue | Progress handoff or milestone summary | Enough context for the next action without a hidden solution. |
| Perform | Project plan, checklist or rubric | Observable output, conditions, feedback and adjustment. |

A study card can contain a relationship, example and limits. A recall card should have one unambiguous retrieval target. Split a dense study card into smaller recall cues. For a full answer request, show the answer directly.

## Optional Anki export

Use a UTF-8 JSON array of plain-text notes, one mode per file. Basic and reverse use nonempty `front` and `back`. Each reversed direction should make sense on its own. Cloze uses a `front` containing one or more simple numbered deletions. A `back` is optional extra context. Use `tags` as an optional list of individual strings without spaces.

```json
[
  {"front": "What does ≤ mean?", "back": "Less than or equal to.", "tags": ["math::symbols"]},
  {"front": "¿Dónde?", "back": "Where?", "tags": ["es"]}
]
```

Separate cloze input, using distinct numbers for distinct prompts.

```json
[
  {"front": "A {{c1::triangle}} has {{c2::three::count}} sides.", "back": "Plane geometry"}
]
```

With Python 3.10+ and file access, invoke the bundled script by its path relative to the installed skill. Use learner-approved input and a new output location. These commands assume the current directory is the skill root.

```sh
python scripts/export_anki.py notes.json notes.txt
python scripts/export_anki.py terms.json reverse.txt --mode reverse
python scripts/export_anki.py gaps.json cloze.txt --mode cloze
```

Each file is tab-delimited UTF-8 text. The exporter quotes fields and escapes literal HTML, using HTML breaks for newlines. It rejects repeated first fields after whitespace and Unicode normalization within a batch. It supports simple, unnested cloze syntax. It cannot inspect the learner's collection.

In Anki's import preview check the note type, separator, field mapping, HTML setting, tag column, target deck and handling of existing notes. Localized note type names may require manual selection. Existing notes may be updated based on the first field. Preview before importing. A reverse note produces two cards and a cloze note can produce several. [Anki text import guide](https://docs.ankiweb.net/manual/importing/text-files)

Without file or script access, supply a copyable JSON block or clearly separated cues and answers. If asked for plain TSV, use literal tabs, one row per note and a consistent field count. Explain any required field mapping. Never claim to have imported, scheduled or saved cards without doing so.

## Format review

For printed material, check page breaks, answer separation, font coverage and formula legibility. For HTML, operate the controls and verify narrow-screen layout and offline dependencies. For DOCX or PDF, use available document tools and inspect the actual result. When only text is possible, offer a complete copyable version and state the missing format.
