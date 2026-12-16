"""Where a value or setting is decided and where it is read, grouped by part of the project.

"If I set a creator to INACTIVE, where does it disappear?" is answered by the places that compare or filter on the
value, and by the places that read the same data without that check. Listing both, per module, keeps a note from
naming the one place the author happened to read.
"""

from collections import defaultdict
from pathlib import PurePosixPath
import re

from path_roles import is_test_path
from source_lex import uncomment_lines

CHECKS = re.compile(r"==|!=|\.equals(?:IgnoreCase)?\(|\bWHERE\b|\bAND\b|\bOR\b|\bIN\s*\(|\bNOT\s+IN\b|\bfilter\w*\s*\("
                    r"|\bif\s*\(|\bcase\b|\bwhen\b|\bcontains\(|\bincludes\(|\?\s|\bis\w*\("
                    r"|\b(?:find|count|exists|delete|get|select|query)\w*By\w*\(", re.I)
COMPARES = re.compile(r"==|!=|<>|\.equals(?:IgnoreCase)?\(|\bWHERE\b|\bHAVING\b|\bNOT\s+IN\b", re.I)
SKIPPED_SUFFIXES = {".md", ".txt", ".rst", ".adoc"}
SETTING_SUFFIXES = {".yml", ".yaml", ".properties", ".conf", ".toml"}
CODE_ROWS = 12


def kind_of(path, line, term):
    """`defines`, `checks`, `sets` or `mentions`, from the shape of the line around the term."""
    stripped = line.strip()
    if PurePosixPath(path).suffix.lower() in SETTING_SUFFIXES:
        return "defines"
    if re.match(rf"{re.escape(term)}\s*(?:\(|,|;|$)", stripped):
        return "defines"  # an enum constant or a list entry
    name = re.escape(term)
    # The value assigned or passed to something that changes state: `status = INACTIVE`, `updateStatus(id, INACTIVE)`.
    # SQL `SET status = 'X'` and `VALUES (` set it too; a `WHERE` or a comparison makes the line a check instead.
    if re.search(rf"\bSET\s+\w+\s*=\s*'?{name}", line, re.I) or re.search(r"\bVALUES\s*\(", line):
        return "sets"
    # A null guard or a default (`x != null`, `x ?? 0`) handles a missing value; it decides nothing about this one.
    if re.search(rf"{name}\s*(?:[!=]==?\s*(?:null|undefined|None)\b|\?\?)|\b(?:null|None)\s*[!=]==?\s*[\w.]*{name}\b", line):
        return "mentions"
    if COMPARES.search(line):
        return "checks"
    if stripped.startswith("@"):
        return "checks" if CHECKS.search(line) else "defines"
    if re.search(rf"(?<![=!<>])=\s*['\"]?[\w.]*{name}\b(?!\s*[(.=!<>%+*/-])|\b(?:set|update|change|mark)\w*\s*\([^)]*{name}",
                 line, re.I):
        return "sets"
    if CHECKS.search(line):
        return "checks"
    return "mentions"


MANIFESTS = ("pom.xml", "build.gradle", "build.gradle.kts", "package.json", "go.mod", "pyproject.toml")


def area(path, root=None):
    """The module a file belongs to: the top folder, or its subfolder when that is a module of its own."""
    parts = PurePosixPath(path).parts
    if len(parts) < 2:
        return "."
    if len(parts) > 2 and root is not None and any((root / parts[0] / parts[1] / name).is_file() for name in MANIFESTS):
        return "/".join(parts[:2])
    return parts[0]


def find_reach(files, terms, limit=CODE_ROWS, root=None):
    """``files`` yields (path, lines). Returns rows grouped by area, with counts per kind."""
    pattern = re.compile("|".join(rf"(?<![\w-]){re.escape(term)}(?![\w-])" for term in terms))
    areas = defaultdict(lambda: {"counts": defaultdict(int), "rows": []})
    tests = 0
    for path, lines in files:
        if PurePosixPath(path).suffix.lower() in SKIPPED_SUFFIXES:
            continue
        if is_test_path(PurePosixPath(path)):
            tests += sum(1 for line in lines if pattern.search(line))
            continue
        for number, line in enumerate(lines, 1):
            found = pattern.search(line)
            if not found:
                continue
            kind = kind_of(path, line, found[0])
            group = areas[area(path, root)]
            group["counts"][kind] += 1
            if len(group["rows"]) < limit:
                group["rows"].append({"path": path, "line": number, "kind": kind, "text": line.strip()[:160]})
    ordered = sorted(areas.items(), key=lambda item: -sum(item[1]["counts"].values()))
    checked = [name for name, group in ordered if group["counts"].get("checks")]
    return {"terms": terms, "checked_in": checked,
            **({"never_checked": True} if ordered and not checked else {}),
            "areas": [{"area": name, "counts": dict(group["counts"]), "rows": group["rows"]} for name, group in ordered],
            "test_lines": tests,
            "next": "Read each `checks` row: it decides where the value takes effect. An area that reads the same data "
                    "with no `checks` row may ignore the value; open its query before saying so. `never_checked` means "
                    "nothing compares or filters on it: it may be stored and shown but never used."}


def reach(root, args, result, source_files, read_text):
    terms = [args.term, *args.also]
    if any(not term.strip() for term in terms):
        raise ValueError("reach needs a nonempty value or setting name")

    def files():
        for index, relative in enumerate(source_files(root, args)):
            if index == args.max_files:
                result["coverage"]["stopped_at"] = "file limit"
                return
            lines = read_text(root, relative, result["coverage"])
            if lines is None:
                continue
            try:
                lines = uncomment_lines(relative, lines)
            except ValueError:
                pass  # a file type without a comment filter is read as it is
            yield relative.as_posix(), lines

    result.update(find_reach(files(), terms, args.limit, root))
