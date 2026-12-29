# QA and fact-check reference

QA is an independent audit, not a final polish. The QA editor reads as a busy reader from the brief's audience. The report says PASS, REVISE, or BLOCKED. It does not silently edit `final.md`.

## Run the checks

| Check | Command | What to do with it |
|---|---|---|
| Format contract | `node tools/kit.mjs lint <format> final.md` | Hard errors block. Warnings are review notes. |
| Combined text check | `node tools/kit.mjs check final.md --format <format> --mode content` | Format, spelling, blockers, gaps, and not-just-x findings. |
| Draft-to-final facts | `node tools/kit.mjs edit draft.md final.md --format <format>` | Every changed fact blocks until explained and undone or approved. |
| Spelling patterns | `node tools/spelling.mjs final.md` | Findings block. A clean result is not full proofreading. |
| Anti-slop detail | `node tools/kit.mjs check ... --json` | Findings are questions, not authorship proof. |
| Workspace | `node tools/kit.mjs validate <workspace>` | Brief, source ledger, QA decision, primary output, and repurposed files. |

Without Node, use the checklists below and the reference tables, and state that automated checks were not run.

## Decision rules

| Decision | Meaning |
|---|---|
| `PASS` | No blocking issue. Every claim is traced to a source supplied or opened; format passes; no unresolved gaps; no changed fact left unexplained; QA decision line present. |
| `REVISE` | Fixable defects in text, structure, format, spelling, or evidence traceability. List the smallest concrete fix for each. |
| `BLOCKED` | A fact cannot be verified, a source is not opened, approval is missing, or a claim needs an author decision. Do not pass it. |

Use English `Decision: PASS` or Indonesian `Keputusan: LULUS` for validation. A PASS with a known fabricated number, unverified claim, or unresolved placeholder is a failed QA.

## Must-pass checklist

- [ ] Every factual claim, number, quote, name, and date matches an entry in `sources.json` and a source the author supplied or QA opened.
- [ ] Source pages or notes were re-opened and the sentence around each number was read, not just the number.
- [ ] Scope words (`di antaranya`, `hanya`, `at one university`, `hampir`, `may`, `linked to`) are intact.
- [ ] Titles, headings, slide titles, and chart titles are supported by the data under them. "Most", "largest", "all", "always", and "first" have been tested against the evidence.
- [ ] Contested topics include evidence from more than one side and do not steer the reader.
- [ ] No invented experience, customer, quote, testimonial, number, or source.
- [ ] No private, client, restricted, or unlicensed information.
- [ ] No unresolved placeholder, template instruction, leftover chat wrapper, broken local link, or missing section.
- [ ] Format contract passed. Channel requirements (first lines, heading structure, alt text notes, CTA, disclosure) are met.
- [ ] CTA is earned and specific. No engagement bait, fake scarcity, or unsupported promise.
- [ ] Register matches the brief and the writer's samples. No slang added to formal text, no stiffness added to casual text.
- [ ] `not-just-x` findings were reviewed. Blocker rules (`leftover-chat`, `chat-wrapper`, `leftover-placeholder`) must be zero. New patterns introduced during editing are gone.
- [ ] Spelling patterns are clean; read the text once backwards for word-level errors the pattern checker cannot see.
- [ ] Any required AI-use disclosure is present. QA never removes a disclosure note.
- [ ] The final decision line is machine-readable.

## Quality review

After must-pass checks, judge as the intended reader:

| Question | If weak |
|---|---|
| Opening: would the right reader stop scrolling or keep reading? | Replace with a concrete event, number, admission, or consequence from the evidence. |
| Value: what does the reader learn that they did not know? | Cut or research more. |
| Focus: what can be cut without losing meaning? | Cut the run-up, repetition, and summary padding. |
| Voice: does it sound like the author? | Compare with the author's samples; use `not-just-x` voice guidance. |
| Evidence: is the main claim proven or honestly limited? | Add proof or state the limit. |
| CTA: does it fit the content? | Simplify or remove it. |
| Channel: does the shape fit how people read there? | Repurpose instead of cross-posting. |

Do not give a numeric quality score. A clean anti-slop score is not a quality score.

## Fact-check method

1. Build a table with one row per claim in `final.md`: claim text, location, type, source id, what you opened, and result.
2. Re-open the source. Read the context around the number or quote. Check whether the source actually says what the draft says, about the same group, time, and place.
3. Check derived numbers with the data. Recompute percentages, differences, rates, and currency conversions. Note rounding.
4. Check claim strength. "Linked to" is not "caused". A plan is not a result. "Helped" is not "led". A single case is not "most".
5. Check all headings and titles against the body. A title that says "most active" when the table shows otherwise is a blocker, even if the prose is accurate.
6. For each changed fact between `draft.md` and `final.md`, accept the reason or restore the original.
7. Uncheckable rows stay uncheckable. Mark them and return `REVISE` or `BLOCKED`; never guess.

## QA report template

Use `templates/en/qa-report.md` or `templates/id/qa-report.md`:

```markdown
# QA Report: Title

Decision: PASS

## Blocking issues

None.

## Fact check

| Claim | Source | Check | Result |
|---|---|---|---|

## Format and channel check

...

## Language and style check

...

## Open questions for the author

None.

## Notes for publication

...
```

For Indonesian, replace the decision with `Keputusan: LULUS` (or `REVISI` or `DITAHAN`) and translate section headings. The validator accepts either language.

## Fact-check limits

`not-just-x` `facts.mjs` detects changed numbers, names, quotes, links, citations, hedges, roles, and negations. It cannot see every lost scope phrase, a moved citation, or a subtle change in tense. The human or QA editor still reads sentence by sentence. The `paper.mjs` lookup is opt-in, sends only DOIs, and its network output is a question to investigate, not a verdict.
