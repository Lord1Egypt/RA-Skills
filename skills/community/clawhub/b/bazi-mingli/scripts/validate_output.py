#!/usr/bin/env python3
"""
八字排盘输出校验脚本
Validates the JSON output from bazi_calc.py
"""

import json
import sys
from typing import List


def validate(data: dict) -> List[str]:
    """校验排盘 JSON 输出，返回错误列表"""
    errors = []

    # 1. 基本信息完整性
    if "basic_info" not in data:
        errors.append("缺少 basic_info")
    else:
        for field in ["gender", "solar_date", "lunar_date", "zodiac"]:
            if field not in data["basic_info"]:
                errors.append(f"basic_info 缺少 {field}")
        if data.get("basic_info", {}).get("gender") not in ("男", "女"):
            errors.append(f"性别无效: {data.get('basic_info', {}).get('gender')}")

    # 2. 四柱完整性
    if "bazi" not in data:
        errors.append("缺少 bazi（四柱八字）")
    else:
        for pillar in ["年柱", "月柱", "日柱", "时柱"]:
            if pillar not in data["bazi"]:
                errors.append(f"bazi 缺少 {pillar}")
            else:
                for field in ["ganzhi", "tiangan", "dizhi", "canggan", "shishen"]:
                    if field not in data["bazi"][pillar]:
                        errors.append(f"bazi.{pillar} 缺少 {field}")

    # 3. 五行统计合理性
    if "wuxing" not in data:
        errors.append("缺少 wuxing（五行统计）")
    else:
        wuxing = data["wuxing"]
        for element in ["金", "木", "水", "火", "土"]:
            if element not in wuxing:
                errors.append(f"wuxing 缺少 {element}")
            elif not isinstance(wuxing[element], (int, float)):
                errors.append(f"wuxing.{element} 不是数值: {wuxing[element]}")
        total = sum(v for v in wuxing.values() if isinstance(v, (int, float)))
        if total < 4 or total > 16:
            errors.append(f"五行总和异常: {total}（预期 4-16）")

    # 4. 日主分析
    if "rizhu" not in data:
        errors.append("缺少 rizhu（日主分析）")
    else:
        rizhu = data["rizhu"]
        if "overall" not in rizhu:
            errors.append("rizhu 缺少 overall（综合判断）")
        elif rizhu["overall"] not in ("身强", "身弱", "中和"):
            errors.append(f"日主判断无效: {rizhu['overall']}")

    # 5. 用神喜忌
    if "yongshen" not in data:
        errors.append("缺少 yongshen（用神喜忌）")
    else:
        for field in ["喜用神", "忌神"]:
            if field not in data["yongshen"]:
                errors.append(f"yongshen 缺少 {field}")

    # 6. 大运
    if "dayun" not in data:
        errors.append("缺少 dayun（大运排列）")
    elif not isinstance(data["dayun"], list):
        errors.append("dayun 应为列表")
    else:
        count = len(data["dayun"])
        if count < 6 or count > 12:
            errors.append(f"大运数量异常: {count}（预期 6-12）")
        for i, d in enumerate(data["dayun"]):
            if "干支" not in d:
                errors.append(f"dayun[{i}] 缺少干支")

    return errors


def main():
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(sys.stdin)

    errors = validate(data)

    if errors:
        print(f"❌ 校验失败，共 {len(errors)} 个问题：")
        for i, e in enumerate(errors, 1):
            print(f"  {i}. {e}")
        sys.exit(1)
    else:
        print("✅ 校验通过")
        sys.exit(0)


if __name__ == "__main__":
    main()
