# -*- coding: utf-8 -*-
"""
定时报告入口（WorkBuddy自动化调用）
====================================
用法:
  python run_report.py                     # 按"当前该上的课"生成报告（定时任务到点调这个）
  python run_report.py 人工智能 1班        # 手动指定课程班级立即生成
  python run_report.py --next              # 查看课表和最近的课
  python run_report.py --qr                # 扫码登录（会话失效时用）
输出: reports/ 目录下 markdown 报告 + 控制台打印（WorkBuddy会捕获转发给你）
"""
import sys, os, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
REPORT_DIR = os.path.join(BASE, "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


def report_for(course, clazz):
    """生成指定课程班级的报告，返回(文件路径, markdown)"""
    from schedule import load_session
    from report import gather_class_report, build_report
    cx = load_session()
    if cx is None:
        print("⚠️ 学习通会话已失效，请运行: python run_report.py --qr 扫码登录")
        return None, None
    data = gather_class_report(cx, course, clazz)   # 实时抓学习通，不读本地缓存
    md = build_report(data)
    print(f"✓ 数据抓取时间: {data.get('fetch_time', '-')}（学习通实时接口）")
    fname = os.path.join(REPORT_DIR, f"{course}_{clazz}_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.md")
    with open(fname, "w", encoding="utf-8") as f:
        f.write(md)
    return fname, md


def current_class():
    """当前时间点该上的课（上课前60分钟到上课后都算）"""
    from schedule import next_class_slots
    now = datetime.datetime.now()
    for x in next_class_slots(now, hours_ahead=1):
        # fire_at已过 且 上课时间在60分钟内
        if x["fire_at"] <= now and (x["class_at"] - now).total_seconds() <= 60 * 60:
            return x["slot"]
    return None


def main():
    args = sys.argv[1:]

    if "--next" in args:
        from schedule import load_timetable, next_class_slots
        tt = load_timetable()
        print("=== 我的课表 ===")
        for t in sorted(tt, key=lambda x: (x["weekday"], x["start_time"])):
            wd = "一二三四五六日"[t["weekday"] - 1]
            print(f"  周{wd} {t['start_time']} {t['course']} {t['clazz']} (提前{t['remind_before']}分钟提醒)")
        print()
        print("=== 未来7天将上的课 ===")
        for x in next_class_slots(hours_ahead=24 * 7):
            wd = "一二三四五六日"[x["slot"]["weekday"] - 1]
            print(f"  {x['class_at'].strftime('%m-%d %H:%M')}(周{wd}) {x['slot']['course']} {x['slot']['clazz']}"
                  f" → 提醒时刻 {x['fire_at'].strftime('%m-%d %H:%M')}")
        return

    if "--qr" in args:
        from chaoxing import qr_login_interactive
        from schedule import save_session
        client = qr_login_interactive()
        save_session(client)
        print("✓ 扫码登录成功，会话已缓存")
        return

    if len(args) >= 2:
        course, clazz = args[0], args[1]
    else:
        slot = current_class()
        if not slot:
            print("当前没有即将开始的课。手动指定: python run_report.py <课程名> <班级名>")
            return
        course, clazz = slot["course"], slot["clazz"]
        print(f"⏰ 即将上课: {course} {clazz}，生成课前报告...")

    fname, md = report_for(course, clazz)
    if md:
        print()
        print(md)
        print()
        print(f"📎 报告已保存: {fname}")


if __name__ == "__main__":
    main()
