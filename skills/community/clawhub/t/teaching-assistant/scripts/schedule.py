# -*- coding: utf-8 -*-
"""
课表与会话持久化
================
timetable.json: 老师的课表（周几几点上什么课哪个班）
session.json:   学习通cookie缓存（扫码一次，长期免扫码）

课表格式（timetable.json）:
[
  {
    "weekday": 1-7,           # 1=周一 ... 7=周日
    "start_time": "08:00",    # 上课时间（提醒按此时间前N分钟）
    "course": "人工智能",      # 课程名（须与学习通课程名一致）
    "clazz": "1班",            # 班级名
    "remind_before": 10       # 提前几分钟生成报告
  }
]
"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
TIMETABLE_PATH = os.path.join(BASE, "timetable.json")
SESSION_PATH = os.path.join(BASE, "session.json")

sys.path.insert(0, BASE)
from chaoxing import ChaoxingClient


# ---------------- 课表 ----------------
DEFAULT_TIMETABLE = [
    {"weekday": 3, "start_time": "08:00", "course": "人工智能", "clazz": "1班", "remind_before": 10},
    {"weekday": 3, "start_time": "14:00", "course": "人工智能", "clazz": "2班", "remind_before": 10},
]


def load_timetable():
    if not os.path.exists(TIMETABLE_PATH):
        save_timetable(DEFAULT_TIMETABLE)
        return DEFAULT_TIMETABLE
    with open(TIMETABLE_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_timetable(entries):
    with open(TIMETABLE_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def add_course_slot(weekday, start_time, course, clazz, remind_before=10):
    """添加一个课表条目"""
    tt = load_timetable()
    tt.append({"weekday": int(weekday), "start_time": start_time,
               "course": course, "clazz": clazz, "remind_before": int(remind_before)})
    save_timetable(tt)
    return tt


def remove_course_slot(weekday, start_time, course, clazz):
    tt = load_timetable()
    tt = [t for t in tt if not (t["weekday"] == int(weekday) and t["start_time"] == start_time
                                and t["course"] == course and t["clazz"] == clazz)]
    save_timetable(tt)
    return tt


def next_class_slots(now=None, hours_ahead=48):
    """从现在起N小时内要上的课（含跨天），返回[{slot, fire_at(提醒时刻datetime), class_at(上课时刻)}]"""
    import datetime
    now = now or datetime.datetime.now()
    result = []
    for t in load_timetable():
        # 未来7天里找该weekday
        for d in range(8):
            day = (now + datetime.timedelta(days=d)).date()
            if day.isoweekday() != t["weekday"]:
                continue
            hm = t["start_time"].split(":")
            class_at = datetime.datetime.combine(day, datetime.time(int(hm[0]), int(hm[1])))
            fire_at = class_at - datetime.timedelta(minutes=t["remind_before"])
            if fire_at > now and (class_at - now).total_seconds() < hours_ahead * 3600:
                result.append({"slot": t, "fire_at": fire_at, "class_at": class_at})
    return sorted(result, key=lambda x: x["fire_at"])


# ---------------- 会话持久化 ----------------
def save_session(client):
    """保存学习通cookie到本地"""
    cookies = {c.name: c.value for c in client.s.cookies}
    meta = {"saved_at": time.time(), "cookies": cookies}
    with open(SESSION_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)


def _session_is_valid(client):
    """验证cookie是否仍有效：访问个人空间看重定向"""
    try:
        r = client.s.get("https://i.mooc.chaoxing.com/space/index",
                         timeout=15, allow_redirects=True)
        return r.status_code == 200 and len(r.text) > 5000 and "passport" not in r.url
    except Exception:
        return False


def load_session():
    """加载缓存的会话；有效返回client，失效/不存在返回None"""
    if not os.path.exists(SESSION_PATH):
        return None
    try:
        with open(SESSION_PATH, encoding="utf-8") as f:
            meta = json.load(f)
        client = ChaoxingClient()
        for k, v in meta.get("cookies", {}).items():
            client.s.cookies.set(k, v)
        if _session_is_valid(client):
            return client
    except Exception:
        pass
    return None


def get_client(auto_qr=True):
    """获取可用客户端：优先缓存会话 → 密码登录(调试) → 扫码登录。
    定时任务调用此入口。"""
    c = load_session()
    if c:
        return c, "cached"
    if not auto_qr:
        raise RuntimeError("会话失效且不允许扫码")
    # 扫码登录
    from chaoxing import qr_login_interactive
    client = qr_login_interactive()
    save_session(client)
    return client, "qr"


if __name__ == "__main__":
    print("=== 课表自测 ===")
    tt = load_timetable()
    print(f"课表条目: {len(tt)}")
    for t in tt:
        wd = "一二三四五六日"[t["weekday"] - 1]
        print(f"  周{wd} {t['start_time']} {t['course']} {t['clazz']} (提前{t['remind_before']}分钟)")
    import datetime
    now = datetime.datetime(2026, 12, 11, 0, 20)  # 周五凌晨模拟
    print(f"\n当前模拟时间: {now} (周{'一二三四五六日'[now.isoweekday()-1]})")
    for x in next_class_slots(now, hours_ahead=24 * 7):
        print(f"  下一课: {x['slot']['course']}{x['slot']['clazz']} 上课{x['class_at']} 提醒{x['fire_at']}")
