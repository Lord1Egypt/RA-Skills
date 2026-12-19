#!/usr/bin/env python3
"""Compatibility wrapper forwarding to generate_master_xlsx.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_master_xlsx  # noqa: E402

if __name__ == "__main__":
    # Strip optional legacy --lang flag if passed
    argv = []
    skip_next = False
    for a in sys.argv[1:]:
        if skip_next:
            skip_next = False
            continue
        if a == "--lang":
            skip_next = True
            continue
        argv.append(a)
    sys.argv = [sys.argv[0], *argv]
    sys.exit(generate_master_xlsx.main())
