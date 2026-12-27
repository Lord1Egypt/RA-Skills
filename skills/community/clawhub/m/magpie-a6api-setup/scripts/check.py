# -*- coding: utf-8 -*-
"""环境体检：Python 版本、Magpie 是否安装、本地网关端口、服务商连通性、Key 环境变量。

用法：
    python scripts/check.py
    python scripts/check.py --base-url https://a6api.cc/v1 --port 3425
"""
import argparse
import os
import platform
import shutil
import socket
import sys

from net_util import HttpError, http_get

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


MISSING = 0


def line(ok, msg):
    global MISSING
    if not ok:
        MISSING += 1
    print(("[OK]   " if ok else "[缺]   ") + msg)


def find_magpie():
    names = ["magpie.exe", "magpie"] if os.name == "nt" else ["magpie"]
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    candidates = []
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        candidates += [
            os.path.join(local, "Programs", "magpie", "magpie.exe"),
            os.path.join(os.environ.get("PROGRAMFILES", ""), "magpie", "magpie.exe"),
            os.path.join(os.environ.get("PROGRAMFILES(X86)", ""), "magpie", "magpie.exe"),
        ]
    else:
        candidates += ["/usr/local/bin/magpie", "/opt/homebrew/bin/magpie", os.path.expanduser("~/.local/bin/magpie")]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def port_open(port, host="127.0.0.1", timeout=2):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser(description="magpie-a6api-setup 环境体检")
    ap.add_argument("--base-url", default="https://a6api.cc/v1", help="服务商 OpenAI 兼容地址（带 /v1）")
    ap.add_argument("--port", type=int, default=3425, help="本机 Magpie 网关端口")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    print("==== 1. 运行环境 ====")
    line(sys.version_info >= (3, 8), "Python %s（需要 3.8 以上）" % platform.python_version())
    print("       系统：%s %s" % (platform.system(), platform.release()))

    print("\n==== 2. Magpie 是否装了 ====")
    exe = find_magpie()
    if exe:
        line(True, "找到 Magpie：%s" % exe)
    else:
        line(False, "没找到 magpie 命令，去官网 https://usemagpie.ai 下载安装后再跑本脚本")

    print("\n==== 3. 本地网关端口 %d ====" % args.port)
    if port_open(args.port):
        line(True, "端口 %d 已在监听" % args.port)
        try:
            status, _, _ = http_get("http://127.0.0.1:%d/v1/models" % args.port, timeout=10, retries=0)
            line(status == 200, "网关 /v1/models 返回 %s" % status)
        except HttpError as exc:
            line(False, "端口已开但网关 /v1/models 调不通：%s" % exc.message)
    else:
        line(False, "端口 %d 没监听 → Magpie 没启动，或网关没开" % args.port)

    print("\n==== 4. 服务商连通性 ====")
    try:
        status, _, _ = http_get(base + "/models", timeout=15, retries=1)
        line(status == 200, "服务商 %s 可访问（HTTP %s）" % (base, status))
    except HttpError as exc:
        if exc.status in (401, 403):
            line(True, "服务商可访问（返回 %d，说明地址对、只是没带 Key）" % exc.status)
        elif exc.status == 0:
            line(False, "连不上 %s：%s（检查网络/代理，或用环境变量 MAGPIE_SKILL_UA 换请求头）" % (base, exc.message))
        else:
            line(False, "服务商返回 HTTP %d：%s" % (exc.status, exc.message))

    print("\n==== 5. Key 是否已放进环境变量 ====")
    key = os.environ.get("A6API_KEY", "")
    if key:
        line(True, "A6API_KEY 已设置（长度 %d，已打码不回显）" % len(key))
    else:
        line(False, "没设置 A6API_KEY，下一步 verify.py 需要它：$env:A6API_KEY = 'sk-你的Key'")

    print("\n体检结束。上面有 [缺] 就先补那一条，再跑 verify.py。")
    return 1 if MISSING else 0


if __name__ == "__main__":
    sys.exit(main())
