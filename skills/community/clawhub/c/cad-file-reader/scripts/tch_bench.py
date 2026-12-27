#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tch_semantic 性能测量：重复实跑并输出机器可读结果。

用法：
    python3 tch_bench.py <图纸.dwg> [输出目录] [--repeat 3] [--cache-dir 目录]
"""

from __future__ import annotations

import argparse
import datetime
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="天正语义性能测量")
    parser.add_argument("dwg")
    parser.add_argument("out_dir", nargs="?", default=None)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--cache-dir", default=None)
    args = parser.parse_args()

    dwg = Path(args.dwg).expanduser().resolve()
    if not dwg.is_file():
        print("输入文件不存在: %s" % dwg)
        return 2
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir \
        else Path.cwd() / "tch_bench_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    script = HERE / "tch_semantic.py"

    runs = []
    for i in range(max(1, args.repeat)):
        with tempfile.TemporaryDirectory(prefix="tch-bench-") as tmp:
            run_dir = Path(tmp)
            cmd = [sys.executable, str(script), str(dwg), str(run_dir), "--no-cache"]
            if args.cache_dir:
                cmd[-1:-1] = ["--cache-dir", args.cache_dir]
            started = time.perf_counter()
            proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True)
            elapsed = time.perf_counter() - started
            summary_path = run_dir / "review_summary.json"
            summary = json.loads(summary_path.read_text(encoding="utf-8")) \
                if summary_path.is_file() else {}
            runs.append({
                "index": i + 1,
                "returncode": proc.returncode,
                "elapsed_seconds": round(elapsed, 3),
                "channels": summary.get("channels", {}),
                "stdout_tail": proc.stdout[-2000:],
            })

    elapsed_values = [r["elapsed_seconds"] for r in runs]
    report = {
        "schema": "tch-bench-v1",
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "dwg": str(dwg),
        "repeat": len(runs),
        "elapsed_seconds": {
            "min": min(elapsed_values),
            "max": max(elapsed_values),
            "mean": round(statistics.mean(elapsed_values), 3),
            "median": round(statistics.median(elapsed_values), 3),
        },
        "runs": runs,
    }
    path = out_dir / "tch_bench.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("性能报告: %s" % path)
    print("平均 %.3fs / 最短 %.3fs / 最长 %.3fs" %
          (report["elapsed_seconds"]["mean"], report["elapsed_seconds"]["min"],
           report["elapsed_seconds"]["max"]))
    return 0 if all(r["returncode"] == 0 for r in runs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
