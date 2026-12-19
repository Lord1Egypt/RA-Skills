# -*- coding: utf-8 -*-
"""
教学心跳常驻守护
================
循环每 5 分钟调用一次 heartbeat.py 的完整心跳逻辑。
由「启动文件夹里的 vbs」隐藏拉起，随用户登录自启，不依赖 WorkBuddy app，不需要管理员权限
（setup_heartbeat.py install 会自动生成启动项并立即启动本进程）。

守护进程只做调度循环；所有自检/自愈/出报告/发信逻辑都在 heartbeat.py 里。
崩溃会被记录并自动继续（每轮独立 try，单轮异常不影响下一轮）。
"""
import sys, os, time, datetime, traceback

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import heartbeat

INTERVAL_SEC = 5 * 60  # 每5分钟一轮
DAEMON_LOG = os.path.join(BASE, "heartbeat_daemon.log")
PID_PATH = os.path.join(BASE, "heartbeat_daemon.pid")


def dlog(msg):
    line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    try:
        with open(DAEMON_LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def main():
    dlog("=== 教学心跳守护启动 (pid=%d) ===" % os.getpid())
    try:
        with open(PID_PATH, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except Exception:
        pass
    while True:
        try:
            heartbeat.main([])   # 空参数 = 完整心跳；异常不影响下一轮
        except Exception:
            dlog("心跳轮次异常:\n" + traceback.format_exc())
        time.sleep(INTERVAL_SEC)


if __name__ == "__main__":
    main()
