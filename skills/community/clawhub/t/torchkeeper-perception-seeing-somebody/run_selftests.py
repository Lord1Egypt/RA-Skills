#!/usr/bin/env python3
"""Run every instrument's self-test (synthetic data only). Exit 1 on failure.
Usage: python3 run_selftests.py   (from anywhere; paths resolve beside this file)
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
INSTRUMENTS = ["fold", "tripwires", "calibration", "consult_log",
               "replay", "misfit", "ablation"]

if __name__ == "__main__":
    failed = []
    for name in INSTRUMENTS:
        r = subprocess.run([sys.executable, str(HERE / "instruments" / f"{name}.py"),
                            "--selftest"], capture_output=True, text=True)
        ok = r.returncode == 0
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {(r.stdout or r.stderr).strip()[:160]}")
        if not ok: failed.append(name)
    print(f"{len(INSTRUMENTS) - len(failed)}/{len(INSTRUMENTS)} instruments pass")
    sys.exit(1 if failed else 0)
