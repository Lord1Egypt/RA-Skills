#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WorkBuddy 客户端启动 + 登录态验证助手

解决的真实问题：
  积分脚本（buddy_station.py）的通道 A 依赖 atRestSecretKey 解密登录态。
  当客户端装在非标准目录、或进程名不是预期的 WorkBuddy.exe 时，脚本的
  CDP 自动发现会失败，报「无法取得任何可用凭据（通道 A/B/C 均不可用）」。
  本脚本自动发现/启动客户端，并把绝对路径通过 WORKBUDDY_CLIENT_PATH
  传给积分脚本，让 CDP 通道能取到密钥并落盘，然后验证登录态是否真实可用。

用法：
  python ensure_login.py                    # 发现/启动客户端 + 验证登录态（只读）
  python ensure_login.py --wait 180         # 等待登录态就绪的最长秒数（默认 120）
  python ensure_login.py --persist-env      # 把客户端路径写入用户级环境变量（永久修复）
  python ensure_login.py --then-checkin     # 验证通过后执行签到+旅行闭环（写操作）
  python ensure_login.py --no-start         # 只验证，不启动客户端
  python ensure_login.py --json             # 机器可读输出

安全边界：
  - 不读取、不打印、不修改任何 token / 凭据明文；
  - 默认只做只读验证（--probe + 只读状态查询），不触发签到或旅行写请求；
  - 仅 --then-checkin 显式开启时才调用积分脚本的写接口；
  - 仅 --persist-env 显式开启时才修改用户环境变量。

