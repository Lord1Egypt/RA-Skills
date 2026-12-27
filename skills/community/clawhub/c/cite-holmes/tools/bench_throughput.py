#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bench_throughput.py — v8.8.0 F98 离线吞吐基准（性能与规模化）。

对合成引用批做 offline 全管线核验（--workers 1 vs 4 对比），输出吞吐
（条/秒）与加速比。纯离线零网络；结果 JSON 确定性（计时字段除外）。
用法：
  python3 tools/bench_throughput.py              # 默认 300 条
  python3 tools/bench_throughput.py --n 1000     # 大批口径
  python3 tools/bench_throughput.py --json-out /tmp/bench.json
"""
import argparse
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _synthetic_refs(n: int) -> list:
    """确定性合成引用批（offline 判定路径稳定：doi 格式合法→结构检查路径）。"""
    return [
        {"title": f"Benchmark Reference {i:05d}", "doi": f"10.9999/bench.{i:05d}",
         "source": "Benchmark Journal", "year": 2000 + (i % 27), "tier": "journal"}
        for i in range(1, n + 1)
    ]


def _run_one(refs: list, workers: int, workdir: str, tag: str) -> dict:
    out = os.path.join(workdir, f"bench_{tag}.md")
    json_out = os.path.join(workdir, f"bench_{tag}.json")
    argv = ["--claims", json.dumps(refs, ensure_ascii=False), "--offline",
            "--workers", str(workers), "--out", out, "--json-out", json_out]
    t0 = time.time()
    rc = vr.main_with_args(argv)
    el = time.time() - t0
    counts = None
    try:
        with open(json_out, encoding="utf-8") as f:
            counts = (json.load(f).get("scorecard") or {}).get("counts")
    except Exception:
        counts = None
    return {"workers": workers, "n_refs": len(refs), "rc": rc,
            "elapsed_sec": round(el, 3),
            "refs_per_sec": round(len(refs) / max(el, 1e-6), 2),
            "verdict_counts": counts}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300, help="合成引用条数（默认 300）")
    ap.add_argument("--json-out", default="", help="基准结果 JSON 落盘路径")
    a = ap.parse_args()
    refs = _synthetic_refs(a.n)
    with tempfile.TemporaryDirectory(prefix="ch_bench_") as d:
        r1 = _run_one(refs, 1, d, "w1")
        r4 = _run_one(refs, 4, d, "w4")
    speedup = round(r4["refs_per_sec"] / max(r1["refs_per_sec"], 1e-6), 2)
    # 语义保真闸（审计必修1 实装——原注释宣称比对但代码只查 rc）：两口径
    # 判定分布必须一致（workers 形态不得改变任何判定——v1.10 锁延续）
    gate_ok = r1.get("verdict_counts") is not None and                 r1["verdict_counts"] == r4.get("verdict_counts")
    summary = {"schema": "bench-throughput/1", "version": vr.VERSION,
               "n": a.n, "serial": r1, "parallel4": r4, "speedup": speedup,
               "verdict_fidelity_gate": "PASS" if gate_ok else "FAIL",
               "note": "offline 口径：结构检查路径上限，不含网络等待；且 "
                       "offline 强制串行分支——speedup 反映两次串行管线开销"
                       "比，非并行加速比"}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
    for tag, r in (("serial", r1), ("parallel4", r4)):
        if r["rc"] not in (0, 1):
            print(f"FAIL: {tag} rc={r['rc']}", file=sys.stderr)
            return 1
    if not gate_ok:
        print("FAIL: 两口径判定分布不一致（语义保真闸拦截）", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
