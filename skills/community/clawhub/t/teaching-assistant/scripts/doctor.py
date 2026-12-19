# -*- coding: utf-8 -*-
"""
环境自检（从零复现的第一道关）
================================
  python doctor.py            # 检查依赖 / 会话 / 课表 / 自动化 / 心跳配置
  python doctor.py --offline  # 跳过需要联网的会话与 AI 中转探测

每项输出 PASS / WARN / FAIL，最后给出汇总与下一步建议。
FAIL>0 时退出码为 1。换机复现、升级环境后先跑它。
"""
import os, sys, shutil, json, importlib, datetime, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OFFLINE = "--offline" in sys.argv

results = []


def add(level, name, detail):
    results.append((level, name, detail))
    print(f"[{level:4}] {name:<16} {detail}")


def check_python():
    v = sys.version_info
    if v >= (3, 9):
        add("PASS", "Python", f"{v.major}.{v.minor}.{v.micro} ({sys.executable})")
    else:
        add("FAIL", "Python", f"{v.major}.{v.minor} 太旧，需要 3.9+")


def _other_pythons():
    """本机其它可能的解释器（WorkBuddy 默认环境 / anaconda）。

    本机常见分工：版本号 python 只有 requests（心跳/文本报告用它），
    同一套 WorkBuddy 的 envs/default 才有 matplotlib（PDF 流水线用它）。
    这里帮用户把"去哪个解释器跑"直接指出来。
    """
    cands = []
    exe_dir = os.path.dirname(sys.executable)
    cands.append(os.path.join(os.path.dirname(os.path.dirname(exe_dir)), "envs", "default", "Scripts", "python.exe"))
    cands.append("G:/anaconda3/python.exe")
    cands.append(shutil.which("python"))
    out = []
    for c in cands:
        if c and os.path.abspath(c) != os.path.abspath(sys.executable) and os.path.exists(c):
            out.append(c)
    return out


def _has_module(py, mod):
    try:
        r = subprocess.run([py, "-c", f"import {mod}"], capture_output=True, timeout=15)
        return r.returncode == 0
    except Exception:
        return False


def check_modules():
    core = {"requests": "学习通取数", "matplotlib": "PDF 图表", "numpy": "图表数值"}
    optional = {"Crypto": "仅密码登录需要（扫码登录不需要）", "segno": "学生端二维码", "playwright": "学生端真浏览器验收"}
    alts = _other_pythons()
    for m, why in core.items():
        try:
            importlib.import_module(m)
            add("PASS", "模块 " + m, why)
        except Exception:
            alt = next((p for p in alts if _has_module(p, m)), None)
            if alt:
                add("WARN", "模块 " + m, f"当前解释器缺；{why}请改用已装好的解释器运行: {alt}")
            else:
                add("FAIL", "模块 " + m, f"缺失 — {why}；pip install {m}")
    for m, why in optional.items():
        try:
            importlib.import_module(m)
            add("PASS", "模块 " + m, why)
        except Exception:
            add("WARN", "模块 " + m, f"缺失 — {why}（可选）")


def check_tex():
    hit = shutil.which("xelatex")
    if not hit:
        for d in ("C:/texlive/2024/bin/windows", "C:/texlive/2023/bin/windows",
                  "C:/Program Files/MiKTeX/miktex/bin/x64"):
            p = os.path.join(d, "xelatex.exe")
            if os.path.exists(p):
                hit = p
                break
    if hit:
        add("PASS", "xelatex", hit)
    else:
        add("FAIL", "xelatex", "未找到 — 需安装 TeX Live/MiKTeX（ctex 宏包）")
    fonts = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
             "/System/Library/Fonts/PingFang.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
    fp = next((f for f in fonts if os.path.exists(f)), None)
    add("PASS" if fp else "WARN", "中文字体", fp or "未找到候选字体，图表中文可能变方块")


def check_session():
    p = os.path.join(BASE, "session.json")
    if not os.path.exists(p):
        add("FAIL", "学习通会话", "session.json 不存在 — 运行 python run_report.py --qr 扫码")
        return
    age = (datetime.datetime.now().timestamp() - os.path.getmtime(p)) / 3600
    if OFFLINE:
        add("WARN", "学习通会话", f"缓存 {age:.0f} 小时（离线模式未验证有效性）")
        return
    try:
        from schedule import load_session
        cx = load_session()
        add("PASS" if cx else "FAIL", "学习通会话",
            f"有效（缓存 {age:.0f} 小时）" if cx else "已失效 — 运行 python run_report.py --qr 重新扫码")
    except Exception as e:
        add("FAIL", "学习通会话", f"校验异常: {e}")


def check_timetable():
    p = os.path.join(BASE, "timetable.json")
    if not os.path.exists(p):
        add("FAIL", "课表", "timetable.json 不存在")
        return
    try:
        tt = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        add("FAIL", "课表", f"解析失败: {e}")
        return
    if not tt:
        add("WARN", "课表", "0 条 —— 用 tools.py timetable --add 添加")
        return
    names = sorted({f"{t['course']}·{t['clazz']}" for t in tt})
    add("PASS", "课表", f"{len(tt)} 个时段 / {len(names)} 个班级: " + "、".join(names))


