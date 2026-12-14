"""Read explicitly selected CSV measurements and report numeric summaries."""

import argparse
import csv
import io
import json
import math
import os
import stat
import sys
from pathlib import Path


def records(path, fields):
    max_bytes = 1024 * 1024
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= max_bytes:
            raise ValueError("Choose a local CSV file up to 1 MiB.")
        raw = source.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("Choose a local CSV file up to 1 MiB.")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != list(fields):
        raise ValueError("Use the required column order (" + ", ".join(fields) + ").")
    result = []
    for row in reader:
        if row.keys() != set(fields) or any(row[name] is None for name in fields):
            raise ValueError(f"Check the values in CSV row {reader.line_num}.")
        try:
            values = [parse(row[name].strip()) for name, parse in fields.items()]
        except ValueError as error:
            raise ValueError(f"Enter valid measurements in CSV row {reader.line_num}.") from error
        if not all(0 <= value <= 1e12 and math.isfinite(value) for value in values):
            raise ValueError(f"Check the measurement ranges in CSV row {reader.line_num}.")
        result.append(tuple(values))
    if not result:
        raise ValueError("Enter at least one measurement row.")
    return result


def increasing(times):
    return all(right > left for left, right in zip(times, times[1:]))


def main(title, summarize, argv=None):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True, help="Selected measurements CSV")
    parser.add_argument("--consent", action="store_true", help="Explicit approval to read the selected file")
    args = parser.parse_args(argv)
    if not args.consent:
        parser.error("Ask for explicit approval before reading the measurements.")
    try:
        output = summarize(args.input)
    except (OSError, UnicodeError, csv.Error):
        print("Check that the selected file is a readable UTF-8 CSV.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **output}, ensure_ascii=False, allow_nan=False))
    return 0
