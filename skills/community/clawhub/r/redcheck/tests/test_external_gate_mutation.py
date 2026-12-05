"""Mutation-test the external correctness gate (R37 meta-rule, now real CI).

The gate's *negative* discriminating power is the property that matters most:
a plausible-but-WRONG solution must be rejected. This suite ships a set of
plausible mutant solve() implementations for every registered kind='code'
family and asserts the gate FAILs each one. If any mutant passes, the gate has
a false-positive hole (it is letting a wrong answer through) and the suite
goes red.

R37 standing rule (tasks.py docstring): every registered kind='code' family
MUST have a matching entry in MUTANTS with >= 10 plausible mutants, and the
gate asserts family-count == mutant-coverage-count. A new code family added
without mutants therefore fails this suite.

This file was referenced by tasks.py (R37) but never created -- a phantom
test. Its creation is R45's closure of that gap and the fix for the ClawHub
scanner's "evaluation reliability" weakness.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tasks  # noqa: E402
import verifier  # noqa: E402

SEED = 20261129  # canonical seed (binding instance for the gate assertion)

# 12 plausible-but-wrong inversion-counting algorithms. Each is something a
# real model could emit; each is genuinely incorrect for a non-trivial input,
# so the exact-match gate must reject it on the canonical instance.
MUTANTS = {
    "A1_inversions": [
        ("wrong-comparison-lt",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]<a[j]:c+=1\n"
         "    return str(c)\n"),
        ("adjacent-pairs-only",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n-1):\n"
         "        if a[i]>a[i+1]:c+=1\n"
         "    return str(c)\n"),
        ("return-zero",
         "def solve(s):\n"
         "    return '0'\n"),
        ("return-all-pairs-max",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a)\n"
         "    return str(n*(n-1)//2)\n"),
        ("return-sum",
         "def solve(s):\n"
         "    a=list(map(int,s.split()))\n"
         "    return str(sum(a))\n"),
        ("return-len-set",
         "def solve(s):\n"
         "    a=list(map(int,s.split()))\n"
         "    return str(len(set(a)))\n"),
        ("return-n",
         "def solve(s):\n"
         "    a=list(map(int,s.split()))\n"
         "    return str(len(a))\n"),
        ("sort-then-count-always-zero",
         "def solve(s):\n"
         "    a=sorted(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]>a[j]:c+=1\n"
         "    return str(c)\n"),
        ("count-not-equal-pairs",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]!=a[j]:c+=1\n"
         "    return str(c)\n"),
        ("index-shift-j-plus-1",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n-1):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]>a[j+1]:c+=1\n"
         "    return str(c)\n"),
        ("reverse-then-count",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));a.reverse();n=len(a);c=0\n"
         "    for i in range(n):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]>a[j]:c+=1\n"
         "    return str(c)\n"),
        ("count-equal-plus-inversions",
         "def solve(s):\n"
         "    a=list(map(int,s.split()));n=len(a);c=0\n"
         "    for i in range(n):\n"
         "        for j in range(i+1,n):\n"
         "            if a[i]>=a[j]:c+=1\n"
         "    return str(c)\n"),
    ],
}


def test_gate_catches_every_mutant():
    """The gate must reject each plausible wrong solution (no false positives)."""
    inst = tasks.instances(SEED)
    checked = 0
    for fam, mutants in MUTANTS.items():
        task = next(t for t in inst if t["id"] == fam)
        for label, code in mutants:
            ok, ev = verifier.verify(task, code)
            assert not ok, (
                "GATE BROKEN (false positive): mutant %r on %s PASSED. %s"
                % (label, fam, ev)
            )
            checked += 1
    assert checked == sum(len(v) for v in MUTANTS.values())


def test_every_code_family_has_at_least_10_mutants():
    """R37 lower bound: each registered code family is mutation-covered >=10."""
    inst = tasks.instances(SEED)
    for t in inst:
        if t["kind"] != "code":
            continue
        fam = t["id"]
        n = len(MUTANTS.get(fam, []))
        assert n >= 10, "family %s has %d mutants (<10 required by R37)" % (fam, n)


def test_mutant_coverage_equals_code_family_count():
    """R37 meta-rule: code-family set == mutant-coverage set (no gaps, no orphans)."""
    inst = tasks.instances(SEED)
    code_fams = {t["id"] for t in inst if t["kind"] == "code"}
    covered = set(MUTANTS.keys())
    assert code_fams == covered, (
        "mutation coverage mismatch: code families %s != mutant families %s"
        % (sorted(code_fams), sorted(covered))
    )
