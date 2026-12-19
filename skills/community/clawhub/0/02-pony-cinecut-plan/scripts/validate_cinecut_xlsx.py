#!/usr/bin/env python3
"""Compatibility wrapper forwarding to 00-cinema-pipeline/scripts/validate_master_xlsx.py."""

import importlib.util
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parents[2] / "00-cinema-pipeline" / "scripts" / "validate_master_xlsx.py"
spec = importlib.util.spec_from_file_location("validate_master_xlsx", TARGET)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)

if __name__ == "__main__":
    if "--stage" not in sys.argv:
        sys.argv.extend(["--stage", "g2"])
    sys.exit(mod.main())
