"""Plan per-entry regression work from an ordered, reviewed evidence ledger."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def labels(values):
    return (isinstance(values, list) and values and all(map(text, values))
            and len(values) == len(set(values)))


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def plan(data):
    entries, inputs = data["entries"], data["inputs"]
    require(isinstance(entries, dict) and entries and all(map(text, entries)), "invalid entries")
    require(isinstance(inputs, dict), "invalid inputs")
    require(isinstance(data["cases"], list) and data["cases"], "empty cases")
    cells = {}
    ids = set()
    for case in data["cases"]:
        key, deps = case["id"], case["depends"]
        require(text(key) and key not in ids, "invalid or duplicate case")
        ids.add(key)
        require(text(case["question"]) and labels(case["checks"]) and labels(deps), key)
        priority = case.get("priority", 100)
        require(type(priority) is int and priority >= 0, "invalid priority")
        for entry, revision in entries.items():
            require(text(revision), "missing entry revision")
            facts = {name: inputs[name] for name in deps}
            require(all(v is None or text(v) for v in facts.values()), "bad dependency")
            missing = [name for name, value in facts.items() if value is None]
            token = digest([key, case["question"], case["checks"], entry, revision, facts])
            cells[key, entry] = dict(case=key, entry=entry, priority=priority, fingerprint=token,
                                     missing=missing, question=case["question"], status="untested")

    # Last observation in append order wins, including an interrupted rerun.
    seen = set()
    for run in data.get("runs", []):
        cell = cells[run["case"], run["entry"]]
        require(text(run["id"]) and run["id"] not in seen, "reused observation id")
        seen.add(run["id"])
        require(text(run["build"]) and text(run["evidence"]), "missing build or evidence")
        status = run["outcome"]
        require(status in ("passed", "failed", "partial", "blocked"), "bad outcome")
        require(text(run["fingerprint"]), "missing fingerprint")
        if cell["fingerprint"] != run["fingerprint"]:
            status = "retest"
        cell.update(status=status, last=run)

    order = ["failed", "partial", "blocked", "retest", "untested", "passed"]
    for cell in cells.values():
        if cell["missing"]:
            cell["status"] = "blocked"
    rows = sorted(cells.values(), key=lambda c: (order.index(c["status"]), c["priority"]))
    counts = Counter(row["status"] for row in rows)
    return {"scope": "reviewed ledger only", "total": len(rows), "counts": dict(counts),
            "scored": sum(counts[s] for s in ("passed", "partial", "failed")),
            "queue": [r for r in rows if r["status"] != "passed"],
            "passed": [r for r in rows if r["status"] == "passed"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--require-pass", action="store_true")
    args = parser.parse_args()
    try:
        result = plan(json.loads(args.ledger.read_text(encoding="utf-8-sig")))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.require_pass and result["queue"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
