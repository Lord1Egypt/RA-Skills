#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""schedule_autopsy: forensic checks for "scheduled task ran but produced nothing".

Subcommands:
  hourly  --logs-dir DIR --date YYYY-MM-DD [--pattern STR]
          Count occurrences of an event name per hour across zwork-main-*.log
          files whose name contains the UTC date. Logs are JSON-escaped and split
          per UTC day while content spans the local (UTC+8) day from 00:00 —
          expect ~240 baseline lines/hour for an idle app; a real run shows a
          burst of model/tool events in the scheduled hour.
  mtime   --path FILE [--warn-hours 30]
          How stale is a "last output" file (e.g. last-run.md)?
  commits --repo PATH [--since-days 3] [-n 10]
          Recent commit timestamps — hard evidence a daily task really ran.

Exit codes: 0 = check completed (see stdout for verdict), 2 = usage/IO error.
"""
import argparse
import codecs
import datetime as dt
import glob
import os
import re
import subprocess
import sys


def cmd_hourly(a):
    found = False
    total = 0
    counts = {}
    for path in sorted(glob.glob(os.path.join(a.logs_dir, "*.log"))):
        if a.date not in os.path.basename(path):
            continue
        found = True
        with open(path, "r", errors="replace") as f:
            for line in f:
                if a.pattern not in line:
                    continue
                m = re.search(r'"timestamp\\":\\"([^"\\]+)', line)
                ts = None
                if m:
                    try:
                        ts = dt.datetime.fromisoformat(m.group(1).replace("Z", "+00:00"))
                    except ValueError:
                        ts = None
                hour = ts.astimezone().strftime("%Y-%m-%d %H:00") if ts else "?"
                counts[hour] = counts.get(hour, 0) + 1
                total += 1
    if not found:
        sys.stderr.write("no log file matching date %s in %s\n" % (a.date, a.logs_dir))
        sys.exit(2)
    print("event=%s  total=%d" % (a.pattern, total))
    for hour in sorted(counts):
        bar = "#" * min(counts[hour], 60)
        print("  %s  %5d  %s" % (hour, counts[hour], bar))
    if total == 0:
        print("VERDICT: no matching events on this date — the task (or app) likely did NOT run.")
    elif a.task_hour is not None:
        # correlate: compare the scheduled hour's count against the median of
        # the other hours (idle apps show a flat heartbeat baseline ~240 lines/h
        # for full-event scans; for named-event scans the baseline is near zero)
        hour_key = None
        for h in counts:
            if h.endswith(" %02d:00" % a.task_hour):
                hour_key = h
        others = sorted(c for h, c in counts.items() if h != hour_key)
        med = others[len(others) // 2] if others else 0
        cur = counts.get(hour_key, 0)
        if cur > max(med * 2, 3):
            print("VERDICT: burst in the scheduled hour (%d events vs median %d) — the task DID trigger."
                  % (cur, med))
            print("If output is still missing, the failure is downstream: execution error or delivery channel.")
        else:
            print("VERDICT: no burst in the scheduled hour (%d events vs median %d) — the scheduler likely did NOT run the task."
                  % (cur, med))
    else:
        print("VERDICT: events present — the app was active; correlate bursts with the scheduled hour.")
    sys.exit(0)


def cmd_mtime(a):
    if not os.path.exists(a.path):
        sys.stderr.write("not found: %s\n" % a.path)
        sys.exit(2)
    age_h = (dt.datetime.now().timestamp() - os.path.getmtime(a.path)) / 3600.0
    local = dt.datetime.fromtimestamp(os.path.getmtime(a.path)).strftime("%Y-%m-%d %H:%M")
    stale = age_h > a.warn_hours
    print("last modified: %s  (%.1f h ago)%s"
          % (local, age_h, "  STALE (>%.0fh)" % a.warn_hours if stale else ""))
    if stale:
        print("VERDICT: output file is stale — either the task did not run recently,")
        print("or its run finished without writing this file.")
    sys.exit(0)


def cmd_commits(a):
    since = "--since=%d.days" % a.since_days
    p = subprocess.run(["git", "-C", a.repo, "log", since, "-n", str(a.n),
                        "--format=%h %ci %an %s"], capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.strip() + "\n")
        sys.exit(2)
    lines = [l for l in p.stdout.splitlines() if l.strip()]
    if not lines:
        print("VERDICT: no commits in the last %d day(s) — the task produced nothing." % a.since_days)
    else:
        for l in lines:
            print("  " + l)
        print("VERDICT: commits exist — the task DID run; the missing output is downstream")
        print("(report delivery, notification target, or misread evidence).")
    sys.exit(0)


def main():
    ap = argparse.ArgumentParser(description="scheduled-task autopsy")
    sub = ap.add_subparsers(dest="mode", required=True)
    h = sub.add_parser("hourly")
    h.add_argument("--logs-dir", required=True)
    h.add_argument("--date", required=True, help="UTC date used in log filenames, YYYY-MM-DD")
    h.add_argument("--pattern", default="zwork.model.request.issued")
    h.add_argument("--task-hour", type=int, default=None,
                   help="scheduled hour (local, 0-23); adds a burst-vs-median verdict")
    m = sub.add_parser("mtime")
    m.add_argument("--path", required=True)
    m.add_argument("--warn-hours", type=float, default=30)
    c = sub.add_parser("commits")
    c.add_argument("--repo", required=True)
    c.add_argument("--since-days", type=int, default=3)
    c.add_argument("-n", type=int, default=10)
    args = ap.parse_args()
    {"hourly": cmd_hourly, "mtime": cmd_mtime, "commits": cmd_commits}[args.mode](args)


if __name__ == "__main__":
    main()
