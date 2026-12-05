#!/usr/bin/env python3
"""中国工程日历：法定节假日、调休补班、工作日统计。

用法：
    python3 calendar_cn.py --year 2027
    python3 calendar_cn.py --from 2027-02-01 --to 2027-03-01
    python3 calendar_cn.py --check

数据源：assets/calendar-cn.json，逐年录入国务院办公厅通知。
缺年份不猜数，直接报"未录入"。
"""

import argparse
import json
import os
import sys
from datetime import date, timedelta

import plan_engine as pe

CJK_WD = ["一", "二", "三", "四", "五", "六", "日"]


def _hol_items(node):
    """统一读出假期区间。新旧两种存储都认：[a,b] 或 {start,end,name}。"""
    out = []
    for it in node.get("holidays") or []:
        if isinstance(it, dict):
            out.append((it.get("start"), it.get("end"), it.get("name") or ""))
        else:
            out.append((it[0], it[1], ""))
    return out


def _print_year(y):
    hol, wrk, missing = pe.load_cn_calendar(date(y, 1, 1), date(y, 12, 31))
    if missing:
        print("✗ %d 年安排未录入（需待国务院公布后补进 assets/calendar-cn.json）" % y)
        return 2
    start, end = date(y, 1, 1), date(y, 12, 31)
    cal = pe.Cal(start, hol, [5, 6], span=(end - start).days + 1, workdays=wrk)
    work = [d for d in cal.days if d.year == y]
    total = (end - start).days + 1
    print("%d 年：共 %d 日，工作日 %d 日，休息 %d 日（含法定节假日与调休）"
          % (y, total, len(work), total - len(work)))
    print("\n一、法定节假日与调休")
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                     "assets", "calendar-cn.json")
    with open(p, encoding="utf-8") as f:
        node = (json.load(f).get("years") or {}).get(str(y)) or {}
    for a, b, nm in _hol_items(node):
        d0, d1 = pe.parse_date(a), pe.parse_date(b)
        n = (d1 - d0).days + 1
        print("  %s ~ %s  %2d 日  %s%s" % (a, b, n, nm or "—",
                                          "" if n > 1 else "（周%s）" % CJK_WD[d0.weekday()]))
    print("\n二、调休上班的周末")
    for x in node.get("workdays") or []:
        d = pe.parse_date(x)
        print("  %s  周%s 上班" % (x, CJK_WD[d.weekday()]))
    # 月度工作日
    print("\n三、月度工作日")
    line = []
    for m in range(1, 13):
        lo = date(y, m, 1)
        hi = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
        n = sum(1 for d in work if lo <= d <= hi)
        line.append("%2d月 %2d 日" % (m, n))
    for i in range(0, 12, 4):
        print("  " + "   ".join(line[i:i + 4]))
    return 0


def count_workdays(d0, d1, path=None):
    """区间内工作日数（含两端）。供其它脚本调用。"""
    hol, wrk, missing = pe.load_cn_calendar(d0, d1, path)
    cal = pe.Cal(d0, hol, [5, 6], span=(d1 - d0).days + 1, workdays=wrk)
    return sum(1 for d in cal.days if d0 <= d <= d1), missing


def main():
    ap = argparse.ArgumentParser(description="中国工程日历查询与自检")
    ap.add_argument("--year", type=int, help="查看某年安排")
    ap.add_argument("--from", dest="d0", help="区间起 YYYY-MM-DD")
    ap.add_argument("--to", dest="d1", help="区间止 YYYY-MM-DD")
    ap.add_argument("--check", action="store_true", help="校验数据文件自洽性")
    args = ap.parse_args()

    if args.check:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                         "assets", "calendar-cn.json")
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        years = data.get("years") or {}
        bad = 0
        for y, node in sorted(years.items()):
            hol = []
            for a, b, nm in _hol_items(node):
                d0, d1 = pe.parse_date(a), pe.parse_date(b)
                if d1 < d0:
                    print("✗ %s 假期区间倒置：%s ~ %s" % (y, a, b)); bad += 1
                cur = d0
                while cur <= d1:
                    hol.append(cur)
                    cur += timedelta(days=1)
                if d0.year != int(y) or d1.year != int(y):
                    print("✗ %s 假期跨年：%s ~ %s" % (y, a, b)); bad += 1
            for x in node.get("workdays") or []:
                d = pe.parse_date(x)
                if d.year != int(y):
                    print("✗ %s 调休日不在本年：%s" % (y, x)); bad += 1
                if d.weekday() < 5:
                    print("✗ %s 调休日 %s 是周%s，不是周末，无需补班"
                          % (y, x, CJK_WD[d.weekday()])); bad += 1
                if d in hol:
                    print("✗ %s 调休日 %s 与放假期重叠" % (y, x)); bad += 1
        print("自检完成：%d 个年份，%s" % (len(years), "全部通过" if not bad else "%d 处问题" % bad))
        return 0 if not bad else 1

    if args.year:
        return _print_year(args.year)

    if args.d0 and args.d1:
        d0, d1 = pe.parse_date(args.d0), pe.parse_date(args.d1)
        n, missing = count_workdays(d0, d1)
        span = (d1 - d0).days + 1
        print("%s ~ %s：共 %d 日，工作日 %d 日" % (args.d0, args.d1, span, n))
        if missing:
            print("  注意：%s 年节假日安排未录入，本结果为按纯周末的估算值。"
                  % "、".join(str(x) for x in missing))
        return 0

    print("用法：--year 2027 ｜ --from 2027-02-01 --to 2027-03-01 ｜ --check")
    return 1


if __name__ == "__main__":
    import cli
    sys.exit(cli.run(main, "calendar_cn"))
