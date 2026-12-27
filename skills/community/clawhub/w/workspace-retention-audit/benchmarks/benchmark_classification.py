"""Synthetic classifier-only benchmark. Run from repository root with Python3.9+.

No target scan, mutation, dependencies or private paths. Measures legacy path
rescanning against inherited directory context; NOT end-to-end inventory speed.
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import workspace_inventory as inventory


def legacy_classify(path, kind):
    """Frozen pre-2.1 decision order for timing, without new helper overhead."""
    protected = inventory._protection(path)
    if protected:
        return protected[0], protected[1], False
    if kind in {"regular", "directory"} and any(
            part.lower() in inventory._GENERATED for part in path.split("/")):
        return "REVIEW_GENERATED", "generated_name_hint_requires_manual_checks", True
    return "UNKNOWN", "no_retention_or_safety_evidence", False


def fixture(depth, leaves, protected=False):
    prefix = ["src" if protected else "plain0"]
    prefix += ["plain" + str(i) for i in range(1, depth)]
    rows = []
    parent = "."
    for name in prefix:
        path = name if parent == "." else parent + "/" + name
        rows.append((path, parent, name, "directory"))
        parent = path
    for i in range(leaves):
        name = "item" + str(i) + ".blob"
        rows.append((parent + "/" + name, parent, name, "regular"))
    return rows


def legacy(rows):
    return [legacy_classify(path, kind) for path, parent, name, kind in rows]


def inherited(rows):
    contexts = {".": (None, False)}
    output = []
    for path, parent, name, kind in rows:
        context = inventory._child_context(name, *contexts[parent])
        if kind == "directory":
            contexts[path] = context
        output.append(inventory._classification(kind, *context))
    return output


def median_seconds(fn, rows, repeats):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn(rows)
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if not 1 <= args.repeats <= 30:
        parser.error("repeats must be 1..30")
    results = []
    # Leaf depth <=32 and total entries <10000, matching helper ceilings.
    for depth, protected in ((1, False), (30, False), (30, True)):
        rows = fixture(depth, 9000, protected)
        assert legacy(rows) == inherited(rows), "classifier mismatch"
        before = median_seconds(legacy, rows, args.repeats)
        after = median_seconds(inherited, rows, args.repeats)
        # Component checks are exact for these neutral/protected fixtures.
        old_checks = len(rows) if protected else sum(path.count("/") + 1
                                                   for path, _, _, _ in rows)
        new_checks = 1 if protected else len(rows)
        results.append({"depth": depth, "protected": protected, "entries": len(rows),
                        "legacy_median_seconds": before, "inherited_median_seconds": after,
                        "classifier_speedup": before / after,
                        "legacy_protection_component_checks": old_checks,
                        "inherited_protection_component_checks": new_checks})
    print(json.dumps({"scope": "synthetic_classifier_only", "python": sys.version,
                      "repeats": args.repeats, "results": results}, sort_keys=True))


if __name__ == "__main__":
    main()
