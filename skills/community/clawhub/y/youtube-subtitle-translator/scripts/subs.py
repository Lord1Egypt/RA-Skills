#!/usr/bin/env python3
"""Split an SRT or VTT file into parts to translate, and put the translation back.

Usage: subs.py split FILE WORKDIR [--size 60]
       subs.py merge FILE WORKDIR OUTPUT

split writes WORKDIR/001.json, 002.json ...: [{"id": 1, "text": "..."}, ...].
Translate each into WORKDIR/001.out.json with the same ids. merge checks that every cue is
there exactly once and writes OUTPUT with the cue numbers and times of FILE.
"""
import argparse
import json
import re
import sys
from pathlib import Path


def blocks_of(path):
    text = Path(path).read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    return re.split(r"\n[ \t]*\n+", text.strip("\n"))


def cut(block):
    """(everything up to the time line, the text), or None for a block that is not a cue."""
    lines = block.split("\n")
    # A cue's times are on its first line, or on the second under its number or name.
    for index, line in enumerate(lines[:2]):
        if re.match(r"\s*[\d:.,]+\s*-->\s*[\d:.,]+", line):
            return "\n".join(lines[: index + 1]), "\n".join(lines[index + 1 :]).strip()
    return None


def cues_of(blocks):
    """id -> (block index, head, text) for the cues that have text."""
    cues = {}
    for index, block in enumerate(blocks):
        parts = cut(block)
        if parts and parts[1]:
            cues[len(cues) + 1] = (index, *parts)
    return cues


def split(source, workdir, size):
    cues = cues_of(blocks_of(source))
    if not cues:
        sys.exit(f"{source}: no subtitle cues found")
    workdir.mkdir(parents=True, exist_ok=True)
    if any(workdir.glob("[0-9]*.json")):
        sys.exit(f"{workdir} already holds parts; use an empty directory")
    items = [{"id": key, "text": text} for key, (_, _, text) in cues.items()]
    parts = [items[start : start + size] for start in range(0, len(items), size)]
    for number, part in enumerate(parts, 1):
        (workdir / f"{number:03}.json").write_text(
            json.dumps(part, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    print(f"{len(items)} cues in {len(parts)} parts in {workdir}")


def merge(source, workdir, output):
    blocks = blocks_of(source)
    cues = cues_of(blocks)
    problems, texts = [], {}
    for path in sorted(workdir.glob("[0-9]*.out.json")):
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
            pairs = [(item["id"], item["text"]) for item in items]
        except (ValueError, KeyError, TypeError) as error:
            problems.append(f"{path.name}: not a list of id and text ({error})")
            continue
        for key, text in pairs:
            if key not in cues:
                problems.append(f"{path.name}: unknown id {key}")
            elif key in texts:
                problems.append(f"{path.name}: id {key} appears twice")
            elif not isinstance(text, str) or not text.strip():
                problems.append(f"{path.name}: id {key} is empty")
            elif "-->" in text:
                problems.append(f"{path.name}: id {key} contains a time line")
            else:
                # An empty line would end the cue.
                texts[key] = re.sub(r"\n\s*\n+", "\n", text.replace("\r", "").strip())
    missing = [key for key in cues if key not in texts]
    if missing:
        shown = ", ".join(map(str, missing[:20])) + (" ..." if len(missing) > 20 else "")
        problems.append(f"{len(missing)} cues not translated: {shown}")
    if problems:
        sys.exit("Nothing written.\n" + "\n".join(problems))
    for key, (index, head, _) in cues.items():
        blocks[index] = f"{head}\n{texts[key]}"
    Path(output).write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    print(f"{len(cues)} cues written to {output}")


def main():
    parser = argparse.ArgumentParser(description="Split and merge subtitle files for translation.")
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("split")
    first.add_argument("file")
    first.add_argument("workdir", type=Path)
    first.add_argument("--size", type=int, default=60)
    second = commands.add_parser("merge")
    second.add_argument("file")
    second.add_argument("workdir", type=Path)
    second.add_argument("output")
    args = parser.parse_args()
    if args.command == "split":
        split(args.file, args.workdir, max(1, args.size))
    else:
        merge(args.file, args.workdir, args.output)


if __name__ == "__main__":
    main()
