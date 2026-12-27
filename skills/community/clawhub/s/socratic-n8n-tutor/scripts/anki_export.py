#!/usr/bin/env python3
"""Build Anki decks from a reviewed card CSV.

Input CSV columns: question, answer, source, tags, branch.

Rules enforced by this script, from the skill's Anki chain:

- Every row must carry a source. A row with an empty source refuses
  the whole build: nothing is written and the refusal names the row.
- A row whose source is exactly REVIEW was flagged during review
  and is not trusted. It is skipped, counted in the build report,
  and never becomes a card.
- One fact per card is the author's job; this script dedupes on
  GUID, so duplicate questions collapse to one card.
- GUIDs are stable: the first 63 bits of SHA-256 over deck name
  plus question text. Re-exports update cards in place and keep
  review history instead of duplicating.
- Model and deck IDs are fixed constants. Never change them for the
  same deck format, or Anki will create duplicate Note Types.

Output: one .apkg per branch plus a combined deck, and a build
report listing card counts per branch and subskill and any REVIEW
rows skipped.

Only dependency beyond the standard library is genanki:
    pip install genanki

Usage:
    python3 anki_export.py cards.csv [--out-dir decks]
"""

import argparse
import csv
import hashlib
import os
import sys

MODEL_ID = 1607392319
MODEL_NAME = "Socratic n8n Tutor"

DECK_IDS = {
    "foundations": 2059400111,
    "core-building": 2059400112,
    "production-hardening": 2059400113,
    "ai-agents": 2059400114,
    "combined": 2059400110,
}

BRANCH_DECK_NAMES = {
    "foundations": "n8n::Foundations",
    "core-building": "n8n::Core Building",
    "production-hardening": "n8n::Production Hardening",
    "ai-agents": "n8n::AI Agents",
    "combined": "n8n",
}

REQUIRED_COLUMNS = ("question", "answer", "source", "tags", "branch")


class Refusal(Exception):
    """Raised when the CSV fails the source check. Nothing is built."""


