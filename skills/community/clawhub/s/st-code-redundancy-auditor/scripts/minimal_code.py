#!/usr/bin/env python3
"""Minimal Code — эвристики лишнего кода: дубли, повторяющиеся литералы, мёртвые файлы, TODO.

Оффлайн, только стандартная библиотека Python 3.12. Эвристики, не компилятор.

Использование:
    python3 minimal_code.py --path . [--json] [--out report.md] [--demo]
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
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".git"}
CODE_EXT = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".go", ".rs",
             ".rb", ".php", ".cs", ".c", ".cpp", ".h", ".swift", ".kt", ".sh"}
LITERAL_RE = re.compile(r"""(?<![\w$])(["'])([^"'\n]{4,80})\1""")
TODO_RE = re.compile(r"(?i)\b(TODO|FIXME|HACK|XXX)\b")
BLOCK_SIZE = 6


def code_files(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in CODE_EXT and not any(x in SKIP_DIRS for x in p.parts):
            out.append(p)
    return out


def norm_line(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip())


def find_duplicates(files: list[Path], root: Path | None = None) -> list[dict]:
    def rel(p: Path) -> str:
        if root is not None:
            try:
                return p.relative_to(root).as_posix()
            except ValueError:
                pass
        return p.name
    blocks: dict[tuple[str, ...], list[tuple[Path, int]]] = {}
    for f in files:
        lines = [norm_line(l) for l in f.read_text(encoding="utf-8", errors="ignore").split("\n")]
        meaningful = [(i, l) for i, l in enumerate(lines) if l and not l.startswith("#")]
        for j in range(len(meaningful) - BLOCK_SIZE + 1):
            chunk = meaningful[j:j + BLOCK_SIZE]
            if any(l in {"}", "});", "return", "};"} for l in chunk):
                continue
            key = tuple(l for _, l in chunk)
            blocks.setdefault(key, []).append((f, chunk[0][0] + 1))
    dups = []
    for key, places in blocks.items():
        files_set = {rel(p) for p, _ in places}
        if len(files_set) >= 2:
            dups.append({
                "lines": len(key),
                "occurrences": len(places),
                "files": sorted({rel(p) for p, _ in places}),
                "sample": key[0][:120],
            })
    dups.sort(key=lambda d: (-d["lines"] * d["occurrences"], d["sample"]))
    # убираем пересекающиеся блоки
    out, seen = [], []
    for d in dups:
        if not any(d["sample"] in s["sample"] and d["lines"] <= s["lines"] for s in out):
            out.append(d)
    return out


def find_literals(files: list[Path]) -> list[dict]:
    counts: dict[str, int] = {}
    for f in files:
        text = f.read_text(encoding="utf-8", errors="ignore")
        for m in LITERAL_RE.finditer(text):
            counts[m.group(2)] = counts.get(m.group(2), 0) + 1
    repeated = [{"value": v, "count": c} for v, c in counts.items() if c >= 3]
    repeated.sort(key=lambda x: -x["count"])
    return repeated


def find_unused(files: list[Path], root: Path) -> list[dict]:
    corpus = "\n".join(f.read_text(encoding="utf-8", errors="ignore") for f in files)
    unused = []
    for f in files:
        stem = f.stem
        if stem in ("__init__", "index", "main", "setup", "conftest"):
            continue
        if corpus.count(stem) <= 1:
            unused.append({"file": f.relative_to(root).as_posix(), "reason": "имя файла больше нигде не встречается"})
    return unused


def find_todos(files: list[Path], root: Path) -> list[dict]:
    items = []
    for f in files:
        for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").split("\n"), 1):
            if TODO_RE.search(line):
                items.append({"file": f.relative_to(root).as_posix(), "line": i,
                              "text": line.strip()[:160]})
    return items


def analyze(root: Path) -> dict:
    files = code_files(root)
    dups = find_duplicates(files, root)
    literals = find_literals(files)
    unused = find_unused(files, root)
    todos = find_todos(files, root)
    removable = sum(d["lines"] * (d["occurrences"] - 1) for d in dups)
    total_lines = sum(len(f.read_text(encoding="utf-8", errors="ignore").split("\n")) for f in files)
    return {
        "root": str(root),
        "code_files": len(files),
        "total_lines": total_lines,
        "duplicate_blocks": dups,
        "repeated_literals": literals,
        "unused_files": unused,
        "todos": todos,
        "estimated_removable_lines": removable,
        "removable_share": round(removable / total_lines, 4) if total_lines else 0.0,
    }


def to_markdown(d: dict) -> str:
    L = ["# Ревью лишнего кода", ""]
    L.append(f"- Корень: `{d['root']}`")
    L.append(f"- Файлов с кодом: {d['code_files']}, строк: {d['total_lines']}")
    L.append(f"- Оценка строк, которые можно убрать: ~{d['estimated_removable_lines']} "
             f"({round(d['removable_share'] * 100, 1)} %)")
    L.append("")
    L.append("## Дублирующиеся блоки")
    L.append("")
    if d["duplicate_blocks"]:
        for b in d["duplicate_blocks"][:30]:
            L.append(f"- {b['lines']} строк × {b['occurrences']}: `{b['sample']}` — {', '.join(b['files'])}")
    else:
        L.append("Дубли не найдены.")
    L.append("")
    L.append("## Повторяющиеся литералы")
    L.append("")
    if d["repeated_literals"]:
        for l in d["repeated_literals"][:30]:
            L.append(f"- ×{l['count']}: `{l['value'][:80]}`")
    else:
        L.append("Повторов не найдено.")
    L.append("")
    L.append("## Возможно неиспользуемые файлы")
    L.append("")
    if d["unused_files"]:
        for u in d["unused_files"][:30]:
            L.append(f"- `{u['file']}` — {u['reason']}")
    else:
        L.append("Всё используется (по грубой эвристике).")
    L.append("")
    L.append("## TODO / FIXME")
    L.append("")
    if d["todos"]:
        for t in d["todos"][:30]:
            L.append(f"- `{t['file']}:{t['line']}` — {t['text']}")
    else:
        L.append("Нет.")
    L.append("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="code-redundancy-auditor",
        description="Эвристики лишнего кода: дубли, литералы, мёртвые файлы, TODO. Оффлайн.",
    )
    ap.add_argument("--path", default=".", help="корень проекта")
    ap.add_argument("--out", help="файл для markdown-отчёта")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример")
    args = ap.parse_args(argv)

    if args.demo:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dup = "\n".join(f"    total = sum(values) + 1" for _ in range(1))
            block = "def compute(values):\n    total = 0\n    for v in values:\n        total += v\n    return total\n"
            (root / "a.py").write_text(block + 'LIMIT = "timeout-30-seconds"\n', encoding="utf-8")
            (root / "b.py").write_text(block + 'LIMIT = "timeout-30-seconds"\n', encoding="utf-8")
            (root / "orphan.py").write_text("# никем не импортируется\nX = 1\n", encoding="utf-8")
            (root / "main.py").write_text("import a\nimport b\nLIMIT = 'timeout-30-seconds'\n# TODO: вынести в utils\n", encoding="utf-8")
            data = analyze(root)
            data["root"] = "(демо-проект)"
    else:
        root = Path(args.path).expanduser()
        if not root.is_dir():
            print(f"Каталог не найден: {root}")
            return 2
        data = analyze(root.resolve())

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        md = to_markdown(data)
        if args.out:
            Path(args.out).write_text(md, encoding="utf-8")
            print(f"Отчёт записан: {args.out}")
            print(f"Файлов: {data['code_files']}, дублей: {len(data['duplicate_blocks'])}, "
                  f"литералов: {len(data['repeated_literals'])}, "
                  f"неиспользуемых: {len(data['unused_files'])}, "
                  f"убрать можно ~{data['estimated_removable_lines']} строк "
                  f"({round(data['removable_share'] * 100, 1)} %)")
        else:
            print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
