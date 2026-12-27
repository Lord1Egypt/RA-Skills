# Tests

Stdlib only. No install, no network.

```text
python3 -m unittest discover -s tests -v
```

From the skill root. `test_sow_check.py` covers the checker
with planted faults (missing sections, placeholder prices,
unconfirmed prices, missing revision cap, missing IP on
payment, missing disclaimer, signed-file notice) plus the
shipped example files, which must pass their own checker.
`test_draft_guard.py` covers the hook (signed-file edits,
sends, mass deletes, malformed input failing open).
`test_docs.py` covers repo hygiene: frontmatter name and
description length, SKILL.md under 500 lines, no em or en
dashes in any doc or script, disclaimer in every client
template, scripts that compile, valid hooks JSON.
