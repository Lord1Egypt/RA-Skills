#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""年龄阶段定位器：把「孩子几岁/几年级」变成确定的阶段 + 教养重点 + 可加载的主题。

覆盖范围严格止于 10 岁 / 小学三年级（含）。超出即明确给出边界提示，不硬答。
这是确定性查表，不做任何发育判断或医学评估——里程碑只作家长对照参考。

用法：
  python3 growth_stages.py --age 4                 # 按周岁查（4 岁）
  python3 growth_stages.py --age 2 --months 6       # 2 岁 6 个月
  python3 growth_stages.py --grade 2                # 按小学年级查（二年级）
  python3 growth_stages.py --age 8 --json
  python3 growth_stages.py --list                   # 列出全部阶段
"""
import argparse
import json
import sys

# 阶段表：(起始岁, 结束岁, 阶段名, 发展重点, 高频教养议题, 建议加载主题)
STAGES = [
    (0, 1, "婴儿期", "大运动与感知：抬头/翻身/坐/爬，认生与依恋建立",
     "喂养、睡眠安全、黄疸、疫苗、辅食引入、分离焦虑初现",
     "新生儿与幼儿照护 / 危机安全"),
    (1, 3, "幼儿期", "语言爆发、独立行走、如厕训练、自我意识萌芽",
     "发脾气、打人咬人、分离焦虑、挑食、入园适应、如厕倒退",
     "行为与情绪 / 沟通话术 / 叙事场景"),
    (3, 6, "学龄前", "精细动作、社交规则、想象力、入学准备",
     "说谎、打人、分享困难、情绪命名、幼小衔接、专注力、兴趣班取舍",
     "行为与情绪 / 沟通话术 / 早教启蒙 / 家庭培养计划"),
    (6, 8, "小学低年级（一、二年级）", "学习习惯建立、读写过渡、同伴关系",
     "写作业拖延、注意力、考试焦虑、同伴冲突、家校沟通、阅读习惯",
     "学习支持 / 沟通话术 / 家庭培养计划 / 工具档案"),
    (8, 10, "小学中年级（三年级）", "抽象思维起步、自主学习、规则内化",
     "作业依赖、拖延、抗挫折、沉迷屏幕、亲子约定、自负责任",
     "学习支持 / 行为与情绪 / 迭代闭环 / 沟通话术"),
]

# 小学年级 → 年龄对照（常见入学年龄 6-7 岁）
GRADE_AGE = {1: 6, 2: 7, 3: 8}

# 边界：本 skill 止于 10 岁 / 三年级
MAX_AGE_EXCLUSIVE = 11
MAX_GRADE = 3


def locate(age=None, months=0, grade=None):
    if grade is not None:
        if grade not in GRADE_AGE:
            return {"error": "年级 %s 不在支持范围；本 skill 只覆盖小学 1-3 年级（对应约 6-10 岁）" % grade}
        age = GRADE_AGE[grade]
        basis = "小学%d年级（约%d岁）" % (grade, age)
    elif age is not None:
        basis = "%d岁%s" % (age, ("%d个月" % months) if months else "")
    else:
        return {"error": "请提供 --age 或 --grade"}

    if age >= MAX_AGE_EXCLUSIVE or (grade is not None and grade > MAX_GRADE):
        return {
            "error": "超出范围",
            "basis": basis,
            "message": "本 skill 覆盖到 10 岁 / 小学三年级为止。%s 已超出，建议使用面向更大孩子的综合育儿或青少年技能。" % basis,
        }

    for lo, hi, name, dev, topics, refs in STAGES:
        if lo <= age < hi:
            return {
                "basis": basis,
                "stage": name,
                "age_range": "%d-%d岁" % (lo, hi - 1),
                "development_focus": dev,
                "common_topics": topics,
                "suggested_references": [r.strip() for r in refs.split("/")],
                "boundary_note": "里程碑仅作家长对照参考，不是发育评估；明显偏离请就医或咨询专业机构。",
            }
    return {"error": "未能定位阶段，请检查年龄输入"}


def main():
    ap = argparse.ArgumentParser(description="年龄阶段定位器（0-10 岁 / 小学三年级前）")
    ap.add_argument("--age", type=int, help="周岁，如 4")
    ap.add_argument("--months", type=int, default=0, help="额外的月数，如 6")
    ap.add_argument("--grade", type=int, help="小学年级 1/2/3")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    if args.list:
        print("阶段表（本 skill 止于 10 岁 / 三年级）：")
        for lo, hi, name, dev, topics, refs in STAGES:
            print("  %-8s %-22s %s" % ("%d-%d岁" % (lo, hi - 1), name, dev))
        return 0

    res = locate(args.age, args.months, args.grade)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        if "error" in res:
            print("定位失败：" + res["error"])
            if "message" in res:
                print(res["message"])
            return 1
        print("== 阶段定位 ==")
        print("判断依据: %s" % res["basis"])
        print("阶段: %s（%s）" % (res["stage"], res["age_range"]))
        print("发展重点: %s" % res["development_focus"])
        print("高频议题: %s" % res["common_topics"])
        print("建议加载: %s" % " / ".join(res["suggested_references"]))
        print("\n注意: %s" % res["boundary_note"])
    return 0 if "error" not in res else 1


if __name__ == "__main__":
    sys.exit(main())
