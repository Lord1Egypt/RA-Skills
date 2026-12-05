#!/usr/bin/env python3
"""跨会话交接快照生成器。

把一段工作的目标、已完成、未完成、环境与下一步整理成结构化 Markdown，
便于直接粘贴回对话恢复上下文。
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

SECTIONS = [
    ("goal", "目标"),
    ("done", "已完成"),
    ("todo", "未完成"),
    ("env", "环境"),
    ("next", "下一步"),
]
# 可选段：交付契约要求带残留风险与可撤销的处置出口；缺失时留空由接手人补
OPTIONAL_SECTIONS = [
    ("risk", "残留风险与处置出口"),
]

TEMPLATE = """# 交接快照

<!-- 把本文件粘贴回对话，即可恢复上下文 -->

## 目标
<!-- 一句话说清这次要达成什么 -->

## 已完成
- <!-- 已经落地、且有证据的结果 -->

## 未完成
- <!-- 尚未做完或需要接续的部分 -->

## 环境
- <!-- 关键路径、命令、版本、依赖状态 -->

## 下一步
- <!-- 接着做的第一个动作 -->

## 残留风险与处置出口
- <!-- 已知未验证项、可撤回/回滚的动作；没有就写"无" -->
"""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: 参数错误：{message}\n")


def to_bullets(raw: str) -> list:
    items = []
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- "):
            line = line[2:].strip()
        if line:
            items.append(line)
    return items or ["无"]


def render(values: dict) -> str:
    parts = ["# 交接快照", "", f"> 生成时间：{datetime.now().astimezone().isoformat(timespec='seconds')}", ""]
    for key, title in SECTIONS + OPTIONAL_SECTIONS:
        raw = values.get(key, "") or ""
        if isinstance(raw, list):
            raw = "\n".join(raw)
        parts.append(f"## {title}")
        for item in to_bullets(raw):
            parts.append(f"- {item}")
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def main(argv=None) -> int:
    parser = Parser(description="生成跨会话交接快照（目标/已完成/未完成/环境/下一步）。")
    parser.add_argument("--goal", action="append", help="本次目标")
    parser.add_argument("--done", action="append", help="已完成事项；可重复传入，或在一段内用换行分隔")
    parser.add_argument("--todo", action="append", help="未完成事项；可重复传入，或在一段内用换行分隔")
    parser.add_argument("--env", action="append", help="环境信息；可重复传入，或在一段内用换行分隔")
    parser.add_argument("--next", action="append", help="下一步动作；可重复传入，或在一段内用换行分隔")
    parser.add_argument("--risk", action="append", help="残留风险与处置出口（可选）；可重复传入")
    parser.add_argument("--out", help="写入该 md 路径；不指定则打印到标准输出")
    parser.add_argument("--template-only", action="store_true", help="只输出空白模板")
    args = parser.parse_args(argv)

    if args.template_only:
        content = TEMPLATE
    else:
        allowed = {"goal", "done", "todo", "env", "next", "risk"}
        values = vars(args)
        missing = [f"--{k}" for k, _ in SECTIONS if k not in allowed or not values.get(k)]
        if missing:
            parser.error("缺少必填内容：" + ", ".join(missing))
        content = render(vars(args))

    if args.out:
        try:
            parent = os.path.dirname(os.path.abspath(args.out))
            if parent and not os.path.isdir(parent):
                os.makedirs(parent, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(content)
        except OSError as exc:
            print(f"写入失败：{type(exc).__name__}", file=sys.stderr)
            return 1
        print(f"已生成交接快照：{args.out}")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
