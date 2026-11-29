#!/usr/bin/env python3
"""Read-only check of a Self-Improvement Memory folder.

Usage: python3 check_sim.py <memory folder>

Reports notes missing from index.md, index lines without a note, index
lines whose status or last-attempt date disagree with the note, notes with
broken frontmatter, and attempts whose outcome is still pending or open.
Exit code 1 when the index and the notes disagree, 0 otherwise.
Writes nothing.
"""
import re
import sys
from pathlib import Path

NOTE_RE = re.compile(r"^P-\d{3,}-.+\.md$")
ROW_RE = re.compile(r"^\|\s*\[(P-\d{3,})\]\(([^)]+)\)\s*\|(.*)\|\s*$")
ATTEMPT_RE = re.compile(r"^## Attempt (\d{4}-\d{2}-\d{2})\b(.*)$", re.M)
FIELD_RE = re.compile(r"^- \*\*([A-Za-z /]+):\*\*\s*(.*)$", re.M)


def frontmatter(text):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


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
    if not index.is_file():
        print(f"no index.md in {root}")
        return 1

    problems, notices = [], []
    rows = {}
    for line in index.read_text(encoding="utf-8").splitlines():
        match = ROW_RE.match(line)
        if match:
            cells = [c.strip() for c in match.group(3).split("|")]
            rows[match.group(1)] = (match.group(2), cells)

    notes = {}
    for path in sorted(root.iterdir()):
        if not NOTE_RE.match(path.name):
            continue
        text = path.read_text(encoding="utf-8")
        meta = frontmatter(text)
        if meta is None or not all(k in meta for k in ("id", "name", "status", "opened")):
            problems.append(f"{path.name}: frontmatter needs id, name, status and opened")
            continue
        note_id = meta["id"]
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
            if last and cells and cells[-1] != last:
                problems.append(f"{note_id}: index last attempt {cells[-1]}, note {last}")
        if not tried:
            notices.append(f"{note_id}: no attempts yet")
        for date, title, fields in tried:
            observed = fields.get("Observed", "")
            still_open = fields.get("Open", "")
            if not observed or observed.lower().startswith("pending"):
                notices.append(f"{note_id} {date} {title}: outcome pending")
            elif still_open and still_open.lower() not in ("none", "-", "no"):
                notices.append(f"{note_id} {date} {title}: open: {still_open}")
        if meta["status"] == "resolved" and any(
            not f.get("Observed")
            or f.get("Observed", "").lower().startswith("pending")
            or f.get("Open", "none").lower() not in ("none", "-", "no", "")
            for _, _, f in tried
        ):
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
