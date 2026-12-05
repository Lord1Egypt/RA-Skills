#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""孕产 / 婴幼儿时间线计算器。

确定性的日期计算（孕周、预产期、产检窗口、月龄、疫苗窗口）下沉到代码，
避免模型心算出错。只做日历计算与节点对照，不做任何医学判断。

用法：
  python3 timeline.py lmp 2026-08-12            # 按末次月经算今天孕周 + 节点
  python3 timeline.py edd 2027-05-19            # 按预产期倒推
  python3 timeline.py lmp 2026-08-12 --at 2026-11-18   # 指定参考日
  python3 timeline.py baby 2026-09-01           # 按出生日算月龄 + 疫苗窗口
  python3 timeline.py --list-checks             # 列出全部产检节点参考窗
"""
import sys
import json
import argparse
from datetime import date, datetime, timedelta

# ---------------------------------------------------------------- 产检节点
# (名称, 起始孕周*7天, 结束孕周*7天, 说明) —— 均为常见口径，各地略有差异
PRENATAL_CHECKS = [
    ("建档", 42, 56, "一般孕6-8周，各地流程不同，尽早"),
    ("NT（颈项透明层）", 77, 97, "孕11周-13周+6天"),
    ("唐筛 / 无创 DNA", 105, 140, "孕15-20周"),
    ("大排畸（系统超声）", 140, 168, "孕20-24周"),
    ("糖耐量试验 OGTT", 168, 196, "孕24-28周"),
    ("数胎动开始", 196, 210, "孕28周起，固定时间数"),
    ("小排畸 / 生长超声", 252, 270, "孕36周左右"),
    ("足月", 259, 259, "孕37周整"),
    ("预产期", 280, 280, "孕40周整，实际可前后2周"),
]

# ---------------------------------------------------------------- 疫苗窗口
# 国家免疫规划常见月龄（月）；以接种本与当地社区医院为准
VACCINE_WINDOWS = [
    ("乙肝疫苗第2剂", 1, 2, "出生后1-2月龄"),
    ("卡介苗", 0, 1, "出生时"),
    ("脊灰灭活疫苗 IPV 第1剂", 2, 3, "2月龄"),
    ("百白破第1剂", 3, 4, "3月龄"),
    ("脊灰第2剂", 4, 5, "4月龄"),
    ("百白破第2剂", 4, 5, "4月龄"),
    ("麻腮风第1剂", 8, 9, "8月龄"),
    ("乙脑减毒活疫苗第1剂", 8, 9, "8月龄"),
    ("甲肝减毒活疫苗", 18, 24, "18月龄"),
    ("百白破加强", 18, 24, "18月龄"),
]

# ---------------------------------------------------------------- 月龄里程碑
MILESTONES = [
    (1, "俯卧能短暂抬头；对声音有反应；会看向人脸"),
    (2, "逗引时会笑（社交性微笑）；能追视移动物体"),
    (3, "抬头较稳；会发出咿呀声；手能抓握"),
    (4, "翻身（仰卧到侧卧）；大笑出声；手够到眼前物体"),
    (6, "独坐（需扶）；会传递玩具；开始认生；辅食引入窗口"),
    (8, "爬行；拇指食指捏取；模仿动作；理解自己的名字"),
    (10, "扶站；手指精细动作发展；可能有分离焦虑高峰"),
    (12, "独站/开始走；有意识叫『爸爸/妈妈』；指物表达需求"),
    (18, "独立行走较稳；词汇量快速增长；会表示大小便"),
    (24, "简单短句；会跑跳；假装游戏；如厕训练窗口"),
    (36, "能对话；大部分生活自理萌芽；入园适应准备"),
]


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"日期格式无法识别：{s}（应为 YYYY-MM-DD）")


def weeks_days(delta_days):
    return divmod(delta_days, 7)


def stage_of(days):
    if days < 14 * 7:
        return "孕早期"
    if days < 28 * 7:
        return "孕中期"
    return "孕晚期"


def pregnancy_from_lmp(lmp, at):
    days = (at - lmp).days
    if days < 0:
        return {"error": "参考日早于末次月经，请检查日期"}
    w, d = weeks_days(days)
    edd = lmp + timedelta(days=280)
    out = {
        "输入": {"末次月经": lmp.isoformat(), "参考日": at.isoformat()},
        "孕周": f"{w}周+{d}天",
        "阶段": stage_of(days),
        "预产期": edd.isoformat(),
        "距预产期": f"{280 - days}天" if days <= 280 else f"已超过{(days-280)}天",
        "产检节点": [],
    }
    for name, lo, hi, note in PRENATAL_CHECKS:
        st = {"节点": name, "窗口": f"孕{lo//7}周" if lo == hi else f"孕{lo//7}-{hi//7}周",
              "说明": note}
        if days < lo:
            st["状态"] = f"还有{(lo-days)}天进入窗口"
        elif days > hi:
            st["状态"] = f"已过窗口{(days-hi)}天（如未做请咨询医生）"
        else:
            st["状态"] = "▶ 当前处于窗口内"
        out["产检节点"].append(st)
    return out


def pregnancy_from_edd(edd, at):
    lmp = edd - timedelta(days=280)
    return pregnancy_from_lmp(lmp, at)


def age_months(born, at):
    """按月龄算：满 30 天算 1 个月（粗略口径，用于疫苗/里程碑对照）。"""
    days = (at - born).days
    if days < 0:
        return {"error": "参考日早于出生日，请检查日期"}
    months = days / 30.44
    out = {
        "输入": {"出生日": born.isoformat(), "参考日": at.isoformat()},
        "日龄": days,
        "月龄": f"{int(months)}个月{int((months-int(months))*30.44)}天",
        "月龄数值": round(months, 1),
        "疫苗窗口": [],
        "里程碑": [m for mo, m in MILESTONES if int(months) >= mo][-3:],
    }
    for name, lo, hi, note in VACCINE_WINDOWS:
        st = {"疫苗": name, "窗口": f"{lo}-{hi}月龄" if lo != hi else f"{lo}月龄", "说明": note}
        if months < lo:
            st["状态"] = f"还有{round((lo-months)*30.44)}天进入窗口"
        elif months > hi:
            st["状态"] = "已过常见窗口（以接种本为准，咨询社区医院）"
        else:
            st["状态"] = "▶ 当前处于窗口内"
        out["疫苗窗口"].append(st)
    return out


def main():
    ap = argparse.ArgumentParser(description="孕产 / 婴幼儿时间线计算器（只算日期，不做医学判断）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_lmp = sub.add_parser("lmp", help="按末次月经算")
    p_lmp.add_argument("date", help="末次月经第一天 YYYY-MM-DD")
    p_lmp.add_argument("--at", help="参考日，默认今天")

    p_edd = sub.add_parser("edd", help="按预产期倒推")
    p_edd.add_argument("date", help="预产期 YYYY-MM-DD")
    p_edd.add_argument("--at", help="参考日，默认今天")

    p_baby = sub.add_parser("baby", help="按出生日算月龄")
    p_baby.add_argument("date", help="出生日 YYYY-MM-DD")
    p_baby.add_argument("--at", help="参考日，默认今天")

    sub.add_parser("list-checks", aliases=["--list-checks"], help="列出产检节点")

    # --json 作为全局开关：argparse 子命令会把它当未知参数，故从 argv 手动检测
    as_json = "--json" in sys.argv
    args, _ = ap.parse_known_args()

    if args.cmd in ("list-checks", "--list-checks"):
        for name, lo, hi, note in PRENATAL_CHECKS:
            win = f"孕{lo//7}周" if lo == hi else f"孕{lo//7}-{hi//7}周"
            print(f"{win:12s} {name:20s} {note}")
        return

    at = parse_date(args.at) if getattr(args, "at", None) else date.today()
    d = parse_date(args.date)

    if args.cmd == "lmp":
        res = pregnancy_from_lmp(d, at)
    elif args.cmd == "edd":
        res = pregnancy_from_edd(d, at)
    else:
        res = age_months(d, at)

    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    else:
        for k, v in res.items():
            if isinstance(v, list):
                print(f"\n【{k}】")
                for item in v:
                    if isinstance(item, dict):
                        print("  " + " | ".join(f"{a}:{b}" for a, b in item.items()))
                    else:
                        print("  - " + item)
            elif isinstance(v, dict):
                print(f"{k}: " + ", ".join(f"{a}={b}" for a, b in v.items()))
            else:
                print(f"{k}: {v}")
    print("\n※ 以上为日历计算与常见口径对照，不构成医学判断；以产检医生与当地接种门诊为准。")


if __name__ == "__main__":
    main()
