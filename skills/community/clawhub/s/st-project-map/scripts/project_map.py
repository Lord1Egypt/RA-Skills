#!/usr/bin/env python3
"""Project Map — карта проекта по папке: языки, модули, связи импортов, циклы.

Оффлайн, только стандартная библиотека Python 3.12. Полноценный AST не используется:
импорты разбираются регулярными выражениями по тексту.

Использование:
    python3 project_map.py --path . [--json] [--out map.md] [--demo]
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".hg", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".mypy_cache", ".pytest_cache", ".idea", ".vscode", "target", ".next", ".cache"}

EXT_LANG = {
    ".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript", ".java": "Java",
    ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".c": "C",
    ".cpp": "C++", ".h": "C/C++", ".hpp": "C++", ".swift": "Swift", ".kt": "Kotlin",
    ".sh": "Shell", ".md": "Markdown", ".html": "HTML", ".css": "CSS", ".scss": "CSS",
    ".json": "JSON", ".yml": "YAML", ".yaml": "YAML", ".toml": "TOML", ".sql": "SQL",
}

PY_IMPORT = re.compile(r"^\s*(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))", re.M)
JS_IMPORT = re.compile(r"""(?:^|\s)(?:import\s+.*?from\s+['"]([^'"]+)['"]|require\(['"]([^'"]+)['"]\)|from\s+['"]([^'"]+)['"])""", re.M)


def module_of(path: Path, root: Path) -> str:
    rel = path.relative_to(root)
    stem = rel.with_suffix("").as_posix()
    return stem.replace("/", ".")


def collect(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        out.append(p)
    return out


def analyze(root: Path) -> dict:
    files = collect(root)
    langs: dict[str, int] = {}
    loc: dict[str, int] = {}
    modules = []
    edges: dict[str, set[str]] = {}
    top_dirs: dict[str, int] = {}

    for f in files:
        lang = EXT_LANG.get(f.suffix.lower(), "other")
        langs[lang] = langs.get(lang, 0) + 1
        rel = f.relative_to(root)
        if len(rel.parts) > 1:
            top_dirs[rel.parts[0]] = top_dirs.get(rel.parts[0], 0) + 1
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            text = ""
        n_lines = text.count("\n") + 1 if text else 0
        loc[lang] = loc.get(lang, 0) + n_lines
        mod = module_of(f, root)
        modules.append({"module": mod, "path": rel.as_posix(), "lang": lang, "lines": n_lines})
        deps: set[str] = set()
        if lang == "Python":
            for m in PY_IMPORT.finditer(text):
                name = m.group(1) or m.group(2) or ""
                deps.add(name)
        elif lang in {"JavaScript", "TypeScript"}:
            for m in JS_IMPORT.finditer(text):
                name = m.group(1) or m.group(2) or m.group(3) or ""
                if name.startswith("."):
                    deps.add(name)
        edges[mod] = deps

    # циклы: упрощённый поиск по путям импортов
    known = {m["module"] for m in modules}
    cycles = []
    graph = {}
    for mod, deps in edges.items():
        resolved = set()
        for d in deps:
            if d in known:
                resolved.add(d)
            else:
                cand = d.replace("/", ".").lstrip(".")
                if cand in known:
                    resolved.add(cand)
                else:
                    for k in known:
                        if k.endswith("." + cand) or k.endswith("/" + cand):
                            resolved.add(k)
                            break
        graph[mod] = resolved

    def dfs(start: str, node: str, path: list[str], seen: set[str]) -> None:
        for nxt in sorted(graph.get(node, ())):
            if nxt == start and len(path) > 1:
                cyc = path + [nxt]
                key = tuple(sorted(cyc))
                if key not in {c["key"] for c in cycles}:
                    cycles.append({"key": key, "cycle": cyc})
            elif nxt not in path and len(path) < 12:
                dfs(start, nxt, path + [nxt], seen)

    for m in sorted(graph):
        dfs(m, m, [m], set())

    return {
        "root": str(root),
        "files": len(files),
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "lines_by_language": dict(sorted(loc.items(), key=lambda kv: -kv[1])),
        "total_lines": sum(loc.values()),
        "top_level_dirs": dict(sorted(top_dirs.items(), key=lambda kv: -kv[1])),
        "modules": sorted(modules, key=lambda m: m["module"]),
        "module_count": len(modules),
        "import_cycles": [c["cycle"] for c in cycles],
    }


def to_markdown(data: dict) -> str:
    lines = ["# Карта проекта", ""]
    lines.append(f"- Корень: `{data['root']}`")
    lines.append(f"- Файлов: {data['files']}, модулей: {data['module_count']}, строк: {data['total_lines']}")
    lines.append("")
    lines.append("## Языки")
    lines.append("")
    lines.append("| Язык | Файлов | Строк |")
    lines.append("| --- | ---: | ---: |")
    for lang, n in data["languages"].items():
        lines.append(f"| {lang} | {n} | {data['lines_by_language'].get(lang, 0)} |")
    lines.append("")
    lines.append("## Верхний уровень")
    lines.append("")
    for d, n in data["top_level_dirs"].items():
        lines.append(f"- `{d}` — {n} файлов")
    lines.append("")
    lines.append("## Модули")
    lines.append("")
    lines.append("| Модуль | Язык | Строк |")
    lines.append("| --- | --- | ---: |")
    for m in data["modules"][:300]:
        lines.append(f"| `{m['module']}` | {m['lang']} | {m['lines']} |")
    if len(data["modules"]) > 300:
        lines.append(f"| … ещё {len(data['modules']) - 300} | | |")
    lines.append("")
    lines.append("## Циклы импортов")
    lines.append("")
    if data["import_cycles"]:
        for cyc in data["import_cycles"]:
            lines.append("- " + " → ".join(f"`{c}`" for c in cyc))
    else:
        lines.append("Циклов не найдено.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="project-map",
        description="Карта проекта: языки, модули, связи импортов, циклы. Оффлайн.",
    )
    ap.add_argument("--path", default=".", help="корень проекта")
    ap.add_argument("--out", help="файл для markdown-карты")
    ap.add_argument("--json", action="store_true", help="вывести JSON-карту в stdout")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример на встроенном дереве")
    args = ap.parse_args(argv)

    if args.demo:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pkg").mkdir()
            (root / "pkg" / "a.py").write_text("from pkg.b import thing\n", encoding="utf-8")
            (root / "pkg" / "b.py").write_text("from pkg.a import other\n", encoding="utf-8")
            (root / "app.js").write_text("import x from './lib.js'\nconst y = require('./util.js')\n", encoding="utf-8")
            (root / "lib.js").write_text("export const a = 1\n", encoding="utf-8")
            (root / "util.js").write_text("export const b = 2\n", encoding="utf-8")
            (root / "README.md").write_text("# demo\n", encoding="utf-8")
            data = analyze(root)
            data["root"] = "(демо-проект)"
    else:
        root = Path(args.path).expanduser()
        if not root.is_dir():
            print(f"Каталог не найден: {root}", file=sys.stderr)
            return 2
        data = analyze(root.resolve())

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        md = to_markdown(data)
        if args.out:
            Path(args.out).write_text(md, encoding="utf-8")
            print(f"Карта записана: {args.out}")
            print(f"Файлов: {data['files']}, модулей: {data['module_count']}, "
                  f"строк: {data['total_lines']}, циклов импортов: {len(data['import_cycles'])}")
        else:
            print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
