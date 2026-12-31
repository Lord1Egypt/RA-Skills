---
name: code-redundancy-auditor
description: "Ищет лишний код: дублирующиеся блоки, повторяющиеся литералы, возможно неиспользуемые файлы, TODO/FIXME. Даёт оценку, сколько строк можно убрать. Эвристики по тексту, оффлайн, без компилятора. Use when you need to slim down code, find copy-paste and remove dead files before a release. Keywords: minimal code, dead code, duplicates, refactoring."
license: MIT
---

# Minimal Code — dead code review

Finds what can be removed without changing behaviour and estimates the size of the win. Text-level
heuristics: no compiler, no test run, fully offline.

## When to apply

- The code has grown but the tasks are the same — time to slim it.
- Refactoring before a release: find copy-paste that has drifted across files.
- Check that no file is left unimported.
- A quick pass over TODO/FIXME before handing the work over.

## Options

```bash
python3 skills/code-redundancy-auditor/scripts/minimal_code.py --path . [--out review.md] [--json]
python3 skills/code-redundancy-auditor/scripts/minimal_code.py --demo
```

- `--path` — project root.
- `--out` — write the markdown report to a file.
- `--json` — print the JSON report to stdout.
- `--demo` — offline sample on a built-in project.

Exit codes: `0` — report built, `2` — directory not found, `3` — unused.

## How it works

1. Collect code files by extension (py, js, ts, java, go, rs, php, cs, c, cpp, sh and more),
   skipping `.git`, `node_modules`, `__pycache__`, `.venv`, `dist`, `build`.
2. **Duplicates**: normalise whitespace, slide a window over 6 meaningful lines; a block that shows
   up in two or more files is a duplicate.
3. **Literals**: collect string literals of 4–80 characters; those seen 3+ times deserve a constant.
4. **Unused files**: if the file stem never appears in the corpus, it is a deletion candidate.
5. **TODO/FIXME/HACK/XXX**: collect with file and line numbers.
6. Estimate removable lines as `block length × (occurrences − 1)`.

## Rules and why

- **Six-line blocks**: shorter matches are accidental, longer ones rarely repeat verbatim.
- **Blank lines and comments are dropped** from the comparison: formatting is not duplication.
- **Across different files only**: repetition inside one file is a loop, not copy-paste.
- **"Unused" means candidate**: the name may come from a config, a template or a test — a human decides.
- **The line estimate is an upper bound**: a ceiling of savings, not a promise.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations

- Text heuristics: dynamic calls and DI containers are invisible.
- It understands the syntax of all listed languages but is tuned for one language per project.
- "Unused files" is a name heuristic: entrypoints (`main`, `setup`, `__init__`) are excluded, the rest
  must be checked by eye.

## Common mistakes

- Expecting the script to delete code: it only counts and shows. Deleting is a human decision.
- Tests live in `tests/` and are imported dynamically — check the candidates before removing.
- Windows: `python3` may be called `python`.
