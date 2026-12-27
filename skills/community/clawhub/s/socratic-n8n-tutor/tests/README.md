# Tests

Run from this directory:

```sh
python3 -m unittest discover -s tests
```

- `test_docs.py`: frontmatter, required session mechanics in
  SKILL.md, no em or en dashes, files under 500 lines.
- `test_curriculum.py`: 20 subskills in 4 branches, 6 verified
  catalog entries with sources, 20 exercises with full shape.
- `test_anki_export.py`: CSV source refusal, REVIEW skipping,
  GUID stability, dedupe, report counts, and a real .apkg build
  when genanki is installed (`pip install genanki`). The build
  test skips with a clear message when genanki is missing; the
  pure checks always run.
