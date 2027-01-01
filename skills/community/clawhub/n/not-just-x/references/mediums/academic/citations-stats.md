# Citations, statistics and disclosure
Use when: reference lists, in-text citations, p-values, percentages, tables, and AI-use or funding disclosures.

## Specific checks
- Never cite from memory, even with a warning. Cite only what the user supplied or what you opened in this session. Otherwise leave the claim as it was, add `[citation needed]` or `[perlu sumber]`, and say what kind of source would settle it.
- Each citation stays on the claim it supports. Three moved to the end of a sentence say that all three support all of it. An abstract supports only what the abstract says.
- Keep every number, p-value, percentage, count, interval, decimal mark and unit exactly. "Hampir separuh responden (48,6%)" keeps its "hampir", its comma and its p-value.
- Counts go with percentages when the reader might ask "of what?": "18 of 240 users (7.5%)", not only "7.5%".
- "Significant" is a test result, never emphasis. "No effect" is not a substitute for "not significant". "Linked to" is not "causes".
- `scripts/paper.mjs draft.md` compares citations with the reference list both ways, recomputes p-values and percentages, compares the abstract with the body, and lists gaps. Every line is a question. A p-value that does not fit may come from a one-tailed or corrected test: ask the author and never change the number.
- `--lookup` sends each DOI, and nothing else, to public registries. Ask before using it. "Not registered" means check by hand, never "fake"; many Indonesian books and theses have no DOI. "ok" means the record matches, not that the source supports the sentence.
- `scripts/facts.mjs before.md after.md` lists changed numbers, names, quotations, citations and hedges. Explain or undo every line. It cannot see a lost "at one university" or a tense change, and it may miss a citation that moved to another claim.

## Avoid
- Adding a plausible reference, DOI, page range or dataset to fill a gap.
- Rounding a precise result into certainty or keeping six decimals when the sample supports two.
- A disclosure without the tool, version, dates, purpose and sections; or deleting an AI-use note.

## Example
Before: "Sleep loss is common among students and weakens recall (Lee, 2019; Sari, 2021; Okafor, 2022). Lee studied 88 students. Sari tested recall after restricted sleep. Okafor found no link."

After: "Lee (2019) found sleep loss common among 88 students, and Sari (2021) linked restricted sleep to weaker recall. Okafor (2022) found no link."

The edit keeps each citation on the claim the draft gave it. If the draft only put all three citations after one combined sentence, keep that placement and ask the author which source supports which part; do not assign findings to sources to make the sentence look precise.
