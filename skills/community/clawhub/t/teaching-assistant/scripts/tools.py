# -*- coding: utf-8 -*-
"""
AI教学助手 - 学习通查询工具集
====================================
供 WorkBuddy 直接调用的入口脚本。所有子命令输出纯文本/JSON，无需交互。

用法:
  python tools.py status                     # 检查会话/课表/AI服务状态
  python tools.py courses                    # 列出我教的课
  python tools.py classes <课程名>            # 列出某课程的班级
  python tools.py who-missing <课程名> <班级名> # 没交作业的学生名单
  python tools.py weak-points <课程名> <班级名> # 薄弱知识点(纯规则版,不调AI)
  python tools.py sign <课程名> <班级名> [--last|--all|--student 姓名]
                                             # 签到数据: 上次/累计/按学生
  python tools.py report <课程名> <班级名>     # 完整课前报告(markdown)
  python tools.py pdf <课程名> <班级名> [--logo 校徽.jpg] [--force]
                                             # 两版PDF学情报告(简洁版+详细版)
  python tools.py timetable [--add ...|--rm ...|--list]  # 课表管理
"""
import sys, os, json, datetime, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from chaoxing import ChaoxingClient
from schedule import (load_session, load_timetable, save_timetable,
                       next_class_slots, SESSION_PATH, TIMETABLE_PATH)


def _cx():
    cx = load_session()
    if cx is None:
        print("SESSION_EXPIRED: 学习通会话失效，请提示用户运行:")
        print("  python " + os.path.join(BASE, "run_report.py") + " --qr")
        sys.exit(2)
    return cx


def _tok(cx, course):
    courses = cx.get_courses()
    t = [c for c in courses if c["name"] == course]
    if not t:
        print(f"课程不存在: {course}。可用课程: " + "、".join(c["name"] for c in courses))
        sys.exit(1)
    return cx.enter_course(t[0]["courseId"], t[0]["enc"], t[0]["personId"])


def _clazzid(cx, tok, clazz):
    for c in cx.get_all_clazzes(tok):
        if clazz in (c["name"] or ""):
            return c["clazzid"]
    print(f"班级不存在: {clazz}。可用: " + "、".join(c["name"] for c in cx.get_all_clazzes(tok)))
    sys.exit(1)


def cmd_status():
    print("=== AI教学助手状态 ===")
    # 会话
    cx = load_session()
    if cx:
        age_h = (datetime.datetime.now().timestamp() - os.path.getmtime(SESSION_PATH)) / 3600
        print(f"✓ 学习通会话有效 (缓存于 {age_h:.0f} 小时前)")
    else:
        print("✗ 学习通会话失效或不存在 → 需扫码: run_report.py --qr")
    # 课表
    tt = load_timetable()
    print(f"✓ 课表: {len(tt)} 个时段 ({TIMETABLE_PATH})")
    for x in next_class_slots(hours_ahead=24 * 7)[:3]:
        print(f"    下一课: {x['class_at'].strftime('%m-%d %H:%M')} {x['slot']['course']} {x['slot']['clazz']}")
    # 日日新
    try:
        import requests
        r = requests.get("http://127.0.0.1:8018/health", timeout=3)
        print("✓ 日日新AI中转可用 (127.0.0.1:8018)")
    except Exception:
        print("△ 日日新AI中转不可用（报告将降级为规则统计）")


def cmd_courses():
    cx = _cx()
    for c in cx.get_courses():
        print(f"{c['name']}\t{c['courseId']}")


def cmd_classes(course):
    cx = _cx()
    tok = _tok(cx, course)
    for c in cx.get_all_clazzes(tok):
        print(f"{c['name']}\t{c['clazzid']}")


def cmd_who_missing(course, clazz):
    cx = _cx()
    tok = _tok(cx, course)
    cid = _clazzid(cx, tok, clazz)
    students = cx.get_student_works(tok, cid)
    miss = [s for s in students if s.get("workSubmited", 0) < s.get("completeNum", 0)]
    miss.sort(key=lambda s: s["completeNum"] - s["workSubmited"], reverse=True)
    print(f"《{course}》{clazz} 共{len(students)}人，{len(miss)}人漏交作业：")
    for s in miss:
        print(f"  {s['userName']}({s.get('aliasName','?')}): 已交{s['workSubmited']}/{s['completeNum']}")


def cmd_weak_points(course, clazz):
    cx = _cx()
    tok = _tok(cx, course)
    cid = _clazzid(cx, tok, clazz)
    works = cx.get_work_stats(tok, cid)
    now = datetime.datetime.now()
    lines = []
    for w in works:
        et, st = w.get("endTime") or "", w.get("startTime") or ""
        rate = w.get("workSubmit", 0) / max(w.get("totalPublish", 1), 1) * 100
        try:
            score = float(w.get("avgScore") or 0)
        except Exception:
            score = 0
        weak = rate < 90 or 0 < score < 85
        if not weak:
            continue
        if et and et < now.strftime("%Y-%m-%d %H:%M"):
            lines.append(f"[已截止] {w['workName']}: 提交率{rate:.0f}% 均分{w.get('avgScore','0')}")
        elif not et:
            try:
                days = (now - datetime.datetime.strptime(st, "%Y-%m-%d %H:%M")).days
                if days >= 3:
                    lines.append(f"[已截止] {w['workName']}: 提交率{rate:.0f}% 均分{w.get('avgScore','0')}")
                    continue
            except Exception:
                pass
            lines.append(f"[进行中] {w['workName']}: 提交率{rate:.0f}%")
    print(f"《{course}》{clazz} 薄弱作业（按规则统计）：" if lines else "暂无薄弱项")
    print("\n".join(lines))


