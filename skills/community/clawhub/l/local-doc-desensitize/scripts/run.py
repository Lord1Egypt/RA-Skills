#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stable cross-platform entry point for Agent hosts."""
import os
import subprocess
import sys


COMMANDS = {
    "doctor": "doctor.py",
    "detect": "detect_sensitive.py",
    "apply": "apply_mask.py",
    "verify": "verify_output.py",
    "serve": "ocr_server.py",
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("用法: run.py <doctor|detect|apply|verify|serve> [参数...]", file=sys.stderr)
        raise SystemExit(2)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    target = os.path.join(script_dir, COMMANDS[sys.argv[1]])
    completed = subprocess.run([sys.executable, target] + sys.argv[2:])
    raise SystemExit(completed.returncode)


if __name__ == "__main__":
    main()
