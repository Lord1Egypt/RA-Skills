"""
LocalLLMBridge 单元测试：用 mock Python 子进程验证修复后的关键行为。

这些测试【不依赖】真实 openvino-genai / 真实模型权重 —— 用一个写死的 mock 脚本
替代 Popen 的 server_script，专门验证通信协议层面的修复：
  - READY 超时真生效（Queue.get 真超时，不再被 readline 阻塞卡死）
  - stderr 线程在 READY 之前就启动（验证子进程 stderr 不会写满管道死锁）
  - 协议 desync 时快速判定（连续非 JSON 行超阈值立即回收）
  - context_window 真截断（CJK/ASCII 估算 + 头尾裁剪）
  - device fallback chain（AUTO → [GPU, CPU]；显式 CPU 只走 CPU）
"""
from __future__ import annotations

import json
import os
import sys
import textwrap
import time
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server.services.local_llm_bridge import (
    DESYNC_MAX_BAD_LINES,
    LocalLLMBridge,
)


# ----------------------------------------------------------------------
# Mock 子进程脚本生成（写到临时目录）
# ----------------------------------------------------------------------
@pytest.fixture
def mock_python(tmp_path):
    """创建一个 mock python.exe —— 实际就是当前 pytest 解释器，方便跨平台。"""
    return sys.executable


def _write_mock_server(tmp_path: Path, body: str) -> str:
    """写一个 mock server 脚本，body 是模块级 Python 代码（缩进由调用方负责）。"""
    script = tmp_path / "mock_server.py"
    # 不对 body 做任何 indent / dedent —— 直接当模块顶层代码写。
    script.write_text(
        "import json, os, sys, time\n"
        "for _s in (sys.stdout, sys.stderr):\n"
        "    if hasattr(_s, 'reconfigure'):\n"
        "        _s.reconfigure(encoding='utf-8')\n"
        + body,
        encoding="utf-8",
    )
    return str(script)


# ----------------------------------------------------------------------
# 1) 真超时：READY 不输出时 start_timeout 必须真触发（不被 readline 阻塞）
# ----------------------------------------------------------------------
def test_start_timeout_is_real(tmp_path, mock_python):
    """修复 #1：旧版用阻塞 readline()，子进程静默时 start_timeout 失效。
    现在 Queue.get(timeout=...) 必须按秒级别返回 False。
    """
    body = """
    # 故意不输出 READY，直接 sleep 比 start_timeout 久
    time.sleep(30)
    """
    script = _write_mock_server(tmp_path, body)
    bridge = LocalLLMBridge(
        python_exe=mock_python,
        server_script=script,
        model_dir=str(tmp_path),
        device="CPU",
        start_timeout=3,
        gen_timeout=3,
    )
    t0 = time.time()
    ok = bridge.ensure_started()
    elapsed = time.time() - t0
    assert ok is False, "静默子进程必须判定为启动失败"
    assert 2.5 <= elapsed <= 6.0, "start_timeout 应在 ~3s 真触发，实测 %.1fs" % elapsed
    assert "timeout" in bridge.last_error.lower() or "desync" in bridge.last_error.lower()
    bridge.stop()


# ----------------------------------------------------------------------
# 2) stderr 线程立即启动：READY 前 stderr 必须被消费（不写满管道死锁）
# ----------------------------------------------------------------------
def test_stderr_pump_starts_before_ready(tmp_path, mock_python):
    """修复 #3：stderr 线程在 READY 之前就启动，否则 GPU 编译期 stderr 会写满管道。

    用一个会往 stderr 写大量数据的子进程验证：
    - 父进程不卡死（说明 stderr 被消费）
    - stderr_tail() 能取到最后写入的内容
    """
    body = """
    # READY 之前向 stderr 写 200 行（模拟 GPU 编译进度），每次 flush
    for i in range(200):
        sys.stderr.write("compile-progress %d\\n" % i)
        sys.stderr.flush()
    sys.stdout.write("READY\\n")
    sys.stdout.flush()
    # 然后正常应答一次请求
    for raw in sys.stdin:
        req = json.loads(raw)
        sys.stdout.write(json.dumps({"ok": True, "text": "ok"}) + "\\n")
        sys.stdout.flush()
    """
    script = _write_mock_server(tmp_path, body)
    bridge = LocalLLMBridge(
        python_exe=mock_python,
        server_script=script,
        model_dir=str(tmp_path),
        device="CPU",
        start_timeout=15,
        gen_timeout=10,
    )
    ok = bridge.ensure_started()
    assert ok is True, "ensure_started 必须成功；stderr_tail=%s" % bridge.stderr_tail(3)

    # 关键断言：stderr 已被消费（不是空，说明 pump 线程立即启动了）
    tail = bridge.stderr_tail(5)
    assert "compile-progress" in tail, \
        "stderr pump 没启动就不会收到 READY 前的日志；tail=%r" % tail

    out = bridge.generate(user="hi", system=None, max_new_tokens=8)
    assert out == "ok"
    bridge.stop()


