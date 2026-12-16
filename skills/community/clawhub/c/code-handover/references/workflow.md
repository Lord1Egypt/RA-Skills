# Writing, saving and refreshing notes

Commands are `handover.py` in the skill's `scripts/`. `--output` is global and goes before the subcommand.

## Choose a document directory

- A new handover goes in `<parent>/<project>_code-handover/<project>_YYYYMMDDHHmmss/`. `python handover.py destination --root <source> [--parent <directory>]` calculates it (a relative parent is below `--root`); suggest `docs/` as the parent.
- An exact folder, or an earlier run chosen for a refresh, is used as it is.
- `index.md` sits at the root of a run and everything else under `details/`. Reuse paths the existing index links.

## Draft

Write one Markdown file per note in a temporary folder outside the destination:

```text
draft/
  index.md
  details/architecture.md
  details/<component>.md
  details/flows/<flow>.md
  gaps.json            (optional, see Gaps)
  claims.json          (optional)
```

`python handover.py example` prints the `##` headings each note needs, in order: `draft` for Korean notes, `draft_en` for any other language. The [document standard](document-standard.md) says what belongs in each note and how to write it. Beyond that:

- **Index:** the service's purpose and what its user gets, then each application or job at the same level. Name a user role only when the source supports it. Put date, source basis, scope and destination under coverage.
- **Detail note:** the business answer first. A flow keeps execution order and names caller, receiver and data at each handoff; a receiver you could not find is marked as unverified there.
- **One fact, one note.** What happens on failure, when something runs and what changes a state are explained once, with the evidence. Other notes link to it.
- **Citations:** `OrderService.java:37` in inline code, with folders in front when several files share the name. `save` shortens names, moves scattered citations to the end of the paragraph or cell, and lists full paths at the end of the note, in its language. Cite the registration for “this exists” and the call, branch or query for “this happens”. Links go only to notes and images inside the output folder.
- **Every cited line is tracked** under the sentence that cites it. `claims.json` adds deciding lines the text does not cite: `{"details/flows/order.md": {"주문 취소 조건": [{"path": "src/Order.java", "line": 12, "text": "<the complete line>"}]}}`.

## Verify whole-project coverage

Compare the index with the component map from the survey, then run these on the draft:

1. `python handover.py features --root <source> --draft <draft> <app paths>` lists routes, links and screens the draft leaves out. Routes in a file that some note cites are only counted. Add the work that matters and name the rest under coverage. Read framework route rules, custom routers, template bindings and schedules yourself; the list does not see all of them. Only when the user asks to have every function verified, follow the [item-by-item review](feature-verification.md).
2. `python handover.py gaps --root <source> --draft <draft>` lists what the author did not read, below.

`probe.py feature-inventory <paths>` lists conventional entry files; `--review <file>` checks a temporary JSON of `{"<path>": {"status": "documented|redirect|supporting|unverified", "description": "..."}}` against it.

### Gaps

Without notes, `gaps --root <source>` lists `rules` and `settings` to read first. With `--draft` it accepts an unfinished draft.

| List | What it holds | First save waits |
|---|---|---|
| `unread` | Files that cited code calls and no note cites, heaviest calculation first | yes |
| `rules` | Limits, thresholds, defaults and fallbacks in files none of whose rules a note cites, with the lines | yes |
| `settings` | Configuration that looks adjustable and is not. `notes_cite_it` marks a note that relies on an ignored file | yes |
| `unbacked` | Sentences on failure, undoing or absence that cite nothing | yes |
| `numbers` | Numbers and times that the cited files do not contain | no |
| `broken_citations` | Citations that fit several files, name a folder that does not hold the file, or pass the end of one | yes |
| `unmatched_citations` | Citations that match no source file. Nothing tracks them: correct the path unless it is another repository | no |
| `lists` | The same values, such as supported regions, written out in files of two or more areas. Say in the note on frequent changes which places change together | no |
| `skimmed`, `operations` | Calculations far from any cited line; access, limit, deploy, rollback, retention and alert code no note mentions | no |

Until they are settled the first `save --draft` into a folder writes nothing and returns them as `open_gaps`.

- **A place in the source:** read around the line, because the line alone does not say when it applies. Write what the reader would run into (the limit and what happens past it, the fallback and whether the user can tell, the switch and its default) and cite it. If no reader needs it, put the reason in `gaps.json`: `{"src/util/Formatter.java": "숫자 표시 형식이라 결과에 영향이 없음"}`. A key ending in `/` covers a folder. `*` covers everything, only when the user asked for part of the project. A `settings` row for a whole ignored file always needs a reason that names the note saying so.
- **A sentence:** it was probably written from expectation, and a successor will act on it. Read the code, search for callers, look in the seed SQL before saying something is empty. Then correct it and cite the line, link the note that does, or delete it.

