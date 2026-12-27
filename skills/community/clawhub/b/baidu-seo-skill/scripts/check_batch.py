#!/usr/bin/env python3
"""批量跑 SEO 体检：对一个目录（或一堆文件）里的所有 HTML 执行 `check`，汇总成报告。

单页用 CLI 就够，这个脚本解决「一个项目几十个页面，不想一条条跑」的问题。

用法：
    python scripts/check_batch.py app/
    python scripts/check_batch.py app/ --json -o seo-report.json
    python scripts/check_batch.py a.html b.html --cli ./scripts/baidu-seo-cli-windows-amd64.exe

CLI 查找顺序：--cli 参数 > 环境变量 BAIDU_SEO_CLI > 同目录 baidu-seo-cli-* > PATH 里的 baidu-seo-cli。
退出码：0 全部通过（P0=0）；1 存在 P0 问题；2 无法执行检查（CLI 缺失/参数错误）。
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HTML_EXT = {".html", ".htm"}


def find_cli(explicit: str | None, script_dir: Path) -> str | None:
    if explicit:
        return explicit if Path(explicit).exists() else None
    env = os.environ.get("BAIDU_SEO_CLI")
    if env and Path(env).exists():
        return env
    for pattern in ("baidu-seo-cli-*", "baidu-seo-cli"):
        for cand in glob.glob(str(script_dir / pattern)):
            if Path(cand).is_file():
                return cand
    return shutil.which("baidu-seo-cli")


def collect(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for t in targets:
        p = Path(t)
        if p.is_dir():
            files.extend(sorted(f for f in p.rglob("*") if f.suffix.lower() in HTML_EXT))
        elif p.is_file() and p.suffix.lower() in HTML_EXT:
            files.append(p)
        elif p.is_file():
            print(f"! 跳过非 HTML 文件：{p}", file=sys.stderr)
        else:
            print(f"! 路径不存在：{p}", file=sys.stderr)
    return files


def run_check(cli: str, file: Path) -> dict:
    try:
        proc = subprocess.run(
            [cli, "check", "--file", str(file), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except Exception as e:  # noqa: BLE001
        return {"file": str(file), "error": f"{type(e).__name__}: {e}"}

    out = (proc.stdout or "").strip()
    if not out:
        return {"file": str(file), "error": (proc.stderr or "").strip() or f"exit={proc.returncode}"}
    try:
        data = json.loads(out)
    except json.JSONDecodeError:
        return {"file": str(file), "error": f"输出不是合法 JSON：{out[:200]}"}
    if proc.returncode not in (0, None) and "error" not in data:
        data["exit_code"] = proc.returncode
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description="批量跑 baidu-seo-cli check 并汇总")
    ap.add_argument("targets", nargs="+", help="目录或 HTML 文件")
    ap.add_argument("--cli", help="CLI 可执行文件路径")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出（适合流水线）")
    ap.add_argument("-o", "--output", help="同时把 JSON 报告写到文件")
    args = ap.parse_args()

    script_dir = Path(__file__).resolve().parent
    cli = find_cli(args.cli, script_dir)
    if not cli:
        print(
            "✗ 找不到 baidu-seo-cli。\n"
            "  先按 SKILL.md 第 1 节安装（scripts/install.sh 或 install.ps1），\n"
            "  或用 --cli 指定路径、设置环境变量 BAIDU_SEO_CLI。",
            file=sys.stderr,
        )
        return 2

    files = collect(args.targets)
    if not files:
        print("✗ 没找到任何 HTML 文件", file=sys.stderr)
        return 2

    results = []
    totals = {"P0": 0, "P1": 0, "P2": 0}
    for f in files:
        data = run_check(cli, f)
        results.append(data)
        summary = data.get("summary") or {}
        for k in totals:
            totals[k] += int(summary.get(k) or 0)

    report = {"cli": cli, "total_files": len(files), "totals": totals, "results": results}

    if args.output:
        Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"体检文件：{len(files)} 个    CLI：{cli}\n")
        for data in results:
            name = data.get("file", "?")
            if "error" in data:
                print(f"✗ {name}\n    检查失败：{data['error']}")
                continue
            s = data.get("summary") or {}
            flag = "✗" if int(s.get("P0") or 0) else "✓"
            print(f"{flag} {name}  P0={s.get('P0', 0)} P1={s.get('P1', 0)} P2={s.get('P2', 0)}")
            for issue in (data.get("issues") or [])[:5]:
                if issue.get("severity") == "P0":
                    print(f"    [P0] {issue.get('desc')}")
        print(f"\n合计：P0={totals['P0']} P1={totals['P1']} P2={totals['P2']}")
        if totals["P0"]:
            print("P0 不修完不要上报（收录基本不会生效）。修复参考 references/seo-checklist.md")
        else:
            print("P0 已清零，可以进入子链回扫与上报流程。")

    return 1 if totals["P0"] else 0


if __name__ == "__main__":
    sys.exit(main())
