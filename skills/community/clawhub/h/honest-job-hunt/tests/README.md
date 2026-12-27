# Tests

Run the full suite from the skill root:

```text
python3 -m unittest discover -s tests
```

No third-party packages. Stdlib only. The suite includes a
planted-fault eval for the evidence checker: each fault
class must be caught, and clean drafts must pass. Re-run
the suite after every change to a script, and fail the
build if any figure drifts.

Files:

- `test_docs.py`: frontmatter, line limits, no em/en
  dashes, fictional-data banners on examples, offline-only
  scripts, no fake-score claims.
- `test_evidence_check.py`: planted faults (inflated
  number, unbacked skill, missing evidence pointer, hidden
  text, learning without a step, wrong employer) plus the
  worked examples passing.
- `test_keyword_coverage.py`: required/preferred split,
  exact missing terms, whole-word matching, confirmed-only
  synonyms, wrapped requirement lines, top-keyword marks.
- `test_fit_gate.py`: PROCEED, STRETCH, HOLD verdicts,
  credential, degree, location, and authorization
  knockouts, override logging, the gap-verdict example.
- `test_privacy_guard.py`: git remote blocking,
  confirmation plus gitignore, salary flagging, missing
  file behavior.
