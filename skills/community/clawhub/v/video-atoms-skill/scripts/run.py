#!/usr/bin/env python3
"""视频剪辑工具箱 Skill 的统一脚本入口。

用法：python scripts/run.py <group> <atom> ...
已接入 ops.doctor、media.*、detect.*、evidence.merge、intervals.* 与 cut.verify（共 42 个原子）。
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import traceback
from pathlib import Path
from typing import Any, NoReturn

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from slice import SKILL_NAME, __version__, cut, detect, evidence, intervals, media, ops  # noqa: E402  # noqa: E402
from slice.config import load_config  # noqa: E402
from slice.errors import SegError  # noqa: E402


def _force_utf8_stdio() -> None:
    """Windows 管道下强制 UTF-8 输出，保证 JSON 信封与中文文案不乱码。"""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8")


class JsonArgumentParser(argparse.ArgumentParser):
    """参数错误转为 USAGE_INVALID 异常，由 main 输出统一错误信封。"""

    def error(self, message: str) -> NoReturn:
        raise SegError(
            "USAGE_INVALID",
            message,
            hint="查看 `--help` 确认命令与参数格式",
            details={"prog": self.prog, "usage": self.format_usage().strip()},
        )


def _group_modules() -> list[tuple[str, Any]]:
    return [
        ("ops", ops),
        ("media", media),
        ("detect", detect),
        ("evidence", evidence),
        ("intervals", intervals),
        ("cut", cut),
    ]


def build_parser() -> JsonArgumentParser:
    parser = JsonArgumentParser(
        prog="run.py",
        description="视频剪辑工具箱（video-atoms-skill）：面向 Agent 的独立通用视频处理原子工具集。",
        epilog=("全部 42 个原子可用：ops doctor、media.*、detect.*、evidence.merge、intervals.* 与 cut.verify。"),
    )
    parser.add_argument("--version", action="store_true", help="以 JSON 输出 skill_version")
    group_subparsers = parser.add_subparsers(dest="group", title="原子分组", parser_class=JsonArgumentParser)
    for group_name, module in _group_modules():
        atoms: dict[str, Any] = getattr(module, "ATOMS", {})
        if not atoms:
            continue
        group_parser = group_subparsers.add_parser(
            group_name,
            help=(module.__doc__ or group_name).strip().splitlines()[0],
            description=(module.__doc__ or group_name).strip(),
        )
        atom_subparsers = group_parser.add_subparsers(
            dest="atom",
            title=f"{group_name} 原子",
            required=True,
            parser_class=JsonArgumentParser,
        )
        for atom_module in atoms.values():
            atom_module.add_parser(atom_subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    _force_utf8_stdio()
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        if args.version:
            payload = {"ok": True, "skill_name": SKILL_NAME, "skill_version": __version__}
            print(json.dumps(payload, ensure_ascii=False))
            return 0
        if not getattr(args, "group", None):
            parser.print_help()
            return 0
        config_path = getattr(args, "config", None)
        if config_path is not None:
            args.config_data = load_config(config_path)
        envelope = args.handler(args)
        print(json.dumps(envelope, ensure_ascii=False))
        return 0
    except SegError as exc:
        print(json.dumps(exc.to_payload(), ensure_ascii=False))
        return exc.exit_code
    except Exception as exc:  # noqa: BLE001
        traceback.print_exc(file=sys.stderr)
        payload = {
            "ok": False,
            "code": "INTERNAL_ERROR",
            "message": f"内部错误：{exc}",
            "hint": "查看 stderr 日志定位问题，并确认输入文件与环境正常",
            "details": {"error": str(exc)},
        }
        print(json.dumps(payload, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
