"""Find the same list of values written out in several parts of a project.

Supported regions, categories or plans are often spelled out by the back end, each screen and a setting. Adding one
means changing all of them, and a note that names one place leaves the rest to be found in production.
"""

from collections import defaultdict
from pathlib import PurePosixPath
import re

QUOTED = re.compile(r"""(['"])([A-Za-z][\w-]{0,19})\1(?:\s*,\s*(['"])[A-Za-z][\w-]{0,19}\3){2,}""")
TOKEN = re.compile(r"""['"]([A-Za-z][\w-]{0,19})['"]""")
# A setting or default such as `regions: KR,US,JP` or `${app.regions:KR,US,JP}`.
BARE = re.compile(r"(?<![\w,.-])([A-Z][A-Z0-9_]{1,19}(?:\s*,\s*[A-Z][A-Z0-9_]{1,19}){2,})(?![\w,.-])")
LONGEST = 12
SHOWN = 8
LIMIT = 5


def values_in(line):
    found = [tuple(TOKEN.findall(match.group(0))) for match in QUOTED.finditer(line)]
    found += [tuple(part.strip() for part in match.group(1).split(",")) for match in BARE.finditer(line)]
    return {frozenset(values) for values in found if len(set(values)) == len(values) <= LONGEST}


def area(path):
    """The top folder, so that one module repeating its own constant is not counted as many places."""
    parts = PurePosixPath(path).parts
    return parts[0] if len(parts) > 1 else "."


def repeated_lists(files, written):
    """``files`` are (path, comment-free lines). Returns the lists found in at least three files of two areas."""
    places = defaultdict(dict)
    for path, lines in files:
        for number, line in enumerate(lines, 1):
            for values in values_in(line):
                places[values].setdefault(path, number)
    rows = []
    for values, found in places.items():
        if len(found) < 3 or len({area(path) for path in found}) < 2:
            continue
        ordered = sorted(found.items())
        named = sum(PurePosixPath(path).name in written for path, _ in ordered)
        rows.append({"values": sorted(values), "files_total": len(ordered), "named_in_notes": named,
                     "places": [f"{path}:{line}" for path, line in ordered[:SHOWN]]})
    rows.sort(key=lambda row: (row["named_in_notes"] - row["files_total"], row["values"]))
    return rows[:LIMIT]