def guid_for(deck_name, question):
    """Stable 63-bit GUID from deck name plus question text."""
    digest = hashlib.sha256((deck_name + "\n" + question).encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") & ((1 << 63) - 1)


def subskill_of(tags):
    """Return the subskill tag value, or 'unassigned' when absent."""
    for tag in tags.split():
        if tag.startswith("subskill:"):
            return tag[len("subskill:"):]
    return "unassigned"


def parse_csv(path):
    """Read the CSV and return a list of row dicts with line numbers."""
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise Refusal("CSV has no header row.")
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise Refusal("CSV is missing columns: %s" % ", ".join(missing))
        rows = []
        for lineno, row in enumerate(reader, start=2):
            rows.append({
                "lineno": lineno,
                "question": (row.get("question") or "").strip(),
                "answer": (row.get("answer") or "").strip(),
                "source": (row.get("source") or "").strip(),
                "tags": (row.get("tags") or "").strip(),
                "branch": (row.get("branch") or "").strip(),
            })
        return rows


def validate_rows(rows):
    """Split rows into (usable, skipped).

    Raises Refusal when any row lacks a source, or when a row's
    branch is unknown. REVIEW rows are skipped, never built.
    """
    usable = []
    skipped = []
    for row in rows:
        if not row["question"] or not row["answer"]:
            raise Refusal(
                "Row %d has an empty question or answer." % row["lineno"]
            )
        if not row["source"]:
            raise Refusal(
                "Row %d (%r) has no source. Every card answer must "
                "trace to a cited n8n docs page or the learner's own "
                "demonstrated answer. Nothing was built."
                % (row["lineno"], row["question"][:60])
            )
        if row["source"] == "REVIEW":
            skipped.append(row)
            continue
        if row["branch"] not in BRANCH_DECK_NAMES or row["branch"] == "combined":
            raise Refusal(
                "Row %d has unknown branch %r. Rows belong to one of "
                "the four branch decks; the combined deck is derived. "
                "Known branches: foundations, core-building, "
                "production-hardening, ai-agents."
                % (row["lineno"], row["branch"])
            )
        usable.append(row)
    if not usable:
        raise Refusal("No usable rows: every row was flagged REVIEW.")
    return usable, skipped


def dedupe_rows(rows):
    """Collapse duplicate questions within a branch to one row."""
    seen = set()
    kept = []
    for row in rows:
        key = (row["branch"], row["question"])
        if key in seen:
            continue
        seen.add(key)
        kept.append(row)
    return kept


def build_report(usable, skipped, outputs):
    """Render the build report text."""
    per_branch = {}
    per_subskill = {}
    for row in usable:
        per_branch[row["branch"]] = per_branch.get(row["branch"], 0) + 1
        sub = "%s/%s" % (row["branch"], subskill_of(row["tags"]))
        per_subskill[sub] = per_subskill.get(sub, 0) + 1
    lines = ["Anki export report", ""]
    lines.append("Cards built: %d" % len(usable))
    for branch in sorted(per_branch):
        lines.append("  %s: %d" % (branch, per_branch[branch]))
    lines.append("")
    lines.append("Per subskill:")
    for sub in sorted(per_subskill):
        lines.append("  %s: %d" % (sub, per_subskill[sub]))
    lines.append("")
    lines.append("Files written:")
    for path in outputs:
        lines.append("  %s" % path)
    lines.append("")
    lines.append("REVIEW rows skipped: %d" % len(skipped))
    for row in skipped:
        lines.append(
            "  line %d: %r" % (row["lineno"], row["question"][:60])
        )
    return "\n".join(lines) + "\n"


def build_decks(rows, out_dir):
    """Build the .apkg files. Requires genanki. Returns output paths."""
    try:
        import genanki
    except ImportError:
        print(
            "genanki is not installed. Install it once with: "
            "pip install genanki",
            file=sys.stderr,
        )
        return None

    model = genanki.Model(
        MODEL_ID,
        MODEL_NAME,
        fields=[
            {"name": "Question"},
            {"name": "Answer"},
            {"name": "Source"},
        ],
        templates=[
            {
                "name": "Card 1",
                "qfmt": "{{Question}}",
                "afmt": (
                    "{{FrontSide}}"
                    "<hr id=answer>"
                    "{{Answer}}"
                    "<div style='color: grey; font-size: small;'>"
                    "{{Source}}</div>"
                ),
            },
        ],
        css=".card { font-family: sans-serif; font-size: 20px; }",
    )

    os.makedirs(out_dir, exist_ok=True)
    outputs = []
    branches = sorted({row["branch"] for row in rows})
    deck_specs = [(b, BRANCH_DECK_NAMES[b]) for b in branches]
    deck_specs.append(("combined", BRANCH_DECK_NAMES["combined"]))

    for branch, deck_name in deck_specs:
        if branch == "combined":
            deck_rows = rows
        else:
            deck_rows = [r for r in rows if r["branch"] == branch]
        deck = genanki.Deck(DECK_IDS[branch], deck_name)
        for row in deck_rows:
            note = genanki.Note(
                model=model,
                fields=[row["question"], row["answer"], row["source"]],
                guid=guid_for(deck_name, row["question"]),
                tags=[t for t in row["tags"].split() if t],
            )
            deck.add_note(note)
        filename = "%s.apkg" % ("n8n-combined" if branch == "combined" else branch)
        path = os.path.join(out_dir, filename)
        genanki.Package(deck).write_to_file(path)
        outputs.append(path)
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Anki decks from a card CSV.")
    parser.add_argument("csv", help="Reviewed card CSV.")
    parser.add_argument("--out-dir", default="decks", help="Output directory.")
    args = parser.parse_args(argv)

    try:
        rows = parse_csv(args.csv)
        usable, skipped = validate_rows(rows)
    except Refusal as exc:
        print("REFUSED: %s" % exc, file=sys.stderr)
        return 2
    usable = dedupe_rows(usable)

    outputs = build_decks(usable, args.out_dir)
    if outputs is None:
        return 1
    report = build_report(usable, skipped, outputs)
    print(report, end="")
    with open(os.path.join(args.out_dir, "build-report.txt"), "w", encoding="utf-8") as handle:
        handle.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