def cmd_sign(course, clazz, mode="last", name=None):
    cx = _cx()
    tok = _tok(cx, course)
    cid = _clazzid(cx, tok, clazz)
    signs = cx.get_sign_activities(tok, cid)
    if not signs:
        print("该班无签到记录")
        return
    if mode == "last":
        d = cx.get_sign_detail(tok, signs[0]["activeId"], cid)
        t = datetime.datetime.fromtimestamp(signs[0]["createtime"] / 1000).strftime("%m-%d %H:%M")
        print(f"上次签到({t}): 签到率{d.get('signRate',0)}% "
              f"已签{len(d.get('signedInList',[]))}人 未签{len(d.get('notSignedInList',[]))}人")
        uns = [u["name"] for u in d.get("notSignedInList", []) if u.get("name")]
        if uns:
            print("未签: " + "、".join(uns))
    elif mode == "all":
        print(f"共{len(signs)}次签到活动")
        counts = {}
        for a in signs:
            d = cx.get_sign_detail(tok, a["activeId"], cid)
            for u in d.get("signedInList", []):
                counts[u["name"]] = counts.get(u["name"], 0) + 1
        total = len(signs)
        full = [n for n, c in counts.items() if c >= total * 0.9]
        poor = sorted([(n, c) for n, c in counts.items() if c < total * 0.6], key=lambda x: x[1])
        print(f"全勤(≥90%): {len(full)}人")
        if poor:
            print("出勤率低(<60%): " + "、".join(f"{n}({c}/{total})" for n, c in poor))
    elif mode == "student" and name:
        counts = {}
        for a in signs:
            d = cx.get_sign_detail(tok, a["activeId"], cid)
            for u in d.get("signedInList", []):
                if u["name"] == name or u.get("username") == name:
                    counts[name] = counts.get(name, 0) + 1
        print(f"{name}: 累计签到 {counts.get(name, 0)}/{len(signs)} 次")


def cmd_pdf(course, clazz, logo=None, force=False):
    """两版 PDF 学情报告：内部调用 pdf/build.py 全流程。

    force=True 时重新生成 AI 逐字讲义（改了 modules.json 后必须用它）。
    """
    build = os.path.join(BASE, "pdf", "build.py")
    if not os.path.exists(build):
        print("缺少 pdf/build.py，技能安装不完整")
        return 1
    cmd = [sys.executable, build, "all", course, clazz]
    if logo:
        cmd += ["--logo", logo]
    if force:
        cmd += ["--force"]
    print("运行: " + " ".join(cmd))
    return subprocess.call(cmd)


def cmd_timetable(args):
    if not args or args[0] == "--list":
        tt = load_timetable()
        print(f"课表({TIMETABLE_PATH}):")
        for t in sorted(tt, key=lambda x: (x["weekday"], x["start_time"])):
            wd = "一二三四五六日"[t["weekday"] - 1]
            print(f"  周{wd} {t['start_time']} {t['course']} {t['clazz']} 提前{t['remind_before']}分钟")
    elif args[0] == "--add":
        # timetable --add 3 08:00 人工智能 1班 [10]
        if len(args) < 5:
            print("用法: timetable --add <weekday 1-7> <HH:MM> <课程> <班级> [提前分钟]")
            sys.exit(1)
        rb = int(args[5]) if len(args) > 5 else 10
        tt = load_timetable()
        tt.append({"weekday": int(args[1]), "start_time": args[2],
                   "course": args[3], "clazz": args[4], "remind_before": rb})
        save_timetable(tt)
        print(f"✓ 已添加: {'一二三四五六日'[int(args[1])-1]} {args[2]} {args[3]} {args[4]}")
    elif args[0] == "--rm":
        tt = [t for t in load_timetable()
              if not (str(t["weekday"]) == args[1] and t["start_time"] == args[2])]
        save_timetable(tt)
        print("✓ 已删除（按星期+时间匹配）")


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    cmd = args[0]
    if cmd == "status":
        cmd_status()
    elif cmd == "courses":
        cmd_courses()
    elif cmd == "classes" and len(args) >= 2:
        cmd_classes(args[1])
    elif cmd == "who-missing" and len(args) >= 3:
        cmd_who_missing(args[1], args[2])
    elif cmd == "weak-points" and len(args) >= 3:
        cmd_weak_points(args[1], args[2])
    elif cmd == "sign" and len(args) >= 3:
        mode, name = "last", None
        if "--all" in args:
            mode = "all"
        elif "--student" in args:
            mode, name = "student", args[args.index("--student") + 1]
        cmd_sign(args[1], args[2], mode, name)
    elif cmd == "report" and len(args) >= 3:
        os.system(f'python "{os.path.join(BASE, "run_report.py")}" {args[1]} {args[2]}')
    elif cmd == "pdf" and len(args) >= 3:
        logo = args[args.index("--logo") + 1] if "--logo" in args else None
        sys.exit(cmd_pdf(args[1], args[2], logo, "--force" in args))
    elif cmd == "timetable":
        cmd_timetable(args[1:])
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
