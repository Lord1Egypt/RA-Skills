"""Verify coverage of ordinary text patches; reject unsupported Git diff formats."""
import re


def require(condition, message):
    if not condition:
        raise ValueError(message)


def count(record, key):
    value = record.get(key)
    require(type(value) is int and value >= 0, "invalid count: " + key)
    return value


def inventory(meta):
    require(isinstance(meta, dict), "invalid metadata")
    for key in ("headRefOid", "baseRefOid"):
        oid = meta.get(key)
        require(isinstance(oid, str) and re.fullmatch(r"[0-9a-f]{40}", oid)
                and oid != "0" * 40, "invalid revision")
    require(meta["headRefOid"] != meta["baseRefOid"], "identical revisions")
    files = meta.get("files")
    require(isinstance(files, list) and files and len(files) == count(meta, "changedFiles"),
            "incomplete file inventory")
    expected = {}
    for item in files:
        require(isinstance(item, dict), "invalid file metadata")
        path = item.get("path")
        require(isinstance(path, str) and path.isprintable()
                and '"' not in path and '\\' not in path
                and not {"", ".", ".."}.intersection(path.split("/")), "unsupported file path")
        require(path not in expected, "duplicate inventory path")
        expected[path] = count(item, "additions"), count(item, "deletions")
    for i, key in enumerate(("additions", "deletions")):
        require(sum(pair[i] for pair in expected.values()) == count(meta, key),
                "inconsistent total: " + key)
    return expected


HUNK = re.compile(r"@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@(?: .*)?")
INDEX = re.compile(r"index [a-f0-9]{4,40}\.\.[a-f0-9]{4,40}(?: 100(?:644|755))?")


def check_section(lines, path, expected):
    # Only accept text hunks; a header alone does not prove coverage of a
    # binary, rename, submodule, mode-only change, or even an empty file.
    i = 0
    old, new = "--- a/" + path, "+++ b/" + path
    if i < len(lines) and re.fullmatch(r"(new file|deleted file) mode 100(?:644|755)", lines[i]):
        if lines[i].startswith("new"):
            old = "--- /dev/null"
        else:
            new = "+++ /dev/null"
        i += 1
    if i < len(lines) and INDEX.fullmatch(lines[i]):
        i += 1
    headers = lines[i:i+2]
    require(len(headers) == 2 and all(actual in (label, label + "\t")
                                      for actual, label in zip(headers, (old, new))),
            "missing or inconsistent file headers")
    i += 2
    add = delete = old_end = new_end = 0
    eof = set()
    require(i < len(lines), "missing text hunks")
    while i < len(lines):
        match = HUNK.fullmatch(lines[i])
        require(match, "invalid hunk header")
        a, n, b, m = (int(s) if s is not None else 1 for s in match.groups())
        # Convert Git's inclusive line numbers (zero-length ranges name
        # the preceding line instead) to zero-based half-open intervals.
        a -= int(n > 0)
        b -= int(m > 0)
        require(a >= old_end and a - old_end == b - new_end, "inconsistent hunk positions")
        require((old != "--- /dev/null" or a == n == 0) and
                (new != "+++ /dev/null" or b == m == 0), "invalid empty-side range")
        old_end, new_end = a + n, b + m
        i += 1
        changed = False
        while i < len(lines) and not lines[i].startswith("@@"):
            kind = lines[i][:1]
            require(kind in ("+", "-", " "), "invalid hunk line")
            sides = {"-"} if kind == "-" else {"+"} if kind == "+" else {"-", "+"}
            require(not eof.intersection(sides), "content after end of file")
            n -= "-" in sides
            m -= "+" in sides
            add += kind == "+"
            delete += kind == "-"
            changed |= kind != " "
            i += 1
            if i < len(lines) and lines[i] == r"\ No newline at end of file":
                eof.update(sides)
                i += 1
        require(changed and n == m == 0, "incomplete or inconsistent hunk")
    require((add, delete) == expected, "file change counts do not match")


def validate(meta, diff):
    """Raise ValueError unless metadata and all text patch sections agree."""
    remaining = inventory(meta)
    require(isinstance(diff, str) and diff.endswith("\n") and "\0" not in diff,
            "missing or incomplete diff")
    # Split only on LF: other Unicode line separators can be source text.
    lines = diff[:-1].split("\n")
    i = 0
    while i < len(lines):
        header = lines[i]
        require(header.startswith("diff --git a/"), "invalid diff header")
        # Only same-path changes are supported. Split by length rather than
        # whitespace so unquoted spaces (even ' b/') are unambiguous.
        rest = header[len("diff --git a/"):]
        path = rest[:(len(rest) - 3) // 2]
        require(rest == path + " b/" + path and path in remaining,
                "unexpected, unsupported or repeated diff path")
        start = i + 1
        i = start
        while i < len(lines) and not lines[i].startswith("diff --git "):
            i += 1
        check_section(lines[start:i], path, remaining.pop(path))
    require(not remaining, "missing file diff")
