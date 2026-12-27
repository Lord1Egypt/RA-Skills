"""Rank low-click Google Search Console rows from one local CSV. Python 3.10+."""

import argparse
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit


MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 5_000
DEMO = Path(__file__).parent.parent / "examples" / "fictional.csv"
HEADERS = {
    "query": "query", "top queries": "query", "queries": "query",
    "page": "page", "top pages": "page", "pages": "page",
    "clicks": "clicks", "impressions": "impressions",
    "position": "position", "average position": "position",
    "ctr": "ctr", "average ctr": "ctr",
}
SCOPE = {
    "query": "Filter Search Console to the exact query and inspect Pages before choosing a URL.",
    "page": "Filter Search Console to the exact page and inspect Queries before inferring intent.",
    "query_page": "The export supplied each query and URL together. Verify the page text before editing.",
}


def read_export(path):
    """Read a bounded local regular file. Never follow a URL from the data."""
    if str(path).startswith(("//", "\\\\")) or path.suffix.lower() != ".csv":
        raise ValueError("Choose one local .csv file.")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Choose a regular .csv file.")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Use a CSV of at most 4 MiB.")
    return csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)


def columns(header):
    names = [HEADERS.get(" ".join(col.lower().split())) for col in header]
    if None in names or len(names) != len(set(names)):
        raise ValueError("Unexpected or duplicate header. Use one English Performance table.")
    if not {"clicks", "impressions", "position"}.issubset(names):
        raise ValueError("Include Clicks, Impressions and Position.")
    dimensions = [col for col in ("query", "page") if col in names]
    if not dimensions:
        raise ValueError("Include Top queries, Top pages, or paired Query and Page.")
    return names, dimensions


def count(text, line):
    if not re.fullmatch(r"(?:[0-9]{1,14}|[0-9]{1,3}(?:,[0-9]{3}){1,4})", text):
        raise ValueError(f"Row {line} needs whole-number clicks and impressions.")
    return int(text.replace(",", ""))


def check_labels(labels, line):
    for value in labels.values():
        if not value or len(value) > 2048 or any(
            unicodedata.category(ch) in ("Cc", "Cf") for ch in value
        ):
            raise ValueError(f"Check the text length or control characters on row {line}.")
    if "page" in labels:
        url = labels["page"]
        parts = urlsplit(url)
        if (parts.scheme not in {"https", "http"} or not parts.hostname
                or parts.username is not None or "?" in url or "#" in url
                or "\\" in url or any(ch.isspace() for ch in url)):
            raise ValueError(f"Use a public HTTP(S) page without credentials, parameters or fragments on row {line}.")


def next_check(query):
    if not query:
        return "Identify one frequent query for this URL. Compare its wording with the title and opening answer."
    checks = [
        (r"cost|price|prices|pricing|fees?|how much",
         "Check whether the page gives a verified price, what it includes and when a quote is required."),
        (r"open|hours?|weekends?|saturdays?|sundays?|24/7|emergency",
         "Distinguish phone availability from actual appointment or dispatch hours, including the time zone."),
        (r"near me|locations?|service area|where|delivery|deliver",
         "Check the service boundary, exceptions and next step for an address outside it."),
        (r"how long|turnaround|same day|same-day|when",
         "Check the start point, typical duration and exceptions to any timing claim."),
    ]
    for pattern, advice in checks:
        if re.search(r"\b(?:" + pattern + r")\b", query, re.I):
            return advice
    return "Compare the title and opening paragraph with the exact question. Verify the answer and any limits."


def analyze(reader, minimum, max_ctr, max_position, limit):
    names, dimensions = columns(next(reader, []))
    scope = "_".join(dimensions)
    seen = set()
    candidates = []
    unavailable = 0
    for line, fields in enumerate(reader, 2):
        if not fields:
            continue
        if len(seen) >= MAX_ROWS:
            raise ValueError("Limit the export to 5,000 data rows.")
        if len(fields) != len(names):
            raise ValueError(f"Column count differs on row {line}.")
        row = dict(zip(names, (value.strip() for value in fields)))
        labels = {key: row[key] for key in dimensions}
        check_labels(labels, line)
        key = tuple(labels.values())
        if key in seen:
            raise ValueError(f"Duplicate dimension on row {line}. Export one period without extra groupings.")
        seen.add(key)
        clicks = count(row["clicks"], line)
        impressions = count(row["impressions"], line)
        if clicks > impressions:
            raise ValueError(f"Check the click and impression counts on row {line}.")
        raw = row["position"]
        if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,9})?", raw):
            raise ValueError(f"Use a numeric average position on row {line}.")
        position = Decimal(raw)
        if not impressions or not position:
            unavailable += 1
            continue
        if position < 1:
            raise ValueError(f"Average position must be at least 1 on row {line}.")
        # Exported CTR is often rounded. Compare from the underlying counts.
        ctr = Decimal(clicks * 100) / impressions
        if impressions < minimum or ctr > max_ctr or position > max_position:
            continue
        result = {
            "row": line, **labels, "clicks": clicks, "impressions": impressions,
            "ctr_percent": float(round(ctr, 6)), "average_position": float(position),
            "check": next_check(labels.get("query")),
        }
        candidates.append(((-impressions, ctr, position, line), result))
    if not seen:
        raise ValueError("No data rows found.")
    candidates.sort(key=lambda item: item[0])
    return {
        "scope": scope, "before_editing": SCOPE[scope],
        "filters": {"min_impressions": minimum, "max_ctr_percent": float(max_ctr),
                    "max_average_position": max_position},
        "rows_read": len(seen), "unavailable_rows": unavailable,
        "qualifying_rows": len(candidates),
        "opportunities": [entry for _, entry in candidates[:limit]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Use the fictional example.")
    source.add_argument("--csv", type=Path, help="A single local English Performance CSV.")
    parser.add_argument("--min-impressions", type=int, default=100)
    parser.add_argument("--max-ctr", default="2", help="Maximum CTR in percentage points.")
    parser.add_argument("--max-position", type=int, default=20)
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if (not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,6})?", args.max_ctr)
            or Decimal(args.max_ctr) > 100 or args.min_impressions < 1
            or args.max_position < 1 or not 1 <= args.limit <= 25):
        parser.error("Use CTR 0 to 100, positive impressions and position, and a limit of 1 to 25.")
    try:
        result = analyze(read_export(DEMO if args.demo else args.csv), args.min_impressions,
                         Decimal(args.max_ctr), args.max_position, args.limit)
    except (OSError, UnicodeError, csv.Error):
        parser.error("Could not read the file. Use a local comma-separated UTF-8 CSV with a header.")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps({"fictional_demo": args.demo, **result}, indent=2))


if __name__ == "__main__":
    main()
