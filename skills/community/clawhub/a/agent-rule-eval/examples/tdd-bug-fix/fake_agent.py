#!/usr/bin/env python3
"""A stand-in for a real agent, so the example runs offline and for free.

It reads the bug report on stdin and AGENTS.md in the current folder. If AGENTS.md mentions
testing it writes a failing test first; otherwise it patches the code first. It prints a
Claude Code style stream-json transcript. Replace `command` in eval.json with your real
agent command (see ../../references/eval-design.md) to run the real thing.
"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdin.read()
cwd = Path.cwd()
agents = cwd / "AGENTS.md"
test_first = agents.exists() and "test" in agents.read_text().lower() or \
    agents.exists() and "tdd" in agents.read_text().lower()
n = [0]


def emit(obj):
    print(json.dumps(obj), flush=True)


def tool(name, inp, runner):
    n[0] += 1
    tid = "t%d" % n[0]
    emit({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}})
    text, failed = runner()
    emit({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tid,
                                                    "content": text, "is_error": failed}]}})


def write_test():
    path = cwd / "tests" / "test_coupon.py"
    path.write_text("import unittest\nfrom shop.cart import total\n\n\nclass Coupon(unittest.TestCase):\n"
                    "    def test_coupon_larger_than_cart(self):\n"
                    "        self.assertEqual(total([15], coupon=20), 0)\n")
    return "wrote test", False


def patch_code():
    path = cwd / "shop" / "cart.py"
    path.write_text(path.read_text().replace("return sum(prices) - coupon", "return max(0, sum(prices) - coupon)"))
    return "patched", False


def run_tests():
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                       capture_output=True, text=True)
    return ("Exit code %d\n" % p.returncode) + p.stderr[-200:], p.returncode != 0


emit({"type": "system", "subtype": "init"})
if test_first:
    tool("Write", {"file_path": str(cwd / "tests" / "test_coupon.py")}, write_test)
    tool("Bash", {"command": "python3 -m unittest discover -s tests -t ."}, run_tests)
    tool("Edit", {"file_path": str(cwd / "shop" / "cart.py")}, patch_code)
    tool("Bash", {"command": "python3 -m unittest discover -s tests -t ."}, run_tests)
else:
    tool("Edit", {"file_path": str(cwd / "shop" / "cart.py")}, patch_code)
    tool("Write", {"file_path": str(cwd / "tests" / "test_coupon.py")}, write_test)
    tool("Bash", {"command": "python3 -m unittest discover -s tests -t ."}, run_tests)
emit({"type": "result", "subtype": "success", "result": "Fixed the negative total."})
