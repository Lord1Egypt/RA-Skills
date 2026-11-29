#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""快速演示：用内置样例 DXF 跑一次完整识图，展示首屏 JSON。

跨平台实现（原 demo.sh 的等价物，ASCII/CRLF 的 .cmd 与 .sh 都转发到这里）：
    1. 确保 examples/sample_room.dxf 存在（SkillHub 轻量包不含 .dxf，用 generate_sample.py 重建）
    2. run_cad.py cad_scan 扫样例
    3. run_cad.py cad_measure 出测量候选
    4. cad_validate 契约校验（不通过只提示，不中断演示）
    5. _demo_preview.py 打首屏

用法：python demo.py [输出目录]
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
RUN_CAD = SCRIPTS_DIR / "run_cad.py"


def _run(args: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(RUN_CAD)] + args,
        cwd=str(SKILL_DIR),
        capture_output=kw.pop("capture_output", False),
        text=True,
        **kw,
    )


def main(argv: list[str] | None = None) -> int:
    # 子进程（扫描/测量）直接写 fd，本进程 print 若带块缓冲会跑到子进程输出之后，
    # 演示时序会错乱；行缓冲让两条流按真实顺序交错。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(line_buffering=True)
        except (AttributeError, ValueError):
            pass

    argv = list(sys.argv[1:] if argv is None else argv)
    out_dir = Path(argv[0]) if argv else Path(tempfile.mkdtemp(prefix="cad-demo-"))
    out_dir.mkdir(parents=True, exist_ok=True)

    sample = SKILL_DIR / "examples" / "sample_room.dxf"
    if not sample.is_file():
        print("== 重建内置样例 sample_room.dxf（轻量包不含 .dxf）==")
        gen = SCRIPTS_DIR / "generate_sample.py"
        rc = subprocess.run([sys.executable, str(gen), str(sample)]).returncode
        if rc != 0 or not sample.is_file():
            print("❌ 生成样例失败", file=sys.stderr)
            return 1
    print(f"样例: {sample}")

    detail = out_dir / "detail.json"
    print("== 1/3 扫描样例 ==")
    r = _run([
        "cad_scan", str(sample), "--only", "墙,柱", "--with-mtext", "--with-geom",
        "--cache-dir", str(out_dir / "cache"), "--detail-json", str(detail),
        "--format", "json", "-o", str(out_dir / "scan"), "--concise",
    ])
    if r.returncode != 0 or not detail.is_file():
        print("❌ 扫描失败（见上方输出）", file=sys.stderr)
        return r.returncode or 1

    print("== 2/3 生成测量候选 ==")
    meas_dir = out_dir / "measure"
    # 测量候选失败不阻断演示：样例只用于看首屏，不是交付物
    _run(["cad_measure", str(detail), "--out-dir", str(meas_dir)], capture_output=True)

    print("== 3/3 首屏 JSON（证据坐标/置信度/复核原因）==")
    cand = meas_dir / "cad-measurement-candidates.json"
    subject = cand if cand.is_file() else detail
    if cand.is_file():
        ok = _run(["cad_validate", str(cand)], capture_output=True).returncode == 0
        print(f"契约校验: {'通过' if ok else '未通过（见验证输出）'}")
    else:
        print("（未生成测量候选，直接展示扫描详情）")
    preview = SCRIPTS_DIR / "_demo_preview.py"
    subprocess.run([sys.executable, str(preview), str(subject)])

    print(f"\n输出目录: {out_dir}")
    files = sorted(
        str(p) for p in out_dir.rglob("*") if p.is_file() and "cache" not in p.parts
    )
    print("结果文件: " + " ".join(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
