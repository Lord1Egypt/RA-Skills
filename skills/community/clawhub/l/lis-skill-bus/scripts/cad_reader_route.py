#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lis-skill-bus CAD 统一执行入口：只依托 cad-file-reader 最新版。

用法：
    python3 scripts/cad_reader_route.py check
    python3 scripts/cad_reader_route.py run-tch --dwg 图.dwg --out 输出目录 [--cache-dir 目录]
    python3 scripts/cad_reader_route.py scan -- <cad_scan 参数...>          （需 cad-file-reader >= 0.67.1）
    python3 scripts/cad_reader_route.py model-dump --input 图.dwg --out model.json   （需 >= 0.68.0）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

MIN_VERSION = (0, 65, 0)
MIN_SCAN = (0, 67, 1)
MIN_MODEL = (0, 68, 0)


def _candidates() -> list[Path]:
    home = Path.home()
    return [
        Path(os.environ.get("CAD_FILE_READER_HOME")) if os.environ.get("CAD_FILE_READER_HOME") else None,
        home / ".workbuddy" / "skills" / "@user_43faedd6" / "cad-file-reader",
        home / ".workbuddy" / "skills" / "cad-file-reader",
        home / ".codex" / "skills" / "cad-file-reader",
        home / ".claude" / "skills" / "cad-file-reader",
    ]


def locate() -> tuple[Path | None, dict]:
    for path in _candidates():
        if not path or not path.is_dir():
            continue
        manifest_path = path / "manifest.json"
        entry = path / "scripts" / "run_cad.py"
        if not manifest_path.is_file() or not entry.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        version = str(manifest.get("version", "unknown"))
        base = version.split("+", 1)[0]
        nums = tuple(int(x) for x in re.findall(r"\d+", base)[:3]) or (0, 0, 0)
        return path, {
            "path": str(path),
            "name": manifest.get("name"),
            "version": version,
            "version_ok": nums >= MIN_VERSION,
            "entry": str(entry),
        }
    return None, {"path": None, "version": "unavailable", "version_ok": False}


def cmd_check(args) -> int:
    path, info = locate()
    info["ready"] = bool(path and info.get("version") and info["version_ok"])
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info["ready"] else 3


def cmd_run_tch(args) -> int:
    path, info = locate()
    if not path or not info.get("version_ok"):
        print("❌ lis-skill-bus 未找到 cad-file-reader >= 0.65.0；算量链不得自行解图。")
        return 3
    cmd = [sys.executable, str(path / "scripts" / "run_cad.py"),
           "tch_bootstrap", "--quiet"]
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        print("❌ tch_bootstrap 失败，天正后端未就绪。")
        return proc.returncode
    out = Path(args.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(path / "scripts" / "run_cad.py"),
           "tch_semantic", str(Path(args.dwg).expanduser().resolve()), str(out)]
    if args.cache_dir:
        cmd += ["--cache-dir", str(Path(args.cache_dir).expanduser().resolve())]
    print("bus → cad-file-reader %s → tch_semantic" % info["version"])
    return subprocess.run(cmd).returncode


def _nums(version: str) -> tuple[int, int, int]:
    base = str(version or "").split("+", 1)[0]
    return tuple(int(x) for x in re.findall(r"\d+", base)[:3]) or (0, 0, 0)


def _require(min_ver: tuple[int, int, int], what: str):
    path, info = locate()
    if not path or not info.get("version_ok") or _nums(info.get("version")) < min_ver:
        need = ".".join(str(x) for x in min_ver)
        print("❌ lis-skill-bus 未找到满足 %s 的 cad-file-reader（当前 %s）；%s 不得自行解图。"
              % (need, info.get("version"), what))
        return None, None
    return path, info


def cmd_scan(args) -> int:
    """把任意 cad_scan 参数透传给 cad-file-reader（下游只经总线识图）。"""
    path, info = _require(MIN_SCAN, "下游技能")
    if not path:
        return 3
    cmd = [sys.executable, str(path / "scripts" / "cad_scan.py")] + list(args.passthrough)
    print("bus → cad-file-reader %s → cad_scan" % info["version"], file=sys.stderr)
    return subprocess.run(cmd).returncode


def cmd_model_dump(args) -> int:
    """单图结构化模型转储（cad-model/v1）：文本/块引用+ATTRIB/标注/线/块定义。"""
    path, info = _require(MIN_MODEL, "bim/算量下游")
    if not path:
        return 3
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(path / "scripts" / "cad_model.py"),
           str(Path(args.input).expanduser().resolve()), "--out", str(out)]
    if args.indent:
        cmd.append("--indent")
    print("bus → cad-file-reader %s → cad_model (cad-model/v1)" % info["version"], file=sys.stderr)
    return subprocess.run(cmd).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="lis-skill-bus CAD 统一执行入口")
    sub = parser.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check")
    check.set_defaults(func=cmd_check)
    run = sub.add_parser("run-tch")
    run.add_argument("--dwg", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--cache-dir", default=None)
    run.set_defaults(func=cmd_run_tch)
    sc = sub.add_parser("scan")
    sc.add_argument("passthrough", nargs=argparse.REMAINDER)
    sc.set_defaults(func=cmd_scan)
    md = sub.add_parser("model-dump")
    md.add_argument("--input", required=True, help="DWG/DXF 路径")
    md.add_argument("--out", required=True, help="cad-model/v1 JSON 输出路径")
    md.add_argument("--indent", action="store_true")
    md.set_defaults(func=cmd_model_dump)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
