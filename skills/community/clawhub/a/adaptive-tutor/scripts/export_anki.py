"""Export one UTF-8 JSON list to an Anki tab-delimited text file."""
import argparse
import csv
import html
import json
import re
import unicodedata
from pathlib import Path

NOTE_TYPES = {
    "basic": "Basic",
    "reverse": "Basic (and reversed card)",
    "cloze": "Cloze",
}
# Support simple, non-nested deletions with an optional hint.
DELETION = re.compile(r"\{\{c[1-9][0-9]*::([^{}]+?)\}\}")


def field(value):
    return (html.escape(value, quote=False)
            .replace("\r\n", "\n").replace("\r", "\n")
            .replace("\n", "<br>").replace("\t", "&#9;"))


def validate_cloze(front, position):
    matches = DELETION.findall(front)
    remaining = DELETION.sub("", front)
    if (not matches or "{{c" in remaining or "}}" in remaining
            or any(not value.split("::", 1)[0].strip() for value in matches)):
        raise ValueError(f"note {position}: expected simple cloze text such as {{{{c1::word}}}}")


def export(source, destination, mode):
    notes = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(notes, list) or not notes:
        raise ValueError("expected a nonempty JSON list of notes")

    seen = {}
    rows = []
    for index, note in enumerate(notes, 1):
        if not isinstance(note, dict) or note.keys() - {"front", "back", "tags"}:
            raise ValueError(f"note {index}: use only front, back and tags")
        front, back, tags = note.get("front"), note.get("back", ""), note.get("tags", [])
        if not isinstance(front, str) or not front.strip() or not isinstance(back, str):
            raise ValueError(f"note {index}: expected a nonempty front and text back")
        if mode == "cloze":
            validate_cloze(front, index)
        elif not back.strip():
            raise ValueError(f"note {index}: missing back")
        if not isinstance(tags, list) or any(
            not isinstance(t, str) or not t or re.search(r"\s", t) for t in tags
        ):
            raise ValueError(f"note {index}: supply a list of tags without spaces")
        if any(re.search(r"[\x00\ud800-\udfff]", value) for value in (front, back, *tags)):
            raise ValueError(f"note {index}: invalid Unicode or null character")
        key = unicodedata.normalize("NFC", " ".join(front.split()))
        if key in seen:
            raise ValueError(f"note {index}: duplicate first field of note {seen[key]}")
        seen[key] = index
        rows.append([field(front.strip()), field(back.strip()), " ".join(dict.fromkeys(tags))])

    columns = "Text\tBack Extra" if mode == "cloze" else "Front\tBack"
    with destination.open("x", encoding="utf-8", newline="") as stream:
        stream.write(f"#separator:Tab\n#html:true\n#notetype:{NOTE_TYPES[mode]}\n")
        stream.write(f"#tags column:3\n#columns:{columns}\tTags\n")
        writer = csv.writer(stream, delimiter="\t", quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerows(rows)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="JSON list of front, back and optional tags")
    parser.add_argument("destination", type=Path, help="new .txt file (never overwritten)")
    parser.add_argument("--mode", choices=NOTE_TYPES, default="basic")
    args = parser.parse_args()
    try:
        count = export(args.source, args.destination, args.mode)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Exported {count} notes ({args.mode}). Check the import preview and duplicate policy.")


if __name__ == "__main__":
    main()
