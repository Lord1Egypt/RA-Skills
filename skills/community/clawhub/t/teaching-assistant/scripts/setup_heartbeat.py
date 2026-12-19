# -*- coding: utf-8 -*-
"""
教学心跳安装器（免管理员权限）
================================
把「开机自启 + 每5分钟自检」落到本机：
  python setup_heartbeat.py install     # 生成启动项 + 立即启动守护
  python setup_heartbeat.py start       # 只启动守护（不建启动项）
  python setup_heartbeat.py stop        # 停掉守护
  python setup_heartbeat.py status      # 看守护是否在跑
  python setup_heartbeat.py uninstall   # 删除启动项 + 停止守护

Windows 方案：用户「启动」文件夹放一个 教学心跳.vbs，登录后隐藏拉起 pythonw.exe 跑
heartbeat_daemon.py —— 不需要管理员权限（Windows 计划任务 / schtasks 需要提权，普通账户会被拒）。
macOS / Linux：打印对应的 crontab 行，由用户手动加入。
"""
import os, sys, time, shutil, subprocess, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DAEMON = os.path.join(BASE, "heartbeat_daemon.py")
LOG = os.path.join(BASE, "heartbeat_daemon.log")
PID_PATH = os.path.join(BASE, "heartbeat_daemon.pid")
CONFIG = os.path.join(BASE, "heartbeat_config.json")
EXAMPLE = os.path.join(BASE, "heartbeat_config.example.json")
VBS_NAME = "教学心跳.vbs"


def _startup_dir():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


def _pythonw():
    exe = sys.executable
    cand = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return cand if os.path.exists(cand) else exe


def _pid_alive(pid):
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True,
                                 text=True, errors="ignore").stdout
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def status():
    pid = None
    if os.path.exists(PID_PATH):
        try:
            pid = int(open(PID_PATH, encoding="utf-8").read().strip())
        except Exception:
            pid = None
    alive = bool(pid and _pid_alive(pid))
    print(f"守护进程: {'运行中 pid=' + str(pid) if alive else '未运行'}")
    if os.path.exists(LOG):
        t = datetime.datetime.fromtimestamp(os.path.getmtime(LOG))
        age = (datetime.datetime.now() - t).total_seconds() / 60
        print(f"最近日志: {t:%Y-%m-%d %H:%M:%S}（{age:.0f} 分钟前）")
    sd = _startup_dir()
    vbs = os.path.join(sd, VBS_NAME) if sd else None
    print("开机自启: " + ("已安装 " + vbs if vbs and os.path.exists(vbs) else "未安装"))
    print("发信配置: " + ("已存在" if os.path.exists(CONFIG) else "缺失（复制 heartbeat_config.example.json 并填写）"))
    return alive


def make_vbs():
    sd = _startup_dir()
    if not sd:
        print("非 Windows 或找不到启动文件夹，请手动加 crontab:")
        print(f"  */5 * * * * \"{sys.executable}\" \"{DAEMON}\" >> \"{LOG}\" 2>&1")
        return None
    os.makedirs(sd, exist_ok=True)
    vbs = os.path.join(sd, VBS_NAME)
    content = (
        'Set ws = CreateObject("WScript.Shell")\r\n'
        f'ws.Run """{_pythonw()}"" ""{DAEMON}""", 0, False\r\n'
    )
    with open(vbs, "w", encoding="gbk", errors="ignore") as f:  # 启动文件夹中文名需 ANSI/GBK
        f.write(content)
    print("已写入启动项:", vbs)
    return vbs


def start(quiet=False):
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        try:
            flags |= 0x08000000         # CREATE_NO_WINDOW
        except Exception:
            pass
        subprocess.Popen([_pythonw(), DAEMON], creationflags=flags, close_fds=True,
                         cwd=BASE, stdout=None, stderr=None, stdin=None)
    else:
        subprocess.Popen([sys.executable, DAEMON], start_new_session=True, cwd=BASE,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.5)
    if not quiet:
        status()


def stop():
    if os.path.exists(PID_PATH):
        try:
            pid = int(open(PID_PATH, encoding="utf-8").read().strip())
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
            else:
                os.kill(pid, 15)
            print("已停止守护 pid=" + str(pid))
        except Exception as e:
            print("停止失败:", e)
        try:
            os.remove(PID_PATH)
        except Exception:
            pass
    else:
        print("没有 pid 文件，守护可能未运行")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "install":
        if not os.path.exists(CONFIG):
            shutil.copy(EXAMPLE, CONFIG)
            print("已生成 heartbeat_config.json，请先填写 smtp_user / smtp_password / mail_to")
        make_vbs()
        stop() if os.path.exists(PID_PATH) else None
        start()
    elif cmd == "start":
        start()
    elif cmd == "stop":
        stop()
    elif cmd == "uninstall":
        sd = _startup_dir()
        vbs = os.path.join(sd, VBS_NAME) if sd else None
        if vbs and os.path.exists(vbs):
            os.remove(vbs)
            print("已删除启动项:", vbs)
        stop()
    else:
        status()


if __name__ == "__main__":
    main()
