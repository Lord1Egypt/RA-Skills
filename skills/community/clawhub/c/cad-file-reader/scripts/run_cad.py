#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Python 统一入口：run_cad.py <子命令> [参数...]（替代 run_cad.sh 自举与分发）。

跨平台设计
----------
- macOS / Linux：保持既有 run_cad.sh 的行为——优先使用本机构建运行时
  （~/.cache/codex-runtimes/*/dependencies/python/bin/python3），
  其次 PATH 上的 python3；找到更优解释器时自动 ``os.execv`` 到它。
- Windows：上述 cache 路径不存在时回退 PATH 的 ``py``/``python3``，
  由 pyboot 定位解释器并配置 PYTHONPATH。
- 内部调用 pyboot（自举/PYTHONPATH）、platform_paths（平台化后端发现）、
  safe_timeout（可选命令级超时）、mem_guard（内存看门狗）。
"""
from __future__ import annotations

import contextlib
import io
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"

_GLOBAL_FLAGS = {"--concise", "--full", "--with-evidence"}
_USAGE = (
    "用法: run_cad.py <cad_scan|read_cad|cad_interpret|...> [参数...]\n"
    "      run_cad.py --list           列出全部子命令\n"
    "通用输出选项（所有子命令生效）：--concise / --full / --with-evidence\n"
)


def _prefer_runtime_python() -> str | None:
    """返回比当前解释器更优先的可执行 Python（无则 None）。

    既有的 run_cad.sh 先扫 ~/.cache/codex-runtimes 再回退 PATH；
    这里保持一致，跨平台：Windows 上没有该 cache 目录则直接走 PATH。
    """
    import pyboot

    candidates: list[str] = []
    # 当前/PATH 解释器优先：vendor 里的 numpy 等原生包按当前解释器 ABI 编译，
    # 切到别的运行时（如 codex python 3.12）会因 C 扩展不兼容炸掉 ezdxf→块展开。
    # codex 运行时仅作回退（当前解释器缺依赖时才有意义）。
    found = pyboot.find_python()
    if found:
        candidates.append(found)
    cache = Path.home() / ".cache" / "codex-runtimes"
    if cache.is_dir():
        candidates.extend(
            str(p) for p in sorted(cache.glob("*/dependencies/python/bin/python3"))
        )

    chosen: str | None = None
    for cand in candidates:
        if cand and Path(cand).is_file() and os.access(cand, os.X_OK):
            chosen = cand
            break

    # 只返回“第一个可用的最优解释器”；与当前相同则不切换，
    # 避免在两个解释器之间来回 execv（死循环）。
    if chosen and os.path.normcase(os.path.realpath(chosen)) != os.path.normcase(os.path.realpath(sys.executable)):
        return chosen
    return None


def _auto_install_vendor() -> bool:
    """缺 vendor 时调 ensure_runtime 补齐，判定逻辑不在这里重写。

    轻量包不带 vendor/（40 MB+，且 ezdwg 的原生扩展按平台编译），
    所以首次运行必须能自己装——这是 SkillHub 版可用的前提。
    返回 True 只表示脚本退出码为 0，调用方仍需再 bootstrap 一次确认。
    """
    if os.name == "nt":
        runner = SCRIPTS_DIR / "ensure_runtime.cmd"
        argv: list[str] | str = f'cmd /c ""{runner}" --quiet"'
    else:
        runner = SCRIPTS_DIR / "ensure_runtime.sh"
        argv = ["bash", str(runner), "--quiet"]
    if not runner.is_file():
        return False
    print(
        "[run_cad] 未检测到 vendor（首次运行需联网），正在自动补齐…",
        file=sys.stderr,
    )
    try:
        done = subprocess.run(argv, timeout=900)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"[run_cad] 自动补齐 vendor 失败：{exc}", file=sys.stderr)
        return False
    return done.returncode == 0


# 纯 Python 分发包（无 .sh/.cmd，如 SkillHub 轻量包）里，这些是库/内部模块，不是识图子命令。
_NON_COMMAND_MODULES = {
    "run_cad", "pyboot", "mem_guard", "cad_common", "safe_timeout", "platform_paths",
    "i18n", "cad_contract", "cad_export", "cad_scan_cache", "cad_pdf_geometry",
    "cad_statesync_core", "_demo_preview", "lint_cross_platform", "cad_release_scrub",
    "cad_preflight",  # 无 CLI 入口，由 run_preflight.sh 调用
}


