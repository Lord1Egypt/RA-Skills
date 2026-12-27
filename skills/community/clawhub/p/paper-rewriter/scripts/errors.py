# -*- coding: utf-8 -*-
"""errors — CLI 错误出口（v5.58.0 自 hxt_core 拆出，拆分二期配套）。

CliError（带处置提示的 CLI 错误）与 fail（打印+抛出）正本；hxt_core 与
io_layer/docx_layer 共同 import 同一对象——api 契约零变化（hxt_core.CliError
是同一类对象）。
"""
import sys


class CliError(Exception):
    """CLI 用户错误（v2.5.0 集中异常层）：msg 主信息 + hint 处置建议。

    各 CLI 把「错误 + 怎么办」分两行用中文说清（面向非技术用户），
    由 cli_entry 统一输出并 exit 2。程序内部逻辑 bug 不用此类
    （让它带 traceback 冒出来，宁可吵不可吞）。"""

    def __init__(self, msg, hint=""):
        super().__init__(msg)
        self.hint = hint


def fail(msg, hint=""):
    """抛 CliError 的快捷方式：fail("输入为空", hint="请传入 .txt/.md/.docx 文件")"""
    raise CliError(msg, hint)


# ---------------------------------------------------------------------------
# 批量断点续传（v3.7.0，stability 处方——反馈缺口「缺少断点续传」）：
# --batch 每处理完一个文件就把该文件的结果原子落进 <目录>/.pr_batch_state.json，
# 中断（Ctrl+C/断电/超时）后用 --resume 重跑：已完成且文件未变的直接复用，
# 失败与变更过的自动重跑。detect/pipeline 两个 CLI 共用本节实现；
# 状态文件写失败只降级提示、绝不拖主流程（辅助产物纪律）。
# ---------------------------------------------------------------------------
BATCH_STATE_NAME = ".pr_batch_state.json"
