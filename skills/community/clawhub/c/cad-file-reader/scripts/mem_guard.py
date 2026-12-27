"""内存看门狗（2026-12-20 重写：独立进程，修复 GIL 卡死失效）。

为什么不用 RLIMIT：macOS 13 上实测 setrlimit(RLIMIT_AS/RLIMIT_DATA) 直接报
`ValueError: current limit exceeds maximum limit`，`ulimit -v/-d` 也报
`cannot modify limit: Invalid argument` —— 内核不提供按进程虚拟内存硬上限。

为什么不能只靠进程内线程（2026-10-21 旧版，已证明失效）：
旧版用 daemon 线程 sleep 循环采样 RSS，超限 os.kill 自己。主线程一旦卡进
ezdwg 的 bulk 解码（纯 C 循环、长时间不释放 GIL），看门狗线程永远拿不到
调度，cap 形同虚设。2026-12-18 事故：convert_dwg.py 处理 16.9MB 建筑 PM 图
被卡两天、常驻内存涨到 60GB、耗尽 16GB 物理内存与 40GB 交换空间，而
--cap-mb 2600 完全没有触发 —— 根因就是进程内线程被 GIL 饿死。

现方案：fork 一个**独立进程**做看门狗。它有独立的解释器与 GIL，只读被监控
进程的 RSS、超限直接 SIGKILL 被监控进程，不受其是否卡在 C 扩展影响。
被监控进程正常退出后（ppid 变化），看门狗自行退出，不留孤儿。

三平台读 RSS
------------
- macOS：libproc.dylib 的 proc_pidinfo(PROC_PIDTASKINFO)，无需 psutil / root。
- Linux：/proc/<pid>/status 的 VmRSS。
- 兜底：psutil.Process(pid).memory_info().rss（可选依赖）。
- 三者都读不到 → 降级回进程内线程看门狗 + 协作式超时，不误杀。
"""
from __future__ import annotations

import ctypes
import ctypes.util
import os
import platform
import signal
import sys
import threading
import time
from typing import Optional

try:  # 脚本目录不在 sys.path 时（被当独立引导模块导入）退化为直接写 stderr
    from cad_common import swallow  # noqa: F401
except ImportError:  # pragma: no cover
    def swallow(where, exc):  # type: ignore[misc]
        import sys as _sys
        _sys.stderr.write(f"[降级] {where}：{type(exc).__name__}\n")

GB_SAFE_NOTE = "改走 cad_scan.sh 低内存路径（只解文字/图层/块名）"
DEGRADE_NOTE = ("无法测量当前进程内存（resource 与 psutil 均不可用）"
                "→ 本闸降级为协作式超时，交由 safe_timeout 兜底")


def _resource_peak_mb() -> Optional[float]:
    """POSIX：resource.getrusage 峰值 RSS → MB。失败返回 None。"""
    if platform.system() == "Windows":
        return None
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux 返回 KB；macOS/BSD 返回 bytes。
        divisor = 1024.0 if platform.system() == "Linux" else 1048576.0
        return rss / divisor
    except Exception:
        return None


def _psutil_rss_mb() -> Optional[float]:
    """psutil：Windows 主路径 / POSIX 阻断时的回退路径。失败返回 None。"""
    try:
        import psutil
        return psutil.Process(os.getpid()).memory_info().rss / 1048576.0
    except Exception:
        return None


def current_mb() -> float:
    """当前进程内存用量（MB）。无可用测量手段时返回 0.0。

    POSIX 优先 resource.getrusage；阻断/不适用时退到 psutil。
    """
    if platform.system() != "Windows":
        mb = _resource_peak_mb()
        if mb is not None and mb > 0:
            return mb
    mb = _psutil_rss_mb()
    if mb is not None and mb > 0:
        return mb
    return 0.0


def _terminate_current() -> None:
    """平台适配地终止当前进程（防整机卡死）。"""
    if os.name == "nt":
        # Windows：SIGTERM 也会走 TerminateProcess；万一失效，_exit 兜底。
        try:
            os.kill(os.getpid(), signal.SIGTERM)
        except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
            swallow("_terminate_current", exc)
        os._exit(137)
    os.kill(os.getpid(), signal.SIGKILL)


def _check_and_act(cap_mb, name: str):
    """采样并判断：超限就终止并返回 "killed"，否则返回当前 MB。"""
    mb = current_mb()
    if mb > cap_mb:
        sys.stderr.write(
            "[%s] 峰值内存 %.0fMB 已超上限 %dMB → 主动终止，防整机卡死。%s\n"
            % (name, mb, cap_mb, GB_SAFE_NOTE))
        sys.stderr.flush()
        _terminate_current()
        return "killed"
    return mb


class _ProcTaskInfo(ctypes.Structure):
    """macOS proc_pidinfo(PROC_PIDTASKINFO) 返回结构（96 字节）。"""
    _fields_ = [
        ("pti_virtual_size", ctypes.c_uint64),
        ("pti_resident_size", ctypes.c_uint64),
        ("pti_total_user", ctypes.c_uint64),
        ("pti_total_system", ctypes.c_uint64),
        ("pti_threads_user", ctypes.c_uint64),
        ("pti_threads_system", ctypes.c_uint64),
        ("pti_policy", ctypes.c_int32),
        ("pti_faults", ctypes.c_int32),
        ("pti_pageins", ctypes.c_int32),
        ("pti_cow_faults", ctypes.c_int32),
        ("pti_messages_sent", ctypes.c_int32),
        ("pti_messages_received", ctypes.c_int32),
        ("pti_syscalls_mach", ctypes.c_int32),
        ("pti_syscalls_unix", ctypes.c_int32),
        ("pti_csw", ctypes.c_int32),
        ("pti_threadnum", ctypes.c_int32),
        ("pti_numrunning", ctypes.c_int32),
        ("pti_priority", ctypes.c_int32),
    ]


