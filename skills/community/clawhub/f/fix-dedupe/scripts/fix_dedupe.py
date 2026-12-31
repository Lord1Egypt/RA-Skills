#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_dedupe: before writing a fix, check whether somebody already fixed it.

Real-world pattern this guards against: an incident gets investigated, you write
your own fix, and only afterwards discover another fix (often a different
approach) already landed or is sitting unmerged on a feature branch — two
competing mechanisms for one problem.

Subcommands:
  commits  --repo PATH [--keywords fix,hotfix] [--since-days 14] [--author NAME]
           Search ALL refs for commits whose message matches any keyword.
  inflight --repo PATH [--base origin/main] [--keywords fix,hotfix] [-n 20]
           For every other remote branch, list commits AHEAD of the base that
           match the keywords — i.e. fixes sitting on unmerged branches.

Exit codes: 0 = no candidates, 1 = candidates found (review before writing
your own fix), 2 = usage / repo error.
"""
import argparse
import re
import subprocess
import sys


def git(repo, args):
    p = subprocess.run(["git", "-C", repo] + args, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(p.stderr.strip() + "\n")
        sys.exit(2)
    return p.stdout


def grep_expr(keywords):
    # git log --grep accepts repeated --grep ORed together (with --all-match absent)
    expr = []
    for k in keywords:
        expr += ["--grep", k, "-i"]
    return expr


def cmd_commits(a):
    keywords = [k.strip() for k in a.keywords.split(",") if k.strip()]
    args = ["log", "--all", "--since=%d.days" % a.since_days, "-n", str(a.n)]
    args += grep_expr(keywords)
    if a.author:
        args += ["--author", a.author]
    args += ["--format=%h %ci %an %d %s"]
    lines = [l for l in git(a.repo, args).splitlines() if l.strip()]
    if lines:
        print("FOUND %d matching commit(s) on all refs — review these before writing your own fix:" % len(lines))
        for l in lines[: a.n]:
            print("  " + l)
        sys.exit(1)
    print("OK: no matching commits in the last %d day(s) across all refs." % a.since_days)
    sys.exit(0)


def cmd_inflight(a):
    keywords = [k.strip() for k in a.keywords.split(",") if k.strip()]
    base = a.base
    # one git process over all branch-ish refs (local + remote), excluding the base
    args = ["log", "--branches", "--remotes", "--not", base,
            "-n", "2000", "--format=%h|%d|%ci|%an|%s"]
    if a.since_days:
        args.append("--since=%d.days" % a.since_days)
    args += grep_expr(keywords)
    lines = [l for l in git(a.repo, args).splitlines() if l.strip()]
    by_branch = {}
    for line in lines:
        h, dec, ci, an, subj = (line.split("|", 4) + ["", "", "", "", ""])[:5]
        refs = re.findall(r"[\w./-]+/[\w./-]+", dec)
        # a commit can decorate several refs (merge landed on release/2.7.1
        # while a uitest ref points at the same hash) — attribute it to the
        # first ref only, otherwise the same fix is reported once per branch
        brs = [r for r in refs
               if not r.endswith("/HEAD") and r.split("/", 1)[-1] != base.split("/", 1)[-1]]
        if not brs:
            continue
        by_branch.setdefault(brs[0], []).append((h, ci, an, subj))
    found = 0
    for br in sorted(by_branch):
        rows = by_branch[br][: a.n]
        found += 1
        print("[%s] %d candidate commit(s) ahead of %s:" % (br, len(rows), base))
        for h, ci, an, subj in rows:
            print("  %s %s %s %s" % (h[:10], ci[:10], an, subj))
    if found:
        print("\nVERDICT: %d branch(es) carry candidate fixes not yet on %s." % (found, base))
        print("If one already solves the problem via the standard mechanism, do NOT add a second approach;")
        print("cherry-pick / wait for the merge, and only fill the actual gap (e.g. the branch is still red).")
        sys.exit(1)
    print("OK: no in-flight fix candidates on other branches.")
    sys.exit(0)


def main():
    ap = argparse.ArgumentParser(description="duplicate-fix pre-check")
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("commits")
    c.add_argument("--repo", required=True)
    c.add_argument("--keywords", default="fix,hotfix,patch")
    c.add_argument("--since-days", type=int, default=14)
    c.add_argument("--author", default=None)
    c.add_argument("-n", type=int, default=20)
    i = sub.add_parser("inflight")
    i.add_argument("--repo", required=True)
    i.add_argument("--base", default="origin/main")
    i.add_argument("--keywords", default="fix,hotfix,patch")
    i.add_argument("-n", type=int, default=20)
    i.add_argument("--since-days", type=int, default=None,
                   help="only report candidate commits newer than N days — old "
                        "stale branches otherwise add noise to the candidate list")
    args = ap.parse_args()
    {"commits": cmd_commits, "inflight": cmd_inflight}[args.mode](args)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        # downstream (e.g. `| head`) closed the pipe; suppress the noisy
        # "Exception ignored" traceback and exit cleanly
        try:
            sys.stdout.close()
        except Exception:
            pass
        sys.exit(0)
