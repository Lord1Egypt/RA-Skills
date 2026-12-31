---
name: project-map
description: "Строит карту проекта по папке: языки и строки, модули, связи импортов, циклы импортов, веса каталогов. Markdown и JSON, полностью оффлайн, без AST-парсера — импорты разбираются по тексту. Use when you need to understand a foreign repository quickly, find import cycles and see what a project is made of. Keywords: project map, structure, import cycles, architecture."
license: MIT
---

# Project Map — project map

A fast overview of a repository: what it is made of, how many modules, how they depend on each
other and whether import cycles exist. Runs offline, no dependencies to install.

## When to apply

- You are about to edit someone else's repository and need the shape of it.
- You have to explain the project structure in a report.
- You are hunting import cycles — they break tests and initialisation order.
- You need the size of the project by language and lines.

## Options

```bash
python3 skills/project-map/scripts/project_map.py --path . [--out map.md] [--json]
python3 skills/project-map/scripts/project_map.py --demo
```

- `--path` — project root (current directory by default).
- `--out` — write the markdown map to a file.
- `--json` — print the JSON map to stdout.
- `--demo` — offline sample on a built-in tree.

Exit codes: `0` — map built, `2` — directory not found, `3` — unused.

## How it works

1. Walk the tree, skipping service directories (`.git`, `node_modules`, `__pycache__`, `.venv`,
   `dist`, `build`, `.mypy_cache`, `.pytest_cache`, `.idea`, `.vscode`, `target`, `.next`, `.cache`).
2. Detect the language by extension, count files and lines per language.
3. Name modules by their path relative to the root (`pkg/a.py` → `pkg.a`).
4. Parse imports with regular expressions over the text: Python `import`/`from ... import`,
   JS/TS `import ... from`, `require(...)`, `from '...'`.
5. Resolve imports to project modules (exact name, suffix, path prefix).
6. Find cycles with a depth-first walk, path length capped at 12 nodes.
7. Emit the markdown map (language, directory and module tables, cycles) or JSON.

## Rules and why

- **No AST**: the script must run on any project without installing dependencies or knowing the
  language version. Text-level import parsing gives 90 % of the picture for typical projects.
- **Service directories are skipped**: otherwise the map is filled with `node_modules` and `.venv`.
- **Only project modules take part in cycles**: external dependencies stay out of the map.
- **Path length is capped**: protection against blow-ups on graphs with thousands of edges.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations

- Dynamic imports (`import()`, `require` with a variable) are invisible.
- Re-exports and path aliases (`@/components/...`) are not resolved to project modules.
- Python `import a.b.c` is resolved by prefix when the exact module is not found.

## Common mistakes

- A path with spaces — quote it.
- A TypeScript project with aliases: cycles will not be found; that is the alias, not a script bug.
- More than 300 modules: only the first 300 appear in markdown, the full list is in `--json`.