def external_rss_mb(pid: int) -> float:
    """读**任意进程**当前 RSS（MB），供独立看门狗进程监控父进程用。

    与被监控进程是否释放 GIL 无关：macOS 走 libproc，Linux 走 /proc，
    都不需要目标进程配合。读不到返回 0.0（调用方据此降级，不误杀）。
    """
    system = platform.system()
    if system == "Darwin":
        try:
            libname = ctypes.util.find_library("proc")
            if libname:
                lib = ctypes.CDLL(libname)
                info = _ProcTaskInfo()
                # PROC_PIDTASKINFO = 4
                ret = lib.proc_pidinfo(int(pid), 4, 0,
                                       ctypes.byref(info), ctypes.sizeof(info))
                if ret > 0 and info.pti_resident_size > 0:
                    return info.pti_resident_size / 1048576.0
        except Exception:
            pass
    elif system == "Linux":
        try:
            with open("/proc/%d/status" % int(pid), "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        return float(line.split()[1]) / 1024.0
        except Exception:
            pass
    mb = _psutil_rss_mb_of(int(pid))
    return mb if mb and mb > 0 else 0.0


def _psutil_rss_mb_of(pid: int) -> float:
    try:
        import psutil
        return psutil.Process(pid).memory_info().rss / 1048576.0
    except Exception:
        return 0.0


def _watchdog_loop(target_pid: int, cap_mb: int, name: str, interval: float) -> None:
    """独立看门狗进程主循环：只读 RSS + 超限 SIGKILL，与主流程彻底隔离。"""
    while True:
        # 被监控进程已退出（本进程 ppid 不再是目标）→ 看门狗自行结束，不留孤儿
        if os.getppid() != target_pid:
            os._exit(0)
        mb = external_rss_mb(target_pid)
        if mb > 0 and mb > cap_mb:
            try:
                sys.stderr.write(
                    "[%s] 独立看门狗：被监控进程 %d 常驻内存 %.0fMB 超上限 %dMB"
                    " → 主动 SIGKILL，防整机卡死。%s\n"
                    % (name, target_pid, mb, cap_mb, GB_SAFE_NOTE))
                sys.stderr.flush()
            except Exception as exc:  # noqa: BLE001
                swallow("_watchdog_loop.write", exc)
            try:
                os.kill(target_pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # 目标已退出，正常竞态
            except Exception as exc:  # noqa: BLE001
                swallow("_watchdog_loop.kill", exc)
            os._exit(137)
        time.sleep(interval)


def start_external(cap_mb, name: str = "cad独立内存闸", interval: float = 0.08):
    """启动**独立进程**看门狗。返回子进程 pid（可 join）；不可用返回 None。

    关键：fork 出的子进程有独立 GIL，即便父进程卡在 C 扩展不释放 GIL，
    子进程照样能采样并 SIGKILL 父进程。这是修复 60GB OOM 的核心。
    """
    if not cap_mb or cap_mb <= 0:
        return None
    if platform.system() == "Windows" or not hasattr(os, "fork"):
        return None  # Windows 无 fork：保持旧降级路径（协作式超时）
    target = os.getpid()
    if external_rss_mb(target) <= 0:
        return None  # 三平台都读不到内存，无法外部监控，走降级
    try:
        pid = os.fork()
    except OSError as exc:  # noqa: BLE001
        swallow("start_external.fork", exc)
        return None
    if pid == 0:
        # 子进程：独立看门狗，永不返回
        try:
            _watchdog_loop(target, int(cap_mb), name, interval)
        except BaseException:
            os._exit(0)
    return pid  # 仅父进程走到这里


def start(cap_mb, name: str = "cad内存闸", interval: float = 0.08):
    """启动内存闸：优先独立进程；不可用时降级为进程内线程 + 协作式超时。

    返回值可能是看门狗子进程 pid 或线程对象；调用方只需知道非 None 即已上闸。
    独立进程看门狗即使主流程卡死也有效；降级路径保留旧行为（GIL 卡死时无效，
    但至少在无 fork 环境仍然可用）。
    """
    if not cap_mb or cap_mb <= 0:
        return None
    wpid = start_external(cap_mb, name=name, interval=interval)
    if wpid is not None:
        sys.stderr.write("[%s] 独立进程看门狗已启动 (pid=%d, cap=%dMB)\n"
                         % (name, wpid, int(cap_mb)))
        sys.stderr.flush()
        return wpid

    # 降级：无 fork / 读不到内存 → 进程内 daemon 线程（GIL 卡死时无效，需知悉）
    if current_mb() <= 0:
        sys.stderr.write("[%s] %s\n" % (name, DEGRADE_NOTE))
        sys.stderr.flush()
        return None
    sys.stderr.write("[%s] 警告：独立进程看门狗不可用，降级为进程内线程"
                     "（主流程卡进 C 扩展时不生效）\n" % name)
    sys.stderr.flush()

    def loop():
        while True:
            time.sleep(interval)
            try:
                _check_and_act(cap_mb, name)
            except Exception:
                # 单次采样异常不退出看门狗，下一轮继续。
                continue

    t = threading.Thread(target=loop, daemon=True, name=name)
    t.start()
    return t
