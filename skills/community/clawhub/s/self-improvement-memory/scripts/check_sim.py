#!/usr/bin/env python3
"""Read-only check of a Self-Improvement Memory folder.

Usage: python3 check_sim.py <memory folder>

Reports notes missing from index.md, index lines without a note, index
lines whose status, open/pending state or last-attempt date disagree with
the note, malformed identities/frontmatter, and unreadable data.
Open/pending attempts are notices unless the note claims to be resolved.
Exit code 1 when the index and the notes disagree, 0 otherwise.
Writes nothing.
"""
import re
import sys
from pathlib import Path

NOTE_RE = re.compile(r"^P-\d{3,}-.+\.md$")
ROW_RE = re.compile(r"^\|\s*\[(P-\d{3,})\]\(([^)]+)\)\s*\|(.*)\|\s*$")
ATTEMPT_RE = re.compile(r"^## Attempt (\d{4}-\d{2}-\d{2})\b(.*)$", re.M)
FIELD_RE = re.compile(r"^- \*\*([A-Za-z /]+):\*\*[ \t]*(.*)$", re.M)
CLOSED_RE = re.compile(r"(?:none|no|-)(?:\s+\([^\n]+\))?[.!?]?", re.I)


def frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None
    fields = {}
    for line in lines[1:end]:
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def closed(value):
    """Recognize explicit empty/disposition markers, never free-text meaning."""
    return bool(CLOSED_RE.fullmatch(value.strip()))


def pending(fields):
    observed = fields.get("Observed", "").strip()
    return not observed or observed.lower().startswith("pending") or closed(observed)


def open_check(fields):
    value = fields.get("Open", "").strip()
    return bool(value) and not closed(value)


def read_text(path, problems):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        problems.append(f"{path.name}: cannot read ({type(error).__name__})")
        return None


def attempts(text):
    marks = list(ATTEMPT_RE.finditer(text))
    for i, mark in enumerate(marks):
        stop = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        fields = {k.strip(): v.strip() for k, v in FIELD_RE.findall(text[mark.end():stop])}
        yield mark.group(1), mark.group(2).strip(), fields


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip())
        return 2
    root = Path(argv[1]).expanduser()
    index = root / "index.md"
    problems, notices = [], []
    index_text = read_text(index, problems)
    if index_text is None:
        print("INDEX  " + problems[0])
        return 1
    rows = {}
    for line_number, line in enumerate(index_text.splitlines(), 1):
        match = ROW_RE.match(line)
        if match:
            # A Markdown-escaped literal pipe belongs to its free-text cell.
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", match.group(3))]
            note_id = match.group(1)
            if note_id in rows:
                problems.append(f"{note_id}: duplicate index row at line {line_number}")
                continue
            if len(cells) != 4:
                problems.append(f"{note_id}: expected 4 index cells after note link, got {len(cells)}")
            rows[note_id] = (match.group(2), cells)

    notes = {}
    try:
        paths = sorted(root.iterdir())
    except OSError as error:
        print(f"INDEX  {root}: cannot read directory ({type(error).__name__})")
        return 1
    for path in paths:
        if not NOTE_RE.match(path.name):
            continue
        text = read_text(path, problems)
        if text is None:
            continue
        meta = frontmatter(text)
        if meta is None or not all(meta.get(k) for k in ("id", "name", "status", "opened")):
            problems.append(f"{path.name}: frontmatter needs id, name, status and opened")
            continue
        note_id = meta["id"]
        filename_id = "-".join(path.name.split("-", 2)[:2])
        if note_id != filename_id:
            problems.append(f"{path.name}: filename id {filename_id}, note id {note_id}")
        if meta["status"] not in ("open", "resolved", "parked"):
            problems.append(f"{path.name}: invalid status {meta['status']!r}")
        if note_id in notes:
            problems.append(f"{path.name}: id {note_id} also used by {notes[note_id][0].name}")
            continue
        notes[note_id] = (path, meta, list(attempts(text)))

    for note_id, (path, meta, tried) in notes.items():
        if note_id not in rows:
            problems.append(f"{note_id}: no line in index.md")
        else:
            link, cells = rows[note_id]
            if Path(link).name != path.name:
                problems.append(f"{note_id}: index links {link}, file is {path.name}")
            if cells and cells[0] != meta["status"]:
                problems.append(f"{note_id}: index status {cells[0]!r}, note status {meta['status']!r}")
            last = max((date for date, _, _ in tried), default=None)
            if last and len(cells) == 4 and cells[-1] != last:
                problems.append(f"{note_id}: index last attempt {cells[-1]}, note {last}")
            # Compare presence, not wording: index summaries may paraphrase checks.
            has_open = any(pending(f) or open_check(f) for _, _, f in tried)
            if len(cells) == 4 and (not closed(cells[2])) != has_open:
                problems.append(f"{note_id}: index open predictions disagree with note open/pending state")
            if len(cells) == 4 and not cells[2]:
                problems.append(f"{note_id}: index open predictions is empty; use none or a summary")
        if not tried:
            notices.append(f"{note_id}: no attempts yet")
        for date, title, fields in tried:
            still_open = fields.get("Open", "")
            if pending(fields):
                notices.append(f"{note_id} {date} {title}: outcome pending")
            if open_check(fields):
                notices.append(f"{note_id} {date} {title}: open: {still_open}")
        if meta["status"] == "resolved" and not tried:
            problems.append(f"{note_id}: resolved, but no attempts provide evidence")
        if meta["status"] == "resolved" and any(pending(f) or open_check(f) for _, _, f in tried):
            problems.append(f"{note_id}: resolved, but an attempt is still pending or open")

    for note_id in rows:
        if note_id not in notes:
            problems.append(f"{note_id}: index line without a note file")

    print(f"{len(notes)} notes, {sum(len(n[2]) for n in notes.values())} attempts")
    for line in problems:
        print("INDEX  " + line)
    for line in notices:
        print("OPEN   " + line)
    if not problems:
        print("index and notes agree")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
