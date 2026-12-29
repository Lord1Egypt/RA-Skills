#!/usr/bin/env python3
"""brief_check.py - lint a worker brief before you hand it to another agent.

A brief is the message you send a worker agent. Most bad agent output traces back
to a bad brief, so this checks the things that go wrong most often:

  size      brief is small enough that the worker keeps all of it
  branch    names the exact branch
  head      names a commit (7-40 hex) - and, with --repo, that it is still the head
  accept    says what "done" means
  examples  any rule/heuristic brief carries MUST-NOT-CHANGE examples
  tests     says which existing tests may change and which may not
  choices   no unanswered "A or B?" decisions left for the worker
  paths     no local absolute paths the worker cannot see (/Users/..., C:\\...)

Exit codes: 0 PASS, 1 FAIL, 2 usage error.
Python 3.9+, standard library only, no network.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ALL_CHECKS = ["size", "branch", "head", "accept", "examples", "tests", "choices", "paths"]

DEFAULTS = {
    "max_bytes": 7000,
    "min_examples": 3,
    "rule_words": [
        "rule", "rules", "heuristic", "heuristics", "regex", "regexp", "classify",
        "classifier", "classification", "normalize", "normalise", "normalization",
        "dedupe", "dedup", "deduplicate", "threshold", "matching", "parsing", "detect",
        "detection",
    ],
    "skip": [],
}

PLACEHOLDER_BRANCHES = {"tbd", "todo", "xxx", "none", "n/a", "na", "name", "branch", "unknown", "main?"}

FENCE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")

BRANCH_RE = re.compile(r"branch[\s*_`]*[:=][\s*_`]*([A-Za-z0-9][A-Za-z0-9._/\-]*)", re.I)
HEAD_RE = re.compile(r"\b(head|commit|sha)\b[^\n]{0,30}?\b([0-9a-f]{7,40})\b", re.I)
ACCEPT_RE = re.compile(
    r"(acceptance(\s+criteria)?|\bdone\s*=|\bdone\s+when\b|\bdone\s+means\b|definition\s+of\s+done|success\s+criteria)",
    re.I,
)
MNC_RE = re.compile(r"^[\s#>*_\-|]*must[\s_-]*not[\s_-]*change\b", re.I | re.M)  # a heading/label line, not prose
DECISION_RE = re.compile(
    r"\b(decision|decided|chosen|we\s+(choose|pick|use|go\s+with)|use\s+option|go\s+with\s+option|picked)\b", re.I
)
OPEN_DECISION_RE = re.compile(
    r"\b(tbd|todo|decide\s+later|your\s+call|up\s+to\s+you|whichever\s+you\s+(prefer|like)|"
    r"if\s+you\s+prefer|your\s+choice|use\s+your\s+judge?ment|pick\s+one)\b",
    re.I,
)
PATH_RES = [
    (re.compile(r"(?<![\w:/.])/(Users|home|private|var/folders|tmp)/"), "unix absolute path"),
    (re.compile(r"(?<![\w])[A-Za-z]:\\"), "Windows drive path"),
    (re.compile(r"(?<![\w~])~/"), "home-relative path"),
]
TEST_WORD_RE = re.compile(r"\btests?\b", re.I)
TEST_VERB_RE = re.compile(r"\b(chang\w*|edit\w*|modif\w*|touch\w*|updat\w*|rewrit\w*)\b", re.I)
NO_TEST_CHANGES_RE = re.compile(
    r"\bno\s+(existing\s+)?tests?\s+(chang|edit|modif)|\bno\s+changes?\s+to\s+(the\s+)?(existing\s+)?tests?", re.I
)
TEST_PERMISSION_RE = re.compile(
    r"\b(may|must\s+not|may\s+not|mustn'?t|can|cannot|can'?t|do\s+not|don'?t|never|only|allowed|"
    r"not\s+allowed|unchanged|off[\s-]limits|frozen|read[\s-]only)\b",
    re.I,
)


def strip_code(text: str) -> str:
    return INLINE_CODE_RE.sub(" ", FENCE_RE.sub(" ", text))


def count_examples(text: str) -> int:
    """Count bullet / numbered / table-row examples after the MUST-NOT-CHANGE marker."""
    m = MNC_RE.search(text)
    if not m:
        return 0
    rest = text[m.end():].split("\n")
    # drop the remainder of the marker line itself
    rest = rest[1:]
    count = 0
    seen_any = False
    for i, line in enumerate(rest):
        s = line.strip()
        if s.startswith("#") and seen_any:
            break
        if s.startswith("#") and not seen_any:
            break
        if not s:
            continue
        if re.match(r"^\|?\s*:?-{2,}", s):  # table separator
            continue
        is_bullet = bool(re.match(r"^([-*+]|\d+[.)])\s+\S", s))
        is_row = s.startswith("|") and s.count("|") >= 2
        if is_row:
            nxt = rest[i + 1].strip() if i + 1 < len(rest) else ""
            if re.match(r"^\|?\s*:?-{2,}", nxt):  # header row
                continue
        if is_bullet or is_row:
            count += 1
            seen_any = True
        elif seen_any and not line.startswith((" ", "\t")):
            break  # prose paragraph after the list ends it
    return count


SAFE_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/@+-]{0,200}")


def git_head(repo: str, branch: str):
    # The branch name comes from the brief text, so only plain ref names reach git
    # (never an option such as --output=..., never a shell: list args, shell=False).
    if not SAFE_REF.fullmatch(branch or "") or not os.path.isdir(repo):
        return None
    for ref in (branch, "origin/" + branch):
        try:
            out = subprocess.run(
                ["git", "-C", repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}"],
                capture_output=True, text=True, timeout=20,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    return None


def check(text: str, **opts) -> dict:
    cfg = dict(DEFAULTS)
    cfg.update({k: v for k, v in opts.items() if v is not None})
    skip = set(cfg["skip"] or [])
    failures, warnings = [], []

    def fail(name, msg):
        if name not in skip:
            failures.append({"check": name, "message": msg})

    def warn(name, msg):
        if name not in skip:
            warnings.append({"check": name, "message": msg})

    size = len(text.encode("utf-8"))
    if size > cfg["max_bytes"]:
        fail("size", f"brief is {size} bytes, limit {cfg['max_bytes']}: workers lose the middle of long briefs; "
                     "split it into smaller tasks or link verifiable content instead of pasting it")

    prose = strip_code(text)

    # branch + head
    bm = BRANCH_RE.search(text)
    branch = bm.group(1) if bm else None
    if not branch or branch.lower() in PLACEHOLDER_BRANCHES:
        fail("branch", 'no real branch named: add a line like "Branch: fix/login-redirect"')
        branch = None
    hm = None
    for m in HEAD_RE.finditer(text):
        h = m.group(2)
        if re.search(r"\d", h) and len(set(h.lower())) > 2:
            hm = m
            break
    if not hm:
        fail("head", 'no head commit named: add "Head: <7-40 hex sha>" read from git seconds before sending')
    elif branch and cfg.get("repo"):
        live = git_head(cfg["repo"], branch)
        if live is None:
            warn("head", f"could not verify {branch} in {cfg['repo']} (branch not found or git failed)")
        elif not live.lower().startswith(hm.group(2).lower()):
            fail("head", f"brief says {hm.group(2)} but {branch} is at {live[:10]}: re-read the head and resend")

    if not ACCEPT_RE.search(text):
        fail("accept", 'no acceptance line: add "Done = <observable result>" or an "Acceptance" section')

    # rule/heuristic briefs need must-not-change examples
    rw = [w for w in cfg["rule_words"] if w]
    rule_re = re.compile(r"\b(" + "|".join(re.escape(w) for w in rw) + r")\b", re.I) if rw else None
    if rule_re and rule_re.search(prose):
        if not MNC_RE.search(text):
            fail("examples", "brief mentions a rule/heuristic but has no MUST-NOT-CHANGE section: "
                             f"list {cfg['min_examples']}-5 real-looking inputs that must keep today's output")
        else:
            n = count_examples(text)
            if n < cfg["min_examples"]:
                fail("examples", f"MUST-NOT-CHANGE has {n} example(s), need at least {cfg['min_examples']} "
                                 "(bullets, numbered lines or table rows)")
            if not re.search(r"\b(ran|run|verified|tested|checked)\b[^\n]{0,60}\b(examples?|rule|inputs?)\b", text, re.I) \
                    and not re.search(r"\b(examples?|rule|inputs?)\b[^\n]{0,60}\b(verified|tested|checked|pass(ed)?)\b", text, re.I):
                warn("examples", "does not say the rule was run against the examples first")

    # tests statement
    ok_tests = False
    for line in prose.splitlines():
        if NO_TEST_CHANGES_RE.search(line) or (
            TEST_WORD_RE.search(line) and TEST_VERB_RE.search(line) and TEST_PERMISSION_RE.search(line)
        ):
            ok_tests = True
            break
    if not ok_tests:
        fail("tests", 'no statement about tests: say which existing tests may change and which may not '
                      '(e.g. "Tests may change: tests/new_*.py. Existing tests on main must not change.")')

    # open choices
    problems = []
    for n, line in enumerate(prose.splitlines(), 1):
        s = line.strip()
        for q in re.finditer(r"([^.?!]*)\?", s):
            if re.search(r"\bor\b", q.group(1), re.I):
                problems.append(f'line {n}: unanswered choice "{q.group(0).strip()[:70]}"')
        m = OPEN_DECISION_RE.search(s)
        if m:
            problems.append(f'line {n}: open decision "{m.group(0)}"')
    lowered = prose.lower()
    if re.search(r"\boption\s+a\b", lowered) and re.search(r"\boption\s+b\b", lowered) and not DECISION_RE.search(prose):
        problems.append("Option A / Option B listed with no decision stated")
    if problems:
        fail("choices", "decisions left to the worker, make them in the brief: " + "; ".join(problems[:4]))

    # local paths
    bad = []
    for rx, label in PATH_RES:
        m = rx.search(text)
        if m:
            frag = re.match(r"\S+", text[m.start():]).group(0)[:40].rstrip(".,;:)")
            bad.append(f"{label} '{frag}'")
    if bad:
        fail("paths", "worker cannot read your machine: carry the content inline instead of " + ", ".join(bad))

    checks_run = [c for c in ALL_CHECKS if c not in skip]
    return {"pass": not failures, "bytes": size, "failures": failures, "warnings": warnings,
            "checks_run": checks_run}


def build_parser():
    p = argparse.ArgumentParser(
        prog="brief_check.py",
        description="Lint a worker brief: exact branch + head commit, acceptance line, MUST-NOT-CHANGE examples, "
                    "tests statement, no open A/B choices, small size, no local paths. Prints PASS or FAIL with reasons.",
        epilog="Exit codes: 0 PASS, 1 FAIL, 2 usage error. Checks: " + ", ".join(ALL_CHECKS),
    )
    p.add_argument("file", help="brief file, or - for stdin")
    p.add_argument("--max-bytes", type=int, help=f"size limit (default {DEFAULTS['max_bytes']})")
    p.add_argument("--min-examples", type=int, help=f"MUST-NOT-CHANGE examples required (default {DEFAULTS['min_examples']})")
    p.add_argument("--rule-words", help="comma list of words that mean 'this brief changes a rule/heuristic'")
    p.add_argument("--skip", action="append", default=[], metavar="CHECK",
                   help="skip a check (repeatable; 'git' = branch+head). Checks: " + ", ".join(ALL_CHECKS))
    p.add_argument("--repo", help="git repo dir: also verify the brief's head is still the head of its branch")
    p.add_argument("--config", help="JSON file with the same keys as the options (max_bytes, min_examples, rule_words, skip)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    opts = {}
    if args.config:
        try:
            with open(args.config, encoding="utf-8") as f:
                opts.update(json.load(f))
        except (OSError, ValueError) as e:
            print(f"error: cannot read config: {e}", file=sys.stderr)
            return 2
    if args.max_bytes is not None:
        opts["max_bytes"] = args.max_bytes
    if args.min_examples is not None:
        opts["min_examples"] = args.min_examples
    if args.rule_words is not None:
        opts["rule_words"] = [w.strip() for w in args.rule_words.split(",") if w.strip()]
    skip = list(opts.get("skip", [])) + args.skip
    if "git" in skip:
        skip += ["branch", "head"]
    bad = [s for s in skip if s not in ALL_CHECKS and s != "git"]
    if bad:
        print(f"error: unknown check(s) to skip: {', '.join(bad)}", file=sys.stderr)
        return 2
    opts["skip"] = skip
    if args.repo:
        opts["repo"] = args.repo
    try:
        text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
    except OSError as e:
        print(f"error: cannot read brief: {e}", file=sys.stderr)
        return 2
    res = check(text, **opts)
    name = "stdin" if args.file == "-" else args.file
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        kb = res["bytes"] / 1000.0
        if res["pass"]:
            print(f"PASS  {name} ({kb:.1f} KB, {len(res['checks_run'])} checks)")
        else:
            print(f"FAIL  {name} ({kb:.1f} KB, {len(res['failures'])} problem(s))")
            for f in res["failures"]:
                print(f"  x {f['check']}: {f['message']}")
        for w in res["warnings"]:
            print(f"  ! {w['check']}: {w['message']}")
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