退出码：0=登录态有效；1=登录态不可用/需人工登录；2=脚本自身错误。
"""

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STATION = os.path.join(HERE, "buddy_station.py")
PY = sys.executable

# 积分脚本状态查询只读参数（不签到、不旅行、不通知、不推送）
VERIFY_ARGS = ["--json", "--no-toast", "--no-push"]


def _run(args, env=None, timeout=240):
    """调用积分脚本，返回 (returncode, stdout, stderr)。"""
    cmd = [PY, STATION] + list(args)
    try:
        p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=timeout)
        return (p.returncode,
                p.stdout.decode("utf-8", "replace").strip(),
                p.stderr.decode("utf-8", "replace").strip())
    except subprocess.TimeoutExpired:
        return (124, "", "调用积分脚本超时（%s 秒）" % timeout)
    except Exception as e:
        return (2, "", "调用积分脚本失败：%s" % e)


def _env_with_client(exe):
    """把客户端绝对路径注入子进程环境，供积分脚本 CDP 发现使用。"""
    env = os.environ.copy()
    if exe:
        env["WORKBUDDY_CLIENT_PATH"] = exe
    return env


def _powershell(command, timeout=20):
    """Windows 下执行只读 PowerShell 命令，返回 stdout 行列表。"""
    if sys.platform != "win32":
        return []
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive",
                            "-Command", command], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=timeout)
        return [ln.strip() for ln in
                p.stdout.decode("utf-8", "replace").splitlines() if ln.strip()]
    except Exception:
        return []


def _running_client_paths():
    """从运行中的进程反查客户端可执行文件路径（最可靠）。"""
    cmd = ("Get-Process | Where-Object { $_.ProcessName -like '*WorkBuddy*' } "
           "| ForEach-Object { $_.Path } | Where-Object { $_ } | Sort-Object -Unique")
    paths = _powershell(cmd)
    return [p for p in paths if os.path.isfile(p)]


def _is_client_exe(path):
    name = os.path.basename(path).lower()
    return name.startswith("workbuddy") and name.endswith(".exe")


def _version_key(path):
    """用版本号给候选排序，确保选中最新版。"""
    text = os.path.basename(os.path.dirname(path)) + " " + os.path.basename(path)
    return tuple(int(n) for n in re.findall(r"\d+", text))


def _glob_candidates():
    """扫描常见安装位置（含自定义盘符与非标准进程名 WorkBuddy-app.exe）。"""
    found = []
    patterns = []

    if sys.platform == "win32":
        system_drive = os.environ.get("SystemDrive", "C:")
        drives = [system_drive] + ["%s:" % c for c in "CDEFGHIJKLMNOPQRSTUVWXYZ"]
        for drv in dict.fromkeys(drives):
            base = drv + os.sep
            patterns += [
                os.path.join(base, "Program Files", "workbuddy", "versions",
                             "*", "WorkBuddy*.exe"),
                os.path.join(base, "Program Files (x86)", "workbuddy", "versions",
                             "*", "WorkBuddy*.exe"),
            ]
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            patterns += [
                os.path.join(local, "Programs", "WorkBuddy", "WorkBuddy*.exe"),
                os.path.join(local, "Programs", "WorkBuddy", "versions", "*",
                             "WorkBuddy*.exe"),
                os.path.join(local, "Programs", "workbuddy", "versions", "*",
                             "WorkBuddy*.exe"),
            ]
        pf = os.environ.get("ProgramFiles", "")
        if pf:
            patterns.append(os.path.join(pf, "workbuddy", "versions", "*",
                                         "WorkBuddy*.exe"))
    elif sys.platform == "darwin":
        patterns += [
            "/Applications/WorkBuddy.app/Contents/MacOS/WorkBuddy",
            os.path.expanduser("~/Applications/WorkBuddy.app/Contents/MacOS/WorkBuddy"),
        ]
    else:
        patterns += [
            os.path.expanduser("~/.local/bin/workbuddy"),
            "/usr/bin/workbuddy",
        ]

    for pat in patterns:
        for hit in glob.glob(pat):
            if os.path.isfile(hit) and (_is_client_exe(hit) or sys.platform != "win32"):
                found.append(os.path.abspath(hit))
    return found


def discover_client():
    """发现客户端：优先运行中进程，其次扫描安装目录，返回 (exe, source)。"""
    running = _running_client_paths()
    if running:
        return sorted(running, key=_version_key)[-1], "运行中进程"

    candidates = _glob_candidates()
    if candidates:
        return sorted(candidates, key=_version_key)[-1], "安装目录"

    # 用户可能已指定路径，尊重之
    override = os.environ.get("WORKBUDDY_CLIENT_PATH", "").strip().strip('"')
    if override and os.path.isfile(override):
        return os.path.abspath(override), "环境变量"
    return None, None


def start_client(exe):
    """启动客户端 GUI（仅当用户要求且未运行时调用）。"""
    if not exe:
        return False, "未找到客户端可执行文件"
    flags = 0
    if sys.platform == "win32":
        flags = (getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                 | getattr(subprocess, "DETACHED_PROCESS", 0))
    try:
        subprocess.Popen([exe], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags, close_fds=True)
        return True, "已启动客户端"
    except Exception as e:
        return False, "启动客户端失败：%s" % e


def probe(env):
    """只读探测三通道，返回 (usable, detail_dict)。"""
    rc, out, err = _run(["--probe"], env=env, timeout=240)
    if rc != 0 or not out:
        return False, {"error": err or "探测无输出"}
    try:
        data = json.loads(out)
    except Exception:
        return False, {"error": "探测输出不是合法 JSON"}
    channels = data.get("channels") or {}
    rec = data.get("recommendation")
    return rec in ("channel_local", "channel_web", "channel_rt"), {
        "channels": channels,
        "recommendation": rec,
    }


def verify_token(env):
    """只读查询积分状态，确认令牌真能取数（不是仅仅能解密）。"""
    rc, out, err = _run(VERIFY_ARGS, env=env, timeout=240)
    if rc != 0 or not out:
        return False, {"error": err or "只读查询无输出"}
    try:
        data = json.loads(out)
    except Exception:
        return False, {"error": "查询输出不是合法 JSON"}
    balance = data.get("total_credits")
    if balance is None:
        return False, {"error": "查询未返回积分余额，令牌可能无效"}
    return True, {
        "balance": balance,
        "streak_days": data.get("streak_days"),
        "today_checked_in": data.get("today_checked_in"),
    }


def persist_env(exe):
    """把客户端路径写入用户级环境变量（永久，需显式 --persist-env）。"""
    if sys.platform != "win32":
        return False, "仅 Windows 支持写入用户环境变量"
    if not exe:
        return False, "无客户端路径可写入"
    cmd = ('[Environment]::SetEnvironmentVariable('
           '"WORKBUDDY_CLIENT_PATH", "%s", "User"); '
           '[Environment]::GetEnvironmentVariable('
           '"WORKBUDDY_CLIENT_PATH", "User")' % exe.replace('"', '`"'))
    lines = _powershell(cmd)
    ok = bool(lines and lines[0].lower() == exe.lower())
    return ok, "已写入用户环境变量 WORKBUDDY_CLIENT_PATH" if ok else "写入后校验未通过"


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 客户端启动与登录态验证")
    ap.add_argument("--wait", type=int, default=120,
                    help="等待登录态就绪的最长秒数（默认 120）")
    ap.add_argument("--no-start", action="store_true",
                    help="只验证，不启动客户端")
    ap.add_argument("--persist-env", action="store_true",
                    help="把客户端路径写入用户级环境变量（永久修复）")
    ap.add_argument("--then-checkin", action="store_true",
                    help="验证通过后执行签到+旅行闭环（写操作）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    args = ap.parse_args()

    result = {"status": "unknown", "client": None, "client_source": None,
              "client_started": False, "channel": None,
              "login_ok": False, "token_ok": False, "details": {}}

    exe, source = discover_client()
    result["client"] = exe
    result["client_source"] = source

    if not args.json:
        print("客户端发现：%s（来源：%s）" % (exe or "未找到", source or "-"))

    if not exe and not args.no_start:
        result.update(status="error",
                      details={"error": "未发现客户端，无法自动启动；请确认安装位置"})
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json
              else "错误：未发现客户端，请确认安装位置。")
        return 2

    # 客户端未运行时按需启动
    if not args.no_start and not _running_client_paths():
        ok, msg = start_client(exe)
        result["client_started"] = ok
        if not args.json:
            print(msg)
        if not ok:
            result.update(status="error", details={"error": msg})
            return 2

    env = _env_with_client(exe)
    deadline = time.time() + max(0, args.wait)
    login_ok, detail = False, {}
    while True:
        login_ok, detail = probe(env)
        if login_ok:
            break
        if time.time() >= deadline:
            break
        if not args.json:
            print("登录态尚未就绪，等待重试...")
        time.sleep(5)

    result["login_ok"] = login_ok
    result["channel"] = detail.get("recommendation")
    result["details"]["channels"] = detail.get("channels")
    if not login_ok:
        result["status"] = "need_login"
        result["details"].update(detail.get("error") or
                                 {"hint": "请在客户端中重新登录，或检查网络后重试"})
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("登录态不可用：请在 WorkBuddy 客户端中确认已登录。")
            for name, state in (detail.get("channels") or {}).items():
                print("  - %s: %s" % (name, state))
        return 1

    if not args.json:
        print("登录态可用：通道 %s" % result["channel"])

    token_ok, vdata = verify_token(env)
    result["token_ok"] = token_ok
    result["details"]["verify"] = vdata
    if not token_ok:
        result["status"] = "token_invalid"
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("令牌无法读取数据：%s" % vdata.get("error"))
        return 1

    result["status"] = "ok"
    if not args.json:
        print("只读验证通过：积分余额 %s，连续登录 %s 天，今日已记录 %s" % (
            vdata.get("balance"), vdata.get("streak_days"),
            "是" if vdata.get("today_checked_in") else "否"))

    if args.persist_env:
        ok, msg = persist_env(exe)
        result["details"]["persist_env"] = {"ok": ok, "msg": msg}
        if not args.json:
            print(msg)

    if args.then_checkin:
        if not args.json:
            print("验证通过，执行签到 + 派猫猫旅行闭环：")
        rc, out, err = _run(["checkin", "--travel-auto"], env=env, timeout=300)
        result["details"]["checkin"] = {"returncode": rc}
        if out:
            print(out)
        if err:
            sys.stderr.write(err + "\n")
        result["status"] = "ok" if rc == 0 else "checkin_failed"

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
