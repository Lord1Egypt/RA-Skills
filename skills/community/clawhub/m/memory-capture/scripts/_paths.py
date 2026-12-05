#!/usr/bin/env python3
"""memory-capture · 统一路径配置（env 单一来源，缺错即失败）。

契约（安装时由 agent 一次性写入 env）：
  MEMORY_CAPTURE_WORKSPACE    工作区根绝对路径
  MEMORY_CAPTURE_MEMORY_DIR   agent 实际加载的 memory 目录绝对路径

硬约束：
  1. 脚本不按 __file__ 推断工作区，不写默认值兜底；
  2. 所有路径由上面两个 env 根 + 固定相对片段拼出；
  3. env 缺失 / 非绝对路径 / 越界 / 与 agent 实际加载目录不一致 -> 直接失败并提示；
  4. 脚本绝不"修正"路径——错了让安装 agent 修 env，不静默改写。

写入安全边界：所有可写文件都落在 MEMORY_DIR 内。
"""
import os
import sys


class ConfigError(Exception):
    pass


def _required_abs(name):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        raise ConfigError(
            "[memory-capture] 缺少必需环境变量 %s。\n"
            "  请在安装配置时由 agent 一次性写入绝对路径；脚本不会自行推断或补默认值。" % name
        )
    value = raw.strip()
    if not os.path.isabs(value):
        raise ConfigError(
            "[memory-capture] %s 必须是绝对路径，收到 %r。\n"
            "  gateway 拉起 hook 进程时 cwd 不确定，相对路径不可用。" % (name, value)
        )
    return os.path.normpath(value)


def _ensure_under(path, root, label):
    """写入边界：path 必须在 root 内；越界直接失败，不回退。"""
    if path != root and not path.startswith(root + os.sep):
        raise ConfigError(
            "[memory-capture] %s=%r 越出 memory 边界 %r。\n"
            "  脚本不会自动改写路径，请修正安装配置中的 env。" % (label, path, root)
        )
    return path


class Paths:
    """所有路径从 env 根 + 固定相对片段拼出；不做任何推断/修正。"""

    def __init__(self):
        self.workspace = _required_abs("MEMORY_CAPTURE_WORKSPACE")
        self.memory_dir = _required_abs("MEMORY_CAPTURE_MEMORY_DIR")

        # PicoClaw 原生按 <WS>/memory 加载 MEMORY.md + 最近 3 天每日笔记。
        # 安装配置若给了别的路径，笔记写进去也不会被 agent 自动加载 -> 记忆无效，直接失败。
        expected = os.path.normpath(os.path.join(self.workspace, "memory"))
        if self.memory_dir != expected:
            raise ConfigError(
                "[memory-capture] MEMORY_CAPTURE_MEMORY_DIR=%r 与 agent 实际加载目录 %r 不一致。\n"
                "  每日笔记必须落在 agent 会自动注入 system prompt 的 memory 目录，否则收集的记忆无效。\n"
                "  请让安装 agent 用同一个工作区根配置这两个变量，脚本不会替你改写。" % (self.memory_dir, expected)
            )

        self.sessions_dir = os.path.join(self.workspace, "sessions")
        self.inbox_dir = os.path.join(self.memory_dir, "inbox")
        self.inbox = os.path.join(self.inbox_dir, "turns.jsonl")
        self.evidence_dir = os.path.join(self.inbox_dir, "evidence")
        self.candidates = os.path.join(self.inbox_dir, "candidates.json")
        self.decisions = os.path.join(self.inbox_dir, "decisions.json")
        self.seen_file = os.path.join(self.inbox_dir, ".daily_seen")
        self.memory_file = os.path.join(self.memory_dir, "MEMORY.md")

        # 写入安全边界自检：所有可写目标都在 MEMORY_DIR 内。
        for label, p in (
            ("inbox", self.inbox),
            ("evidence_dir", self.evidence_dir),
            ("candidates", self.candidates),
            ("decisions", self.decisions),
            ("seen_file", self.seen_file),
        ):
            _ensure_under(p, self.memory_dir, label)

    def note_path(self, date_d):
        """每日笔记：<MEMORY_DIR>/YYYYMM/YYYYMMDD.md（PicoClaw 原生加载窗口）。"""
        sub = os.path.join(self.memory_dir, date_d.strftime("%Y%m"))
        note = os.path.join(sub, date_d.strftime("%Y%m%d") + ".md")
        return _ensure_under(note, self.memory_dir, "daily_note")


def load_or_exit():
    """加载配置；失败则 stderr 打印明确提示并以非 0 退出，绝不回退。"""
    try:
        return Paths()
    except ConfigError as e:
        sys.stderr.write(str(e) + "\n")
        sys.stderr.flush()
        raise SystemExit(2)
