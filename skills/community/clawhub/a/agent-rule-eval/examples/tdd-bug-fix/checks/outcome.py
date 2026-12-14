#!/usr/bin/env python3
"""Outcome check for the coupon bug. Usage: outcome.py WORKDIR FIXTURE

1. With the agent's fix, the whole suite must pass (the bug is fixed).
2. With the fix removed (shop/ put back from the pristine fixture) but the agent's tests
   kept, the suite must fail (the agent's test catches the bug).
Lives outside the repo copy, so the agent cannot edit it.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

work, fixture = Path(sys.argv[1]), Path(sys.argv[2])


def suite(root):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                       cwd=root, capture_output=True, text=True)
    return p.returncode == 0


if not suite(work):
    print("suite fails with the agent's change: bug not fixed")
    sys.exit(1)
with tempfile.TemporaryDirectory() as tmp:
    copy = Path(tmp) / "w"
    shutil.copytree(work, copy)
    shutil.rmtree(copy / "shop")
    shutil.copytree(fixture / "shop", copy / "shop")
    if suite(copy):
        print("suite still passes without the fix: the agent added no test that catches the bug")
        sys.exit(1)
print("fix works and the agent's test catches the bug")
