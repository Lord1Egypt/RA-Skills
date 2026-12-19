# -*- coding: utf-8 -*-
"""
教学心跳守护（独立于 WorkBuddy，随系统登录自启）
==================================================================
每 5 分钟跑一次，做四件事：
  1. 自检自愈：系统时间是否离谱、各「课前报告」定时任务的 next_run_at
     是否被推到远期或与课表不符 → 按课表重算并修回
  2. 环境检查：requests 是否可用、学习通会话是否真实有效（load_session）
  3. 兜底出报告：按课表判断「此刻处于某节课的出报告窗口内、且该班今天
     还没出过报告」→ 调 run_report.py 生成，并写 sent 标记（幂等）
  4. 发邮件：报告 / 告警通过 QQ 邮箱 SMTP 送出（凭据在 heartbeat_config.json）

用法:
  python heartbeat.py              # 完整心跳（自检+兜底+发信）
  python heartbeat.py --check      # 只自检自愈，不出报告不发信
  python heartbeat.py --dry        # 干跑：只打印将做什么，不改数据库不发信
  python heartbeat.py --selftest   # 发一封测试邮件，验证发信配置
  python heartbeat.py --config X   # 指定配置文件（默认同目录 heartbeat_config.json）

可移植性（从零复现的关键）：
  - 课表只从 timetable.json 读（唯一真源），不在代码里写死班级/时间；
  - 自动化 ID 不写死：按「课前报告 + 课程名 + 班级名」在 workbuddy.db 里自动匹配，
    也可在配置里用 "task_ids": {"课程|班级": "uuid"} 显式覆盖；
  - db_path 默认 ~/.workbuddy/workbuddy.db，可在配置里改。
"""
import sys, os, json, time, datetime, subprocess, smtplib, sqlite3, hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

