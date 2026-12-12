#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_audit: find date-stamped fact-check entries and report staleness.

Content repos that annotate facts with verification dates (e.g. Chinese
「最后核验：2026-12-01」 or English "Last verified 2026-12-01") drift silently:
a fact checked two months ago is not the same as a fact checked yesterday.
This script walks a tree of Markdown files, extracts every date-stamped
verification marker, and reports which are stale.

Usage:
  verify_audit.py --root PATH [--patterns 最后核验,Last verified]
      [--warn-days 14] [--fail-days 30] [--out report.md]

Exit codes: 0 = nothing older than --fail-days, 1 = stale entries beyond
--fail-days found, 2 = usage / IO error.
"""
import argparse
import datetime as dt
import glob
import os
import re
import sys

DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def build_marker_regex(patterns):
    alts = "|".join(re.escape(p) for p in patterns)
    # marker followed by optional separator then a date
    return re.compile("(?P<marker>%s)\\s*[：:\\s]*?(?P<date>\\d{4}-\\d{2}-\\d{2})" % alts)


def walk(root, pattern):
    for path in sorted(glob.glob(os.path.join(root, "**", pattern), recursive=True)):
        parts = path.replace("\\", "/").split("/")
        if any(seg in (".git", "node_modules", "dist", ".openclaw") for seg in parts):
            continue
        if os.path.isfile(path):
            yield path


def main():
    ap = argparse.ArgumentParser(description="audit date-stamped verification entries")
    ap.add_argument("--root", required=True)
    ap.add_argument("--patterns", default="最后核验,Last verified,最后核验日期")
    ap.add_argument("--glob", default="*.md")
    ap.add_argument("--warn-days", type=int, default=14)
    ap.add_argument("--fail-days", type=int, default=30)
    ap.add_argument("--exclude-prefix", default=None,
                    help="skip lines starting with this prefix, e.g. '- ' to skip "
                         "reference-list entries whose verification dates follow a "
                         "different (much slower) re-check cadence than article notes")
    ap.add_argument("--out", default=None, help="optional Markdown report path")
    a = ap.parse_args()
    if a.fail_days < a.warn_days:
        sys.stderr.write("--fail-days should be >= --warn-days\n")
        sys.exit(2)

    rx = build_marker_regex([p.strip() for p in a.patterns.split(",") if p.strip()])
    today = dt.date.today()
    files = list(walk(a.root, a.glob))
    if not files:
        sys.stderr.write("no %s files under %s\n" % (a.glob, a.root))
        sys.exit(2)

    total = 0
    stale_warn, stale_fail = [], []
    per_file = {}
    for path in files:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                content = f.read()
        except OSError as e:
            sys.stderr.write("read failed: %s (%s)\n" % (path, e))
            continue
        hits = []
        for line_no, line in enumerate(content.splitlines(), 1):
            if a.exclude_prefix and line.lstrip().startswith(a.exclude_prefix):
                continue
            for m in rx.finditer(line):
                try:
                    d = dt.date.fromisoformat(m.group("date"))
                except ValueError:
                    continue
                total += 1
                age = (today - d).days
                hits.append((line_no, d, age, m.group("marker")))
                if age > a.fail_days:
                    stale_fail.append((path, line_no, d, age, line.strip()[:100]))
                elif age > a.warn_days:
                    stale_warn.append((path, line_no, d, age, line.strip()[:100]))
        if hits:
            oldest = min(h[2] for h in hits)
            per_file[path] = (len(hits), oldest)

    print("scanned %d file(s), found %d dated verification entrie(s)" % (len(files), total))
    print("warn(>%dd): %d   fail(>%dd): %d" % (a.warn_days, len(stale_warn), a.fail_days, len(stale_fail)))
    for path, (n, oldest) in sorted(per_file.items(), key=lambda kv: kv[1][1]):
        print("  %s  entries=%d oldest=%dd" % (os.path.relpath(path, a.root), n, oldest))
    for path, line_no, d, age, snippet in stale_warn[: 15]:
        print("  WARN  %s:%d  %s (%dd ago)" % (os.path.relpath(path, a.root), line_no, d, age))
    for path, line_no, d, age, snippet in stale_fail[: 15]:
        print("  FAIL  %s:%d  %s (%dd ago)" % (os.path.relpath(path, a.root), line_no, d, age))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("# 核验日期巡检 %s\n\n" % today.isoformat())
            f.write("扫描 %d 文件 / %d 条带日期核验记录；warn(>%dd)=%d fail(>%dd)=%d\n\n"
                    % (len(files), total, a.warn_days, len(stale_warn), a.fail_days, len(stale_fail)))
            for tag, rows in (("FAIL", stale_fail), ("WARN", stale_warn)):
                for path, line_no, d, age, snippet in rows:
                    f.write("- %s %s:%d %s（%d 天前）：%s\n"
                            % (tag, os.path.relpath(path, a.root), line_no, d, age, snippet))
    if stale_fail:
        print("VERDICT: %d entry(ies) beyond %d days — schedule a re-verification pass."
              % (len(stale_fail), a.fail_days))
        sys.exit(1)
    print("VERDICT: nothing beyond %d days." % a.fail_days)
    sys.exit(0)


if __name__ == "__main__":
    main()