These are candidates found by pattern. Say under coverage what you did not read.

## Save

`python handover.py --output <destination> save --root <source> --draft <folder>` checks everything, then publishes with the index last. The index must link every note and keep its earlier links.

- A note nobody edited is refreshed. One that was edited or written by hand stops the save: name the paths, ask, **end the turn**, and only after a yes add `--replace <name>`. A confirmed destination is not that yes.
- `gaps` in the result counts what is still open. `tracked` counts tracked claims per note; a 0 is right only for a note that just navigates.
- An unchanged sentence keeps its earlier fingerprint. Rewording one resets it, and `cleared_warnings` lists what that silenced: reread those lines. `--reviewed <note>` renews a note whose cited lines you reread and whose wording stays.
- Write images yourself under `details/assets/` before saving.
- After an interruption, use `written` and `pending`, inspect and retry.

Then run `python handover.py --output <destination> validate`: links, anchors, return links, code blocks, flowchart labels and images. Draw a flowchart in each note listed under `missing_diagrams`. Split the lines under `hard_to_read`. Compare each diagram's arrows with the source yourself.

Fingerprints live in `.code-handover/` beside the notes and can be committed. A note copied without that folder counts as handwritten. Without Python, follow the same order by hand and say that fingerprint checks were unavailable.

## Refresh changed evidence

`python handover.py --output <destination> check --root <source> [notes...]` reads the index and the notes it links, or only the named ones.

| Result | Meaning |
|---|---|
| `review` | Cited lines changed, were `reordered`, or became `ambiguous` (identical copies). Read again |
| `moved` | Same lines elsewhere. Correct the numbers at the next save |
| `changed_elsewhere` | Lines within 5 of a cited block changed (an annotation, a guard, an argument). Skim the listed statements |
| `uncited_changes` | A file in the folder of a cited file changed, was added or removed, and no checked note cites it. Decide whether a note should cover it |
| `note_issues` | `untracked`, `edited` (its claims are still checked), `missing`, `invalid_record`, `different_source_root` |

`--strict` exits 1 when something needs review or nothing was checked (`strict_failures` says why). `--format github` prints annotations; `--summary <file>` appends a Markdown report (the action passes `$GITHUB_STEP_SUMMARY`). `--discover <paths>` also lists routes no note mentions, since `check` cannot see new features.

`python handover.py --output <destination> refresh --root <source> --draft <new folder>` copies the notes into a draft, renumbers citations whose lines only moved, and writes `refresh.json` with `reread` (each stale statement and the cited lines as they are now), `nearby` and `uncited`. Correct the notes there, delete `refresh.json` or leave it (only `*.md` is read), and save with `save --draft`. A renumbered citation keeps its earlier surroundings, so a change next to it still shows until `--reviewed` (the save lists the notes under `reviewed`). A reworded statement takes them as they are now. Records keep fingerprints, not old code: `git diff` shows what a `reread` line said before. A file named in a note's inline code no longer counts as `uncited`.

For each flagged claim, reopen the code and follow the call, condition or query far enough to confirm the meaning, then update the sentence. `check` reads recorded lines closely, the lines around them as `changed_elsewhere` and the folders of cited files as `uncited_changes`. Saving a note as reviewed takes new fingerprints for both. New callers, new features and settings elsewhere need another look. Keep links to notes you did not refresh and say under coverage which those are. When submitting a note that has `claims.json` entries, supply all of them.

## JSON plan

For a program that builds the notes: `save --plan <plan.json>`, or the JSON on stdin. Run `python handover.py --output <destination> inspect index.md <notes...>` first and copy each `revision` into `previous`.

| template | sections |
|---|---|
| `index` | `title`, `overview`, `business_map`, `structure`, `stack`, `navigation`, `first_checks`, `coverage` |
| `architecture` | `title`, `boundaries`, `components`, `data_flow`, `storage`, `impact`, `evidence`, `coverage` |
| `component` | `title`, `role`, `responsibilities`, `workflow`, `troubleshooting`, `evidence`, `coverage` |
| `flow` | `title`, `outcome`, `inputs`, `data_flow`, `recovery`, `evidence`, `coverage` |

```json
{"documents": {"details/flows/order.md": {"template": "flow", "previous": "<revision>",
  "sections": {"title": "주문 취소", "outcome": "..."},
  "claims": {"취소 조건": [{"path": "src/Order.java", "line": 12, "text": "<the complete lines>"}]}}}}
```

Add `"language": "en"` to a document for the English headings. Every section is required, and so is `index.md`. An older index without `business_map` and `stack` can be replayed unchanged.