# ----------------------------------------------------------------------
# 3) 协议 desync：stdout 混入非 JSON 行时快速判定并回收
# ----------------------------------------------------------------------
def test_protocol_desync_detected(tmp_path, mock_python):
    """修复 #5：旧版 json.loads 失败时 continue 无限循环卡死 gen_timeout。
    现在连续 DESYNC_MAX_BAD_LINES 行非 JSON 立即判定 desync 并回收。
    """
    body = """
    sys.stdout.write("READY\\n")
    sys.stdout.flush()
    for raw in sys.stdin:
        # 故意输出 DESYNC_MAX_BAD_LINES+5 行非 JSON 日志
        for _ in range(DESYNC_MAX_BAD_LINES + 5):
            sys.stdout.write("[noise] this is not json\\n")
            sys.stdout.flush()
        # 然后才输出正常响应（但已被 desync 拦截，bridge 应已回收）
        sys.stdout.write(json.dumps({"ok": True, "text": "too late"}) + "\\n")
        sys.stdout.flush()
    """
    script = _write_mock_server(tmp_path, body)
    bridge = LocalLLMBridge(
        python_exe=mock_python,
        server_script=script,
        model_dir=str(tmp_path),
        device="CPU",
        start_timeout=10,
        gen_timeout=10,
    )
    assert bridge.ensure_started() is True

    t0 = time.time()
    out = bridge.generate(user="hi", max_new_tokens=8)
    elapsed = time.time() - t0

    assert out == "", "desync 后应立即返回空字符串而非继续等响应"
    assert elapsed < 5.0, "desync 应在数秒内判定；实测 %.1fs" % elapsed
    assert "desync" in bridge.last_error.lower(), \
        "last_error 应提示 desync，实际=%r" % bridge.last_error
    bridge.stop()


# ----------------------------------------------------------------------
# 4) context_window 截断：长 prompt 真按 token 预算裁剪
# ----------------------------------------------------------------------
def test_context_window_truncation():
    """修复 #9：context_window=4096 时，长 user 真被裁剪到合理长度。"""
    bridge = LocalLLMBridge(
        python_exe="dummy",
        server_script="dummy",
        model_dir="dummy",
        device="CPU",
        context_window=4096,
        start_timeout=999,
        gen_timeout=999,
    )
    long_user = "这是一段测试。" * 5000  # ~5000 个 CJK 字 → 估算 5000 tokens
    truncated_user, _ = bridge._fit_to_context(long_user, None, reserve_for_output=512)
    assert len(truncated_user) < len(long_user), "必须被截断"
    assert "[truncated" in truncated_user, "应包含截断标记"
    # 预算 = 4096 - 512 - 64 = 3520 tokens；按 2 char/token 保守估算 ≤ 7040 字符
    assert len(truncated_user) < 8000, "截断后应明显小于原始；实测 %d" % len(truncated_user)


def test_context_window_no_truncate_when_small():
    """短 prompt 不应被错误截断。"""
    bridge = LocalLLMBridge(
        python_exe="dummy", server_script="dummy", model_dir="dummy",
        device="CPU", context_window=4096,
        start_timeout=999, gen_timeout=999,
    )
    short = "短问题"
    out, _ = bridge._fit_to_context(short, None, reserve_for_output=512)
    assert out == short


# ----------------------------------------------------------------------
# 5) device fallback chain：AUTO 展开；显式 CPU 不升级
# ----------------------------------------------------------------------
def test_explicit_cpu_only_downgrades_not_upgrades():
    """修复 #11：用户显式 device=CPU 时，桥接只能尝试 CPU，绝不升到 GPU。"""
    bridge = LocalLLMBridge(
        python_exe="dummy", server_script="dummy", model_dir="dummy",
        device="CPU",
        candidate_devices=("GPU", "NPU", "CPU", "AUTO"),
        start_timeout=999, gen_timeout=999,
    )
    assert "CPU" in bridge.candidates
    # GPU/NPU/AUTO 都是"比 CPU 高"的加速能力，应被剔除
    for d in bridge.candidates:
        assert d not in {"GPU", "NPU", "AUTO"}, \
            "显式 CPU 不应含升级候选；实际=%s" % (bridge.candidates,)


def test_auto_expands_to_gpu_then_cpu():
    """AUTO 应展开为 (GPU, CPU) 候选链。"""
    bridge = LocalLLMBridge(
        python_exe="dummy", server_script="dummy", model_dir="dummy",
        device="AUTO",
        candidate_devices=("GPU", "CPU"),
        start_timeout=999, gen_timeout=999,
    )
    assert list(bridge.candidates) == ["GPU", "CPU"]


# ----------------------------------------------------------------------
# 6) 估算函数
# ----------------------------------------------------------------------
def test_estimate_tokens_cjk_vs_ascii():
    b = LocalLLMBridge(
        python_exe="x", server_script="x", model_dir="x", device="CPU",
        start_timeout=1, gen_timeout=1,
    )
    # 100 个 CJK 字 ≈ 100 tokens
    cjk = "中" * 100
    assert 90 <= b._estimate_tokens(cjk) <= 110
    # 350 个 ASCII ≈ 100 tokens（按 3.5 char/token）
    asc = "a" * 350
    assert 90 <= b._estimate_tokens(asc) <= 110
    # 空串
    assert b._estimate_tokens("") == 0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))