#!/usr/bin/env python3
"""feedback-triage: turn a CSV of customer feedback into a ranked theme report.

Reads a feedback export (text, customer_id, date, source, product),
classifies every row, groups feature requests into themes, and ranks
each theme by DISTINCT customers (one loud customer counts once).
Prints a Markdown report. No complaint replies - the report only.

Deterministic, standard library only. No network. Nothing is deleted.
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import date, timedelta

VERSION = "0.1.0"

BUG_KEYWORDS = (
    "crash", "crashes", "crashed", "error", "errors", "fails", "failed",
    "broken", "glitch", "freeze", "frozen", "not loading",
    "won't open", "won't load", "bug", "stops working",
)
COMPLAINT_KEYWORDS = (
    "refund", "charged twice", "double charged", "cancel", "cancelled",
    "terrible", "worst", "horrible", "scam", "angry", "furious",
    "disgusted", "never again", "waste of money", "rip off",
    "unacceptable",
)
FEATURE_KEYWORDS = (
    "please add", "can you add", "would like", "would love", "would help",
    "would be great", "feature", "wish", "missing", "need", "needs",
    "should have", "support for", "allow me to", "let me", "add",
)
PRAISE_KEYWORDS = (
    "love", "loves", "loved", "great", "excellent", "amazing", "awesome",
    "fantastic", "thank", "thanks", "perfect", "brilliant", "best",
    "really helpful", "lifesaver",
)
QUESTION_STARTERS = (
    "how", "what", "when", "why", "can", "could", "does", "do", "is",
    "are", "will", "would",
)

CATEGORIES = ("bug", "complaint", "feature", "praise", "question", "other")
RECENT_DAYS = 30
HIGH_DEMAND_MIN = 5
EMERGING_MIN = 2
QUOTE_LIMIT = 120

PUNCT_RE = re.compile(r"[^a-z0-9 ]+")
SPACE_RE = re.compile(r"\s+")


def _normalize(text):
    """Lowercase, strip punctuation, collapse whitespace."""
    return SPACE_RE.sub(" ", PUNCT_RE.sub(" ", text.lower())).strip()


def _classify(text):
    """(category, rule). First match wins: bug, complaint, feature,
    praise, question, other."""
    lowered = text.lower()
    for keyword in BUG_KEYWORDS:
        if keyword in lowered:
            return "bug", keyword
    for keyword in COMPLAINT_KEYWORDS:
        if keyword in lowered:
            return "complaint", keyword
    for keyword in FEATURE_KEYWORDS:
        if keyword in lowered:
            return "feature", keyword
    for keyword in PRAISE_KEYWORDS:
        if keyword in lowered:
            return "praise", keyword
    stripped = text.strip()
    if stripped.endswith("?"):
        return "question", "ends with ?"
    first = _normalize(text).split(" ")[0] if _normalize(text) else ""
    if first in QUESTION_STARTERS and "?" in text:
        return "question", "question starter"
    return "other", "none"


def _load_themes(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    themes = []
    for entry in data:
        themes.append({
            "name": entry["name"],
            "keywords": [kw.lower() for kw in entry["keywords"]],
        })
    return themes


def _match_themes(text, themes):
    lowered = text.lower()
    return [theme["name"] for theme in themes
            if any(kw in lowered for kw in theme["keywords"])]


def _parse_date(value):
    try:
        year, month, day = (int(part) for part in value.strip().split("-"))
        return date(year, month, day)
    except (ValueError, AttributeError):
        return None


def _header_map(fieldnames):
    """Map flexible header names to canonical columns."""
    aliases = {
        "text": ("text", "message", "feedback"),
        "customer_id": ("customer_id", "customer", "email"),
        "date": ("date", "created_at"),
        "source": ("source", "channel"),
        "product": ("product",),
    }
    lowered = {name.lower().strip(): name for name in (fieldnames or [])}
    mapping = {}
    for canonical, options in aliases.items():
        for option in options:
            if option in lowered:
                mapping[canonical] = lowered[option]
                break
    return mapping


def triage(csv_path, themes_path):
    themes = _load_themes(themes_path)
    with open(csv_path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        mapping = _header_map(reader.fieldnames)
        if "text" not in mapping:
            raise ValueError(
                "no text column found (expected text, message or feedback)"
            )
        rows = []
        skipped_empty = 0
        seen = set()
        duplicates = 0
        for raw in reader:
            text = (raw.get(mapping["text"]) or "").strip()
            if not text:
                skipped_empty += 1
                continue
            customer = (raw.get(mapping.get("customer_id", "")) or "").strip()
            if customer:
                key = (customer, _normalize(text))
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
            parsed = _parse_date(raw.get(mapping.get("date", "")) or "")
            category, rule = _classify(text)
            rows.append({
                "text": text,
                "customer_id": customer,
                "date": (raw.get(mapping.get("date", "")) or "").strip(),
                "date_parsed": parsed,
                "source": (raw.get(mapping.get("source", "")) or "").strip(),
                "product": (raw.get(mapping.get("product", "")) or "").strip(),
                "category": category,
                "rule": rule,
                "themes": _match_themes(text, themes),
            })

    dates = [row["date_parsed"] for row in rows if row["date_parsed"]]
    newest = max(dates) if dates else None
    cutoff = newest - timedelta(days=RECENT_DAYS) if newest else None

    def theme_stats(wanted_category):
        stats = {}
        for row in rows:
            if row["category"] != wanted_category:
                continue
            for name in row["themes"]:
                entry = stats.setdefault(name, {
                    "customers": set(), "mentions": 0,
                    "recent_customers": set(), "quotes": [],
                })
                entry["mentions"] += 1
                entry["customers"].add(row["customer_id"] or "unknown")
                if (cutoff is not None and row["date_parsed"]
                        and row["date_parsed"] >= cutoff):
                    entry["recent_customers"].add(
                        row["customer_id"] or "unknown")
                if len(entry["quotes"]) < 2:
                    entry["quotes"].append(row["text"][:QUOTE_LIMIT])
        out = []
        for name, entry in stats.items():
            distinct = len(entry["customers"])
            if distinct >= HIGH_DEMAND_MIN:
                band = "HIGH DEMAND"
            elif distinct >= EMERGING_MIN:
                band = "EMERGING"
            else:
                band = "SINGLE VOICE"
            out.append({
                "theme": name,
                "band": band,
                "distinct_customers": distinct,
                "mentions": entry["mentions"],
                "recent_customers": len(entry["recent_customers"]),
                "quotes": entry["quotes"],
            })
        out.sort(key=lambda item: (
            -item["distinct_customers"], -item["mentions"], item["theme"]))
        return out

    feature_themes = theme_stats("feature")
    bug_themes = theme_stats("bug")

    category_counts = {name: 0 for name in CATEGORIES}
    for row in rows:
        category_counts[row["category"]] += 1

    uncategorized = [row["text"] for row in rows
                     if row["category"] == "feature" and not row["themes"]]

    def quotes_for(category, limit=3):
        return [row["text"][:QUOTE_LIMIT] for row in rows
                if row["category"] == category][:limit]

    result = {
        "file": os.path.abspath(csv_path),
        "rows_read": len(rows) + skipped_empty + duplicates,
        "rows_classified": len(rows),
        "skipped_empty": skipped_empty,
        "duplicates_removed": duplicates,
        "newest_date": newest.isoformat() if newest else None,
        "recent_window_days": RECENT_DAYS,
        "category_counts": category_counts,
        "feature_themes": feature_themes,
        "bug_themes": bug_themes,
        "uncategorized_features": uncategorized,
        "praise_quotes": quotes_for("praise"),
        "question_quotes": quotes_for("question"),
        "complaint_quotes": quotes_for("complaint"),
        "rows": rows,
    }
    return result


def render_report(result):
    lines = []
    lines.append("# Feedback triage report")
    lines.append("")
    lines.append("File: %s - %d rows classified (%d empty rows skipped, "
                 "%d duplicates removed)."
                 % (result["file"], result["rows_classified"],
                    result["skipped_empty"], result["duplicates_removed"]))
    if result["newest_date"]:
        lines.append("Newest feedback date: %s. Recent means the last %d "
                     "days from that date."
                     % (result["newest_date"], result["recent_window_days"]))
    lines.append("")
    counts = result["category_counts"]
    lines.append("Categories: feature %d, bug %d, praise %d, question %d, "
                 "complaint %d, other %d."
                 % (counts["feature"], counts["bug"], counts["praise"],
                    counts["question"], counts["complaint"], counts["other"]))
    lines.append("")
    lines.append("## What to build next")
    lines.append("")
    if not result["feature_themes"]:
        lines.append("No feature requests found.")
        lines.append("")
    for theme in result["feature_themes"]:
        lines.append("- **%s** (%s): %d distinct customers, %d mentions, "
                     "%d recent."
                     % (theme["theme"], theme["band"],
                        theme["distinct_customers"], theme["mentions"],
                        theme["recent_customers"]))
        for quote in theme["quotes"]:
            lines.append('  - "%s"' % quote)
    lines.append("")
    lines.append("## What is breaking")
    lines.append("")
    if not result["bug_themes"]:
        lines.append("No bug reports grouped into themes.")
        lines.append("")
    for theme in result["bug_themes"]:
        lines.append("- **%s**: %d distinct customers, %d mentions, %d "
                     "recent."
                     % (theme["theme"], theme["distinct_customers"],
                        theme["mentions"], theme["recent_customers"]))
        for quote in theme["quotes"]:
            lines.append('  - "%s"' % quote)
    lines.append("")
    lines.append("## What customers love")
    lines.append("")
    lines.append("Praise: %d." % counts["praise"])
    for quote in result["praise_quotes"]:
        lines.append('- "%s"' % quote)
    lines.append("")
    lines.append("## Questions to answer")
    lines.append("")
    lines.append("Questions: %d." % counts["question"])
    for quote in result["question_quotes"]:
        lines.append('- "%s"' % quote)
    lines.append("")
    lines.append("## Complaints")
    lines.append("")
    lines.append("Complaints: %d." % counts["complaint"])
    for quote in result["complaint_quotes"]:
        lines.append('- "%s"' % quote)
    lines.append("")
    lines.append("## Uncategorized feature requests")
    lines.append("")
    if not result["uncategorized_features"]:
        lines.append("None. Every feature request matched a theme.")
    for text in result["uncategorized_features"][:10]:
        lines.append('- "%s"' % text[:QUOTE_LIMIT])
    lines.append("")
    lines.append(
        "A theme's rank is distinct customers, not mentions: one customer "
        "writing ten times counts once. A high score is demand, not a "
        "decision. A theme with few customers may still be the wrong thing "
        "to build."
    )
    lines.append("")
    return "\n".join(lines)


def _public_rows(rows):
    return [{
        "customer_id": row["customer_id"],
        "date": row["date"],
        "source": row["source"],
        "product": row["product"],
        "category": row["category"],
        "rule": row["rule"],
        "themes": "; ".join(row["themes"]),
        "text": row["text"],
    } for row in rows]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Triage a CSV of customer feedback into ranked themes."
    )
    parser.add_argument("csv_file", nargs="?", default=None,
                        help="CSV export of customer feedback")
    parser.add_argument("--themes-file", default=None,
                        help="JSON file of themes and keywords")
    parser.add_argument("--out", default=None,
                        help="save the Markdown report to this file")
    parser.add_argument("--themes", default=None,
                        help="save the theme table to this CSV file")
    parser.add_argument("--rows", default=None,
                        help="save the classified rows to this CSV file")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable output")
    parser.add_argument("--version", action="version",
                        version="feedback-triage %s" % VERSION)
    args = parser.parse_args(argv)

    if not args.csv_file:
        parser.error("a feedback CSV file is required")
    if not os.path.isfile(args.csv_file):
        print("error: file not found: %s" % args.csv_file, file=sys.stderr)
        return 2
    themes_path = args.themes_file
    if not themes_path:
        themes_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..", "config", "themes.json")
    if not os.path.isfile(themes_path):
        print("error: themes file not found: %s" % themes_path,
              file=sys.stderr)
        return 2

    try:
        result = triage(args.csv_file, themes_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("error: triage failed: %s" % exc, file=sys.stderr)
        return 2

    if args.themes:
        with open(args.themes, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["theme", "band", "distinct_customers",
                             "mentions", "recent_customers"])
            for theme in (result["feature_themes"] + result["bug_themes"]):
                writer.writerow([theme["theme"], theme["band"],
                                 theme["distinct_customers"],
                                 theme["mentions"],
                                 theme["recent_customers"]])
        print("theme table written to %s" % args.themes)
    if args.rows:
        with open(args.rows, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=[
                "customer_id", "date", "source", "product", "category",
                "rule", "themes", "text"])
            writer.writeheader()
            writer.writerows(_public_rows(result["rows"]))
        print("classified rows written to %s" % args.rows)

    if args.json:
        public = dict(result)
        public["rows"] = _public_rows(result["rows"])
        print(json.dumps(public, indent=2, ensure_ascii=False, default=str))
        return 0

    report = render_report(result)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(report)
        print("report written to %s" % args.out)
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
