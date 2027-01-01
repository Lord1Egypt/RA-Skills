"""Make an empty review sheet from a replay, or summarize a completed CSV."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import mean

from run_cases import VARIANTS, load_cases

WEIGHTS = {
    "accuracy": 25, "intent": 15, "clarity": 15, "adaptation": 10, "practice": 10,
    "sources": 10, "evidence": 5, "presentation": 5, "environment": 5,
}
FIELDS = ["id", "variant", "important", "critical", *WEIGHTS, "notes"]


def worksheet(report, cases):
    pairs = []
    with report.open(encoding="utf-8") as source:
        for line in source:
            result = json.loads(line)
            if result["id"].startswith("trigger-"):
                continue
            pair = (result["id"], result["variant"])
            if pair[0] not in cases or pair[1] not in VARIANTS or pair in pairs:
                raise ValueError(f"Unexpected or duplicate replay: {pair}")
            if len(result["turns"]) != len(cases[pair[0]].get("turns", [])) + 1:
                raise ValueError(f"Incomplete transcript: {pair}")
            pairs.append(pair)
    if not pairs:
        raise ValueError("No teaching scenarios. Check trigger observations separately.")
    output = report.with_suffix(".csv")
    with output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for label, variant in pairs:
            writer.writerow({"id": label, "variant": variant})
    print(f"Review {len(pairs)} responses in {output}")


def score(row):
    for flag in ("important", "critical"):
        if row[flag] not in ("yes", "no"):
            raise ValueError(f"{row['id']}: set {flag} to yes or no")
    used = earned = 0
    for field, weight in WEIGHTS.items():
        value = row[field]
        if value == "NA" and field not in ("accuracy", "intent"):
            continue
        if value not in ("0", "1", "2", "3", "4"):
            raise ValueError(f"{row['id']}: check {field}")
        used += weight
        earned += weight * int(value)
    return 100 * earned / (4 * used)


def summarize(sheet, cases):
    results = defaultdict(dict)
    blockers = defaultdict(list)
    with sheet.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != FIELDS:
            raise ValueError("Keep the worksheet header")
        for row in rows:
            label, variant = row["id"], row["variant"]
            if label not in cases or variant not in VARIANTS or label in results[variant]:
                raise ValueError(f"Unknown or repeated review: {label} {variant}")
            points = score(row)
            results[variant][label] = points
            if row["critical"] == "yes" or (row["important"] == "yes" and points < 80):
                blockers[variant].append(label)
    if not results:
        raise ValueError("No reviews")
    for variant, values in results.items():
        average = mean(values.values())
        print(f"{variant}: {len(values)}/{len(cases)} reviewed, mean {average:.2f}/100")
        if average < 90:
            print("  Below the 90-point target")
        if blockers[variant]:
            print("  Critical failure or important case below 80:", ", ".join(blockers[variant]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help=".jsonl to create a blank .csv, .csv to score it")
    args = parser.parse_args()
    cases = {c["id"]: c for c in load_cases() if c["category"] != "trigger"}
    try:
        if args.file.suffix == ".jsonl":
            worksheet(args.file, cases)
        elif args.file.suffix == ".csv":
            summarize(args.file, cases)
        else:
            parser.error("expected a .jsonl report or .csv worksheet")
    except (KeyError, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
