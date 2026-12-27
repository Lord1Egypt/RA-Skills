"""Read the source in bounded parts or check a review against its source map."""
import argparse
import hashlib
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "references/review.md"
DIGEST = "22294da086ee0ed2ad7a630296dc07e4864d6b870230a24c9ad68c9493b27266"


def check(lines, rows):
    seen = {}
    for line in lines:
        if not line.strip():
            continue
        fields = [part.strip() for part in line.split("|")]
        if len(fields) < 3 or not all(fields):
            raise ValueError(f"Incomplete assessment for {fields[0]}")
        keys, verdict, *evidence = fields
        if verdict in {"enough", "gap"}:
            if len(evidence) != 3:
                raise ValueError(f"{keys}: provide source, observed result and standard separately or use unknown")
        elif verdict not in {"unknown", "outside"} or len(evidence) != 1:
            raise ValueError(f"{keys}: expected unknown or outside with one reason")
        for key in keys.split():
            if key not in rows or key in seen:
                raise ValueError(f"Unexpected or repeated source line {key}")
            seen[key] = (verdict, *evidence)
    missing = [k for k in rows if k not in seen]
    if missing:
        raise ValueError("Unassessed source lines: " + " ".join(missing))
    return seen


def report(rows, seen):
    for key, question in rows.items():
        verdict, *evidence = seen[key]
        print(f"{key} · {question}\n  {verdict} · " + " / ".join(evidence))
    print(f"{len(seen)} topics accounted for. Evidence and judgment require review.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--part", type=int)
    parser.add_argument("--check", type=argparse.FileType("r", encoding="utf-8"))
    args = parser.parse_args()
    entries = re.findall(r"^\| (\d+) \| (.+?) \|$", MAP.read_text(encoding="utf-8"), re.M)
    rows = dict(entries)
    if len(entries) != 47 or len(rows) != 47:
        parser.error("Incomplete source map")
    if args.check and args.part is not None:
        parser.error("Choose either reading or coverage checking")
    source = args.source or ROOT.parent / "elad-gil-review/references/eladgil.md"
    if not args.source and not source.parent.parent.exists():
        source = MAP
    raw = source.read_bytes()
    if source != MAP and hashlib.sha256(raw).hexdigest() != DIGEST:
        parser.error("Different dossier revision. Read it directly and reconcile the source map.")
    text = raw.decode("utf-8")
    size = 7200
    label = "Public map only" if source == MAP else "Original dossier"
    parts = [text[i:i + size] for i in range(0, len(text), size)]
    count = len(parts)
    ends = [hashlib.sha256(part.encode()).hexdigest()[:6] for part in parts]
    if args.check:
        if source != MAP:
            markers = next(args.check, "").split()
            if markers != ["parts", *ends]:
                present = set(markers[1:])
                missing = [str(i) for i, marker in enumerate(ends, 1) if marker not in present]
                parser.error("Missing END markers for --part " + " ".join(missing) if missing
                             else "Expected 'parts' followed by the END markers in order")
            print("Dossier end markers match. This does not prove comprehension.")
        else:
            print("Public map only. No original text verified.")
        report(rows, check(args.check, rows))
        return
    if args.part is None:
        print(f"{label}. Read --part 1 through {count}. Review all 47 topics in references/review.md.")
        if source != MAP:
            print("One part per tool result. For --check start with 'parts' and the six-character END markers in order.")
        return
    if not 1 <= args.part <= count:
        parser.error(f"Choose a part between 1 and {count}")
    tag = f"{label} {args.part}/{count}"
    print(f"BEGIN {tag}\n{parts[args.part - 1]}\nEND {tag} {ends[args.part - 1]}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
