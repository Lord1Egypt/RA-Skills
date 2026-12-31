"""Shortlist domain labels from a local UTF-8 CSV without network access."""

import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DOMAIN = re.compile(r'([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)\.([a-z]{2,63})')


def shortlist(rows, args):
    matches = set()
    valid = rejected = 0
    for row in rows:
        value = row[args.column - 1].strip() if len(row) >= args.column else ''
        parsed = DOMAIN.fullmatch(value.lower()) if value.isascii() else None
        if not parsed:
            rejected += 1
            continue
        valid += 1
        label, tld = parsed.groups()
        if tld != args.tld or len(label) > args.max_length or args.keyword not in label:
            continue
        if args.shape == 'letters' and not label.isalpha():
            continue
        if args.shape == 'digits' and not label.isdigit():
            continue
        if args.shape == 'alnum' and not label.isalnum():
            continue
        matches.add(parsed.group())
    if not valid:
        raise ValueError('No valid domain rows; check the CSV format and column')
    return {
        'source': 'local CSV',
        'processedAt': datetime.now(timezone.utc).isoformat(),
        'validRows': valid,
        'skippedRows': rejected,
        'uniqueMatches': len(matches),
        'shortlist': sorted(matches, key=lambda domain: (len(domain), domain))[:args.limit],
        'availabilityChecked': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, required=True, help='Local UTF-8 CSV or one domain per line')
    parser.add_argument('--column', type=int, default=1, help='1-based domain column, default 1')
    parser.add_argument('--tld', type=str.lower, default='com', help='Single suffix without the dot')
    parser.add_argument('--keyword', type=str.lower, default='', help='Literal substring of the label')
    parser.add_argument('--shape', choices=['letters', 'digits', 'alnum', 'any'], default='any')
    parser.add_argument('--max-length', type=int, default=63, help='Maximum characters before the dot')
    parser.add_argument('--limit', type=int, default=10, help='Show 1–20 shortest matches')
    args = parser.parse_args()
    if args.column < 1 or not 1 <= args.limit <= 20 or not 1 <= args.max_length <= 63:
        parser.error('Use a positive column, limit 1–20 and max-length 1–63')
    if not re.fullmatch('[a-z]{2,63}', args.tld):
        parser.error('Use a single alphabetic suffix such as com')
    try:
        with args.file.open(encoding='utf-8-sig', newline='') as stream:
            result = shortlist(csv.reader(stream, strict=True), args)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