def check_automations():
    db = os.path.join(os.path.expanduser("~"), ".workbuddy", "workbuddy.db")
    if not os.path.exists(db):
        add("WARN", "定时任务", "找不到 workbuddy.db（未在 WorkBuddy 里建过自动化）")
        return
    try:
        import sqlite3
        con = sqlite3.connect(db)
        rows = con.execute("SELECT name, next_run_at FROM automations WHERE status='ACTIVE' AND name LIKE '%课前报告%'").fetchall()
        con.close()
    except Exception as e:
        add("WARN", "定时任务", f"查询失败: {e}")
        return
    now = datetime.datetime.now()
    bad = []
    for name, ts in rows:
        if ts is None:
            bad.append(name)
            continue
        nxt = datetime.datetime.fromtimestamp(ts / 1000)
        if abs((nxt - now).days) > 30:
            bad.append(name)
    if rows:
        add("WARN" if bad else "PASS", "定时任务", f"课前报告自动化 {len(rows)} 个" + (f"，{len(bad)} 个排期异常（跑 heartbeat.py --check 自愈）" if bad else "，排期正常"))
    else:
        add("WARN", "定时任务", "还没有「课前报告」自动化（见 bootstrap.md 第 6 步）")


def check_ai():
    if OFFLINE:
        return
    try:
        import requests
        r = requests.get("http://127.0.0.1:8018/health", timeout=3)
        add("PASS" if r.status_code == 200 else "WARN", "AI 中转", f"127.0.0.1:8018 状态 {r.status_code}")
    except Exception:
        add("WARN", "AI 中转", "127.0.0.1:8018 不可用 — 讲稿/AI归纳会降级为规则版")


def check_heartbeat():
    cfg = os.path.join(BASE, "heartbeat_config.json")
    if os.path.exists(cfg):
        try:
            c = json.load(open(cfg, encoding="utf-8"))
            if "你的" in str(c.get("smtp_user", "")):
                add("WARN", "心跳发信", "heartbeat_config.json 还是模板，未填真实邮箱")
            else:
                add("PASS", "心跳发信", f"已配置 {c.get('smtp_user')} → {c.get('mail_to')}")
        except Exception as e:
            add("WARN", "心跳发信", f"配置解析失败: {e}")
    else:
        add("WARN", "心跳发信", "未配置（复制 heartbeat_config.example.json 为 heartbeat_config.json 并填写）")
    pidf = os.path.join(BASE, "heartbeat_daemon.pid")
    pid = None
    if os.path.exists(pidf):
        try:
            pid = int(open(pidf, encoding="utf-8").read().strip())
        except Exception:
            pass
    add("PASS" if pid else "WARN", "心跳守护",
        f"pid 文件存在 ({pid})" if pid else "未检测到守护（python setup_heartbeat.py install）")


def check_student_app():
    """在线刷题应用的从零复现物料是否齐全（模板/配置/建表/灌库/注入器）。"""
    app = os.path.join(BASE, "student_app")
    need = {
        "index.template.html": "前端单文件模板（SDK 已内联）",
        "app_config.example.json": "云配置模板",
        "make_app.py": "占位符注入器",
        "cloud_schema.sql": "云数据库结构+RLS",
        "seed_students.py": "档案灌库脚本",
        "refresh_student_data.py": "数据刷新（治数据旧）",
    }
    missing = [f for f in need if not os.path.exists(os.path.join(app, f))]
    if missing:
        add("FAIL", "刷题应用物料", "缺：" + ", ".join(missing))
        return
    tpl = open(os.path.join(app, "index.template.html"), encoding="utf-8").read()
    ph = ["__BANK_JSON__", "__ENDPOINT__", "__OAUTH_RELAY__", "__PUBLISHABLE_KEY__"]
    if all(p in tpl for p in ph) and "var WorkBuddyCloud=" in tpl:
        add("PASS", "刷题应用物料", "模板/配置/建表/灌库/注入器齐全，占位符与内联 SDK 完整")
    else:
        add("WARN", "刷题应用物料", "文件在，但模板占位符或内联 SDK 有缺失，检查 index.template.html")


def check_freshness():
    """数据新鲜度：调用 fresh_check 扫描 PDF/学生端产物是否过期。"""
    fc = os.path.join(BASE, "fresh_check.py")
    if not os.path.exists(fc):
        add("WARN", "数据新鲜度", "缺 fresh_check.py，无法自检数据是否旧")
        return
    try:
        r = subprocess.run([sys.executable, fc, "--json"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
        items = json.loads((r.stdout or "[]").strip() or "[]")
        stale = [x for x in items if x.get("level") == "STALE"]
        if not items:
            add("PASS", "数据新鲜度", "未发现 PDF/学生端产物（文本报告本就实时抓）")
        elif stale:
            names = ", ".join(x["target"].split("/")[-1] for x in stale[:4])
            add("WARN", "数据新鲜度", f"{len(stale)} 项已过期（{names}）；跑 fresh_check.py 看刷新命令")
        else:
            add("PASS", "数据新鲜度", f"{len(items)} 项产物均在新鲜阈值内")
    except Exception as e:
        add("WARN", "数据新鲜度", f"自检异常: {e}")


def main():
    print("=== 教学助手环境自检 ===\n")
    check_python()
    check_modules()
    check_tex()
    check_session()
    check_timetable()
    check_automations()
    check_ai()
    check_heartbeat()
    check_student_app()
    if not OFFLINE:
        check_freshness()
    fails = sum(1 for r in results if r[0] == "FAIL")
    warns = sum(1 for r in results if r[0] == "WARN")
    print(f"\n汇总: PASS {len(results) - fails - warns} | WARN {warns} | FAIL {fails}")
    if fails:
        print("存在 FAIL 项，先按上面提示补齐再继续。")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