def list_subcommands() -> list[str]:
    """子命令集合。

    **命令名 = 启动器文件名**，这是唯一可靠的判据：
    - 每个 `.sh` / `.cmd` 就是一条命令入口，文件名即用户敲的名字；
    - `run_cad.py <名字>` 分发时找 `scripts/<名字>.py`，三者一致。

    早期版本改为解析启动器里的 `exec` 行，结果漏了 26 个命令——凡是
    「直接执行同名 .py」而不是「转发 run_cad.py <子命令>」的启动器（demo、doctor、
    self_test、cad_validate、qto_* 等）全都列不出来。文件名不需要解析，也不会漏。

    没有 `.sh`/`.cmd` 的纯 Python 包（SkillHub 轻量包）退回扫 `.py`，排除库模块。
    三个来源取并集，因为都各有缺口：只扫 .sh/.cmd 会漏「只提供 .py」的入口
    （drawing_relation / project_aggregate / rebar_grade 这类），只扫 .py 会漏
    「只有 .sh 的转发器」。
    """
    found = {p.stem for p in SCRIPTS_DIR.glob("*.sh")}
    found |= {p.stem for p in SCRIPTS_DIR.glob("*.cmd")}
    found |= {p.stem for p in SCRIPTS_DIR.glob("*.py")}
    # 黑名单对所有来源生效：run_cad 自己、cad_preflight 这类即使有同名 .sh 也不是子命令。
    found -= _NON_COMMAND_MODULES
    return sorted(found)


def _print_usage() -> None:
    sys.stderr.write(_USAGE)


def main(argv: list[str] | None = None) -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    args = list(sys.argv[1:] if argv is None else argv)

    # 自动切到更优解释器后再真正分发（先处理 --list，避免无谓换解释器）。
    # Windows 不做 execv：① Windows 的 os.execv 不走 POSIX 的“替换当前进程”，
    # 而是启动子进程后返回，父进程会继续往下分发一遍（同一命令跑两次）；
    # ② .py 在 Windows 上不是可执行文件，直接 execv 会失败。
    # 换成“当前解释器直接跑”即可，pyboot.bootstrap 仍会补齐 PYTHONPATH/vendor。
    if os.name == "posix":
        if not args or args[0] not in ("--list", "-h", "--help"):
            better = _prefer_runtime_python()
            if better:
                os.execv(better, [better, str(Path(__file__).resolve())] + args)

    if not args:
        _print_usage()
        return 1

    if args[0] in ("-h", "--help"):
        sys.stdout.write(_USAGE)
        return 0

    if args[0] == "--list":
        for name in list_subcommands():
            print(name)
        return 0

    if args[0].startswith("-") and args[0] not in _GLOBAL_FLAGS:
        _print_usage()
        return 2

    # ---- 全局输出深度：--concise/--full/--with-evidence 翻译为环境变量 ----
    forward: list[str] = []
    for a in args:
        if a == "--concise":
            os.environ["CAD_CONCISE"] = "1"
        elif a in ("--full", "--with-evidence"):
            os.environ["CAD_CONCISE"] = "0"
        else:
            forward.append(a)
    os.environ.setdefault("CAD_CONCISE", "0")
    os.environ.setdefault("CAD_MEM_LIMIT_MB", "4096")

    if not forward:
        _print_usage()
        return 1

    sub = forward[0]
    payload = forward[1:]
    script = SCRIPTS_DIR / f"{sub}.py"
    if not script.is_file():
        sys.stderr.write(
            f"❌ 未知子命令：{sub}\n\n可用子命令（--list）：\n"
            + "\n".join(list_subcommands())
            + "\n"
        )
        return 2

    # ---- 自举 + 看门狗 + 平台化依赖，全部内部启用 ----
    import pyboot

    # 缺 vendor 时自动补齐（CAD_AUTO_SETUP=0 关闭）。
    # 放在这里而不是各启动器里，是因为薄转发 .sh/.cmd 全都经过 run_cad.py：
    # 一处生效 = 63 个命令全部生效，也不会出现“某条命令忘了加自举”。
    # guidance 先收进缓冲：自动补齐成功就没必要让人读一遍“怎么修”；
    # 自动补齐失败或主动关闭时才原样打出来。
    _guidance = io.StringIO()
    try:
        with contextlib.redirect_stderr(_guidance):
            _boot = pyboot.bootstrap(require_vendor=True)  # vendor 缺失时 exit 3
    except SystemExit:
        if os.environ.get("CAD_AUTO_SETUP", "1") == "0" or not _auto_install_vendor():
            sys.stderr.write(_guidance.getvalue())
            raise
        _boot = pyboot.bootstrap(require_vendor=True)

    import mem_guard
    import platform_paths
    import safe_timeout

    try:
        cap_mb = int(os.environ.get("CAD_MEM_LIMIT_MB", "4096"))
    except ValueError:
        cap_mb = 4096
    mem_guard.start(cap_mb)

    # platform_paths：平台规范化 + 本机 $HOME/.codex 根，供后续平台化子命令参考。
    _ = (platform_paths.normalize_platform(), platform_paths.home_codex())

    real_script = str(script)
    old_argv = sys.argv[:]
    sys.argv = [real_script] + payload
    try:
        timeout = os.environ.get("CAD_CMD_TIMEOUT_SECONDS")
        if timeout:
            try:
                secs = float(timeout)
            except ValueError:
                secs = 0.0
            if secs and secs > 0:
                with safe_timeout.deadline(secs):
                    runpy.run_path(real_script, run_name="__main__")
                return 0
        runpy.run_path(real_script, run_name="__main__")
    finally:
        sys.argv = old_argv
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