CONFIG_PATH = os.path.join(BASE, "heartbeat_config.json")
LOG_PATH = os.path.join(BASE, "heartbeat.log")
STATE_DIR = os.path.join(BASE, "heartbeat_state")
REPORT_DIR = os.path.join(BASE, "reports")
TIMETABLE_PATH = os.path.join(BASE, "timetable.json")
os.makedirs(STATE_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

PYTHON = sys.executable
RUN_REPORT = os.path.join(BASE, "run_report.py")

DEFAULT_DB = os.path.join(os.path.expanduser("~"), ".workbuddy", "workbuddy.db")
DEFAULT_TOLERANCE_H = 3      # 下次运行时间与课表期望相差超过 3 小时视为异常
WINDOW_BEFORE_MIN = 75       # 上课前 75 分钟内允许兜底出报告
WINDOW_AFTER_MIN = 20        # 上课后 20 分钟内仍可补出


def log(msg):
    line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_config(path=None):
    p = path or CONFIG_PATH
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception as e:
        log(f"读取配置失败: {e}")
        return {}


def db_path_of(cfg):
    return (cfg or {}).get("db_path") or DEFAULT_DB


# ---------------- 课表（唯一真源） ----------------
def load_slots():
    """读 timetable.json，返回 [(weekday0, hh, mm, course, clazz, remind_before)]。"""
    if not os.path.exists(TIMETABLE_PATH):
        return []
    try:
        with open(TIMETABLE_PATH, encoding="utf-8") as f:
            tt = json.load(f)
    except Exception as e:
        log(f"读取课表失败: {e}")
        return []
    out = []
    for t in tt:
        try:
            wd = int(t["weekday"]) - 1          # 课表 1-7 → Python 0-6
            hh, mm = [int(x) for x in str(t["start_time"]).split(":")[:2]]
            out.append((wd, hh, mm, t["course"], t["clazz"], int(t.get("remind_before", 10))))
        except Exception:
            continue
    return out


def fire_time(hh, mm, remind_before):
    """上课时刻 - 提前分钟 = 自动化应触发的时刻（跨零点回绕）。"""
    total = hh * 60 + mm - remind_before
    total %= 24 * 60
    return total // 60, total % 60


def next_occurrence(now, wd, hh, mm):
    for i in range(8):
        d = (now + datetime.timedelta(days=i)).date()
        if d.weekday() != wd:
            continue
        cand = datetime.datetime(d.year, d.month, d.day, hh, mm)
        if cand > now:
            return cand
    return None


# ---------------- 1. 自检自愈 ----------------
def discover_tasks(con, slots, cfg):
    """按名称在 workbuddy.db 里匹配「课前报告」自动化，返回 {id: (wd,hh,mm,course,clazz)}。"""
    tasks, missing = {}, []
    explicit = (cfg or {}).get("task_ids") or {}
    rows = []
    try:
        rows = con.execute(
            "SELECT id, name FROM automations WHERE status='ACTIVE' AND name LIKE '%课前报告%'"
        ).fetchall()
    except Exception as e:
        log(f"查询自动化表失败: {e}")
    for wd, hh, mm, course, clazz, rb in slots:
        fh, fm = fire_time(hh, mm, rb)
        # 同一班级一周可能有多次课（如计网AI2601 周一+周三），必须带上「周几」才能一一对应
        wd_cn = "一二三四五六日"[wd]
        key = f"{course}|{clazz}|{wd + 1}"
        if key in explicit:
            tasks[explicit[key]] = (wd, fh, fm, course, clazz)
            continue
        hit = None
        for r in rows:
            name = r[1] or ""
            if r[0] in tasks:
                continue
            if course in name and clazz in name and ("周" + wd_cn) in name:
                hit = r[0]
                break
        if hit:
            tasks[hit] = (wd, fh, fm, course, clazz)
        else:
            missing.append((course, clazz))
    return tasks, missing


def self_heal(cfg, dry=False):
    """返回 (修复条目列表, 告警列表)。修复条目: (aid, course, clazz, newdt, reason)"""
    fixes, warns = [], []
    now = datetime.datetime.now()

    if now.year < 2026 or now.year > 2030:
        warns.append(f"系统时间异常: {now:%Y-%m-%d %H:%M}，请校准系统时钟")

    slots = load_slots()
    if not slots:
        warns.append(f"课表为空或缺失: {TIMETABLE_PATH}，无法自检排期")
        return fixes, warns

    db = db_path_of(cfg)
    if not os.path.exists(db):
        warns.append(f"找不到自动化数据库: {db}，无法自检排期")
        return fixes, warns

    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    tasks, missing = discover_tasks(con, slots, cfg)
    for course, clazz in missing:
        warns.append(f"未找到课前自动化: {course} {clazz}（请先在 WorkBuddy 创建该课的定时任务）")

    for aid, (wd, hh, mm, course, clazz) in tasks.items():
        row = con.execute("SELECT next_run_at, status FROM automations WHERE id=?", (aid,)).fetchone()
        if not row:
            warns.append(f"任务不存在: {course}{clazz} ({aid})")
            continue
        if row["status"] != "ACTIVE":
            warns.append(f"任务未激活: {course}{clazz} status={row['status']}")
            continue
        ts = row["next_run_at"]
        expected = next_occurrence(now, wd, hh, mm)
        if expected is None:
            continue
        if ts is None:
            fixes.append((aid, course, clazz, expected, "next_run_at 为空"))
            continue
        nxt = datetime.datetime.fromtimestamp(ts / 1000)
        drift_h = abs((nxt - expected).total_seconds()) / 3600.0
        if drift_h > DEFAULT_TOLERANCE_H:
            fixes.append((aid, course, clazz, expected,
                          f"排期异常 {nxt:%Y-%m-%d %H:%M}（期望 {expected:%Y-%m-%d %H:%M}）"))
    con.close()
    return fixes, warns


def apply_fixes(cfg, fixes, warns, dry=False):
    msgs = []
    db = db_path_of(cfg)
    if fixes and os.path.exists(db):
        con = sqlite3.connect(db)
        for aid, course, clazz, newdt, reason in fixes:
            if newdt is None:
                continue
            ts = int(newdt.timestamp() * 1000)
            if not dry:
                con.execute("UPDATE automations SET next_run_at=? WHERE id=?", (ts, aid))
                con.execute("UPDATE automation_runtime_state SET last_run_at=NULL, running=0 WHERE automation_id=?", (aid,))
            line = f"{course}{clazz}: {reason} → 重置为 {newdt:%Y-%m-%d %H:%M}" + ("（干跑未落库）" if dry else "")
            log(("DRY " if dry else "FIX ") + line); msgs.append("🔧 " + line)
        if not dry:
            con.commit()
        con.close()
    for w in warns:
        log("WARN " + w); msgs.append("⚠️ " + w)
    return msgs


# ---------------- 2. 环境检查 ----------------
def check_env():
    warns = []
    try:
        import requests  # noqa
    except Exception:
        warns.append("Python 缺 requests 模块")
    session_path = os.path.join(BASE, "session.json")
    if not os.path.exists(session_path):
        warns.append("学习通会话文件不存在，需扫码登录")
        return warns
    # 真实验证会话是否可用（不凭缓存时长猜测，否则会每轮误报）
    try:
        from schedule import load_session
        if load_session() is None:
            warns.append("学习通会话已失效，需运行 python run_report.py --qr 重新扫码登录")
    except Exception as e:
        warns.append(f"学习通会话检查失败: {e}")
    return warns


def alert_flag(msg):
    """同一条告警当天只发一次邮件，避免每 5 分钟轰炸"""
    h = hashlib.md5(msg.encode("utf-8")).hexdigest()[:10]
    d = datetime.date.today().strftime("%Y%m%d")
    return os.path.join(STATE_DIR, f"alert_{h}_{d}.flag")


# ---------------- 3. 兜底出报告 ----------------
def sent_flag(course, clazz):
    d = datetime.date.today().strftime("%Y%m%d")
    safe = f"{course}_{clazz}".replace("/", "_")
    return os.path.join(STATE_DIR, f"sent_{safe}_{d}.flag")


def due_slot():
    """此刻是否处于某节课的兜底窗口内，返回 (course, clazz, class_at) 或 None。"""
    now = datetime.datetime.now()
    for wd, hh, mm, course, clazz, _rb in load_slots():
        if now.weekday() != wd:
            continue
        class_at = datetime.datetime(now.year, now.month, now.day, hh, mm)
        delta = (class_at - now).total_seconds() / 60  # 距上课还有多少分钟
        if -WINDOW_AFTER_MIN <= delta <= WINDOW_BEFORE_MIN:
            return course, clazz, class_at
    return None


def fallback_report(course, clazz, dry=False):
    flag = sent_flag(course, clazz)
    if os.path.exists(flag):
        log(f"今日已出过报告，跳过: {course}{clazz}")
        return None, None
    if dry:
        log(f"DRY 将出报告: {course}{clazz}")
        return "(dry-run report)", "干跑：未实际生成报告"
    log(f"兜底出报告: {course}{clazz}")
    try:
        # Windows 子进程管道默认 GBK，报告里的 emoji 会触发 UnicodeEncodeError，强制 UTF-8
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        r = subprocess.run([PYTHON, RUN_REPORT, course, clazz],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=300, env=env)
        out = (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        out = f"调用 run_report.py 失败: {e}"
    if "报告已保存" in out:
        with open(flag, "w", encoding="utf-8") as f:
            f.write(datetime.datetime.now().isoformat())
        log(f"报告生成成功: {course}{clazz}")
    else:
        out_short = out[-800:]
        log(f"报告生成可能失败: {course}{clazz} :: {out_short[:200]}")
    return out, out


# ---------------- 4. 发邮件 ----------------
def send_mail(subject, body, cfg, dry=False):
    cfg = cfg or {}
    user = cfg.get("smtp_user") or ""
    if not user or "你的" in str(user) or not cfg.get("smtp_password"):
        log("未配置发信邮箱，跳过邮件")
        return False, "未配置发信邮箱"
    if dry:
        log(f"DRY 将发邮件: {subject}")
        return True, "干跑未发信"
    host = cfg.get("smtp_host", "smtp.qq.com")
    port = int(cfg.get("smtp_port", 465))
    ssl = bool(cfg.get("smtp_ssl", True))
    pwd = cfg["smtp_password"]
    to = cfg.get("mail_to") or [user]
    try:
        msg = MIMEMultipart()
        msg["From"] = user
        msg["To"] = ", ".join(to)
        msg["Subject"] = Header(subject, "utf-8")
        msg.attach(MIMEText(body, "plain", "utf-8"))
        if ssl:
            s = smtplib.SMTP_SSL(host, port, timeout=30)
        else:
            s = smtplib.SMTP(host, port, timeout=30)
            s.starttls()
        s.login(user, pwd)
        s.sendmail(user, to, msg.as_string())
        s.quit()
        log(f"邮件已发送: {subject}")
        return True, "ok"
    except Exception as e:
        log(f"邮件发送失败: {e}")
        return False, str(e)


# ---------------- 主流程 ----------------
def main(argv=None):
    args = list(argv if argv is not None else sys.argv[1:])
    dry = "--dry" in args
    check_only = "--check" in args
    selftest = "--selftest" in args
    cfg_path = args[args.index("--config") + 1] if "--config" in args else None
    cfg = load_config(cfg_path)

    if selftest:
        ok, msg = send_mail("【教学心跳】发信配置测试", "如果你收到这封邮件，说明心跳发信通道已打通。", cfg, dry=False)
        print("发信测试:", "成功" if ok else f"失败 - {msg}")
        return

    log("=== 心跳开始" + ("（干跑）" if dry else "") + " ===")

    fixes, warns = self_heal(cfg, dry=dry)
    warns += check_env()
    msgs = apply_fixes(cfg, fixes, warns, dry=dry)

    # 告警去重：同一条告警当天只发一次
    fresh_warns = [w for w in warns if not os.path.exists(alert_flag(w))]
    need_mail = bool(fixes or fresh_warns)
    subject = "【教学心跳】"
    if need_mail:
        subject += "发现并修复问题" if fixes else "告警"
    else:
        subject += "一切正常"
    body_lines = [f"心跳时间: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}"]
    if msgs:
        body_lines.append("\n".join(msgs))
    else:
        body_lines.append(f"{len(load_slots())} 个上课时段排期正常，系统时间正常，环境正常。")

    if check_only:
        log("只自检模式，跳过出报告")
        if need_mail:
            ok, _ = send_mail(subject, "\n".join(body_lines), cfg, dry=dry)
            if ok and not dry:
                for w in fresh_warns:
                    open(alert_flag(w), "w", encoding="utf-8").close()
        return

    slot = due_slot()
    if slot:
        course, clazz, class_at = slot
        out, full = fallback_report(course, clazz, dry=dry)
        if out:
            subject = f"【课前学情报告】{course} {clazz} {datetime.date.today():%m-%d}"
            body_lines.append(f"\n{'='*40}\n{course} {clazz} 课前学情报告（上课 {class_at:%H:%M}）\n{'='*40}\n")
            body_lines.append(full if full and len(full) < 12000 else (full or "")[:12000])
            need_mail = True
    else:
        log("当前不在任何课的兜底窗口内")

    if need_mail:
        ok, _ = send_mail(subject, "\n".join(body_lines), cfg, dry=dry)
        if ok and not dry:
            for w in fresh_warns:
                open(alert_flag(w), "w", encoding="utf-8").close()
    log("=== 心跳结束 ===")


if __name__ == "__main__":
    main()
