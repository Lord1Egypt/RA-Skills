# -*- coding: utf-8 -*-
"""sas_silent.py — SAS 静默启动器（Windows GUI 子系统 sas.exe 专用）。

背景（实测 2026-12-12）：
  sas.exe 是 GUI 子系统程序（PE subsystem=2），`-batch -nosplash` 仍会弹出
  "Batch SAS - xxx.sas" 窗口并抢前台。
  * 裸 subprocess.run                -> 抢前台（实测 20 次采样命中）
  * CREATE_NO_WINDOW (0x08000000)    -> 对 GUI 程序无效，反而更糟（22 次）
  * STARTUPINFO + STARTF_USESHOWWINDOW + SW_HIDE -> 零弹窗，日志逐字节一致
  与 PowerShell 侧 scripts/invoke_hidden.ps1 的 WindowStyle=Hidden 等价。

用法（Python 侧单一静默入口，agent/POC 一律走这里）：
    from sas_silent import run_sas_silent
    r = run_sas_silent([SAS, "-batch", "-nosplash", "-sysin", prog, "-log", log])

CLI 用法：
    python sas_silent.py <sas.exe 路径> <sas 程序> [额外 SAS 参数...]

注意：本 helper 只负责"不弹窗"，不负责授权闸门；执行第三方二进制的
授权仍由调用方（statsoft-sas.ps1 的 STATSOFT_AUTO_WRITE 闸门等）负责。
"""
import os
import subprocess
import sys


def hidden_kwargs():
    """返回让子进程不弹窗的 subprocess 关键字参数（仅 Windows 生效）。"""
    if os.name != "nt":
        return {}
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0  # SW_HIDE
    return {"startupinfo": si}


def run_sas_silent(args, **kwargs):
    """静默启动 SAS；参数语义与 subprocess.run 完全一致。

    显式传入的 startupinfo 优先，不被覆盖。
    """
    kw = dict(kwargs)
    for k, v in hidden_kwargs().items():
        kw.setdefault(k, v)
    return subprocess.run(args, **kw)


def main(argv):
    if len(argv) < 3:
        print("用法: python sas_silent.py <sas.exe> <prog.sas> [SAS 参数...]", file=sys.stderr)
        return 2
    exe, prog = argv[1], argv[2]
    extra = argv[3:]
    args = [exe, "-batch", "-nosplash", "-sysin", prog] + extra
    r = run_sas_silent(args)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
