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


def csv_rows(path, columns):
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
    if reader.fieldnames != list(columns):
        raise ValueError("Use the required column order (" + ", ".join(columns) + ").")
    expected = set(columns)
    for row in reader:
        if row.keys() != expected or any(value is None for value in row.values()):
            raise ValueError(f"Check the values in CSV row {reader.line_num}.")
        yield reader.line_num, tuple(row[name].strip() for name in columns)


def records(path, fields, *, numeric_only=True, allow_empty=False):
    result = []
    for line, row in csv_rows(path, fields):
        try:
            values = tuple(parse(value) for parse, value in zip(fields.values(), row))
        except ValueError as error:
            raise ValueError(f"CSV row {line}: {error}") from error
        if numeric_only and not all(0 <= value <= 1e12 and math.isfinite(value) for value in values):
            raise ValueError(f"Check the measurement ranges in CSV row {line}.")
        result.append(values)
    if not result and not allow_empty:
        raise ValueError("Enter at least one measurement row.")
    return result


def increasing(times):
    return all(right > left for left, right in zip(times, times[1:]))


def bounded(low, high, parse=float):
    def checked(value):
        number = parse(value)
        if not math.isfinite(number) or not low <= number <= high:
            raise ValueError(f"Use a measurement between {low} and {high}.")
        return number
    return checked


def one_of(*choices):
    def checked(value):
        if value not in choices:
            raise ValueError("Use one of: " + ", ".join(choices))
        return value
    return checked


def main(title, summarize, argv=None, *, configure=None):
    parser = argparse.ArgumentParser(description=title)
    parser.add_argument("--input", type=Path, required=True, help="Selected measurements CSV")
    parser.add_argument("--consent", action="store_true", help="Explicit approval to read the selected file")
    if configure is not None:
        configure(parser)
    args = parser.parse_args(argv)
    if not args.consent:
        parser.error("Ask for explicit approval before reading the measurements.")
    options = vars(args).copy()
    source = options.pop("input")
    options.pop("consent")
    try:
        output = summarize(source, **options)
    except (OSError, UnicodeError, csv.Error):
        print("Check that the selected file is a readable UTF-8 CSV.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", **output}, ensure_ascii=False, allow_nan=False))
    return 0
