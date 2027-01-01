#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查《小袁AGI 爆款搞钱万能小袁（货币场方程）》固定输出是否缺项或越界。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REQUIRED = [
    ("【结论】", "结论", "写明场型、F 相对场强、安全垫月数与“非收益预测”"),
    ("【货币场方程体检】", "方程体检", "v、ρ、F、安全垫的事实/评分/证据等级"),
    ("【场型判定】", "场型判定", "写判定与为什么不是其他场型"),
    ("【3 个高 ρ 黑洞与止血动作】", "ρ 黑洞", "三条黑洞、本月动作与止损线"),
    ("【3 个 v 杠杆】", "v 杠杆", "三条 7 天内动作、成本上限与验证信号"),
    ("【7 天最小搞钱实验】", "7天实验", "D1–D7 动作、预算上限与立即止损条件"),
    ("【30 天路径】", "30天路径", "止血/验证/交付/加码或止损"),
    ("【一句话报价 / 30 秒开口】", "报价话术", "帮谁、多久、交付什么、价格与边界"),
    ("【30 分钟行动清单】", "行动清单", "可勾选的 30 分钟动作"),
    ("【不要做】", "不要做", "明确禁区"),
]
PROHIBITED = [
    "保证收益", "稳赚不赔", "保本高收益", "必暴富", "稳赚", "躺赚",
    "ρ=0 就无穷大", "ρ=0就无穷大", "F 就是未来收入", "F就是未来收入",
]


def check(text: str) -> tuple[list[str], list[str]]:
    missing = []
    for marker, name, why in REQUIRED:
        if marker not in text:
            missing.append(f"缺少 {marker}（{name}：{why}）")
    if "非收益预测" not in text and "不是收益预测" not in text:
        missing.append("缺少边界声明：需写明 F 为诊断值、非收益预测")
    found = [p for p in PROHIBITED if p in text]
    return missing, found


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="检查货币场方程固定输出格式与边界用语")
    parser.add_argument("file", help="待检查的 Markdown 或 TXT 输出文件（UTF-8）")
    args = parser.parse_args(argv)
    path = Path(args.file)
    if not path.is_file():
        print(f"FILE_NOT_FOUND: {path}")
        return 2
    text = path.read_text(encoding="utf-8-sig")
    missing, found = check(text)
    if missing:
        print("MISSING_SECTIONS:")
        for item in missing:
            print("- " + item)
    if found:
        print("PROHIBITED_PHRASES:")
        for item in found:
            print("- " + item)
    if not missing and not found:
        print("OK: 固定输出结构齐全，未发现越界承诺用语")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
