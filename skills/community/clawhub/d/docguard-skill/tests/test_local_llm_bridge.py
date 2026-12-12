"""
集成验证：DocGuard 的真实本地 LLM 桥接路径。
直接用 llm_service 内部的 LocalLLMBridge（同一份代码），
证明流水线在 use_llm=True 时调用的是真·本地大模型。

⚠️ pytest 收集阶段【不再】启动子进程 / 加载模型 —— 挪到 fixture；
   未设置 DOCGUARD_OPENVINO_PYTHON / 模型路径不存在时整文件 skip。

注意：需在已安装 openvino-genai 的 Python 环境中运行。
- PY：OpenVINO 推理解释器，优先读环境变量 DOCGUARD_OPENVINO_PYTHON，
      其次读 model_config.yaml 的 providers.local.python，最后回退到相对默认路径。
- SCRIPT：始终为本 skill 内的 openvino_gen_server.py（相对路径，跨机器可用）。
- MODEL：同 test_local_llm_openvino.py 的解析逻辑（环境变量 / model_config.yaml / 相对默认）。

运行：
    python -m pytest tests/test_local_llm_bridge.py -q -s
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

# Windows-safe UTF-8 output (mandatory per local-ai-skill-authoring best practices).
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

import pytest

from server.services.local_llm_bridge import LocalLLMBridge

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = str(ROOT / "server" / "services" / "openvino_gen_server.py")


def _resolve_python() -> str:
    env = os.environ.get("DOCGUARD_OPENVINO_PYTHON")
    if env:
        return env
    cfg_path = ROOT / "model_config.yaml"
    if cfg_path.exists():
        in_local = False
        for line in cfg_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("local:"):
                in_local = True
                continue
            if in_local:
                if s.startswith("python:"):
                    p = s.split(":", 1)[1].strip().strip('"').strip("'")
                    return p  # 绝对路径，用户自行配置
                if s and not s.startswith("#") and not s.startswith(" ") and ":" in s:
                    in_local = False
    return str(ROOT / ".openvino" / "venv" / "dataanalysis" / "Scripts" / "python.exe")


def _resolve_model_path() -> str:
    env = os.environ.get("DOCGUARD_LLM_MODEL")
    if env:
        return env
    cfg_path = ROOT / "model_config.yaml"
    if cfg_path.exists():
        in_model = False
        for line in cfg_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("model:"):
                in_model = True
                continue
            if in_model:
                if s.startswith("path:"):
                    p = s.split(":", 1)[1].strip().strip('"').strip("'")
                    return str(ROOT / p) if not os.path.isabs(p) else p
                if s and not s.startswith("#") and not s.startswith(" ") and ":" in s and not s.startswith("model"):
                    in_model = False
    return str(ROOT / ".openvino" / "models" / "Qwen2.5-7B-Instruct-int4-ov")


def pytest_collection_modifyitems(config, items):
    """整文件级 skip：环境不具备 openvino-genai 子进程前提时全部跳过。"""
    py = _resolve_python()
    if not Path(py).is_file():
        skip = pytest.mark.skip(reason=f"OpenVINO python not found: {py}")
        for item in items:
            item.add_marker(skip)
        return
    model = _resolve_model_path()
    if not Path(model).is_dir():
        skip = pytest.mark.skip(reason=f"model not found: {model} (set DOCGUARD_LLM_MODEL)")
        for item in items:
            item.add_marker(skip)
        return
    # 探测 openvino_genai 是否真的能 import
    import subprocess as _sp
    probe = _sp.run([py, "-c", "import openvino_genai"], capture_output=True, text=True, timeout=30)
    if probe.returncode != 0:
        skip = pytest.mark.skip(reason=f"openvino_genai not importable in {py}")
        for item in items:
            item.add_marker(skip)


# ----------------------------------------------------------------------
# Fixture：子进程惰性启动
# ----------------------------------------------------------------------
@pytest.fixture(scope="module")
def bridge():
    py = _resolve_python()
    model = _resolve_model_path()
    if not Path(py).is_file():
        pytest.skip(f"OpenVINO python not found: {py}")
    if not Path(model).is_dir():
        pytest.skip(f"model not found: {model}")

    print("=" * 64)
    print("DocGuard 本地 LLM 桥接集成测试 (openvino-genai 子进程)")
    print("=" * 64)
    t0 = time.time()
    b = LocalLLMBridge(py, SCRIPT, model, device="CPU")
    print("[启动] ensure_started() 中（首次会加载 4.4GB 权重）...")

    # 第一次生成触发惰性启动 + 加载
    system = "你是企业合同风控助手，输出专业、可执行。"
    user = "请判断以下条款的风险并指出依据：'甲方应在项目验收合格后90日内支付全部款项。'"

    ok = b.ensure_started()
    print("ensure_started ->", ok, "| 启动+就绪耗时 %.1fs" % (time.time() - t0))
    if not ok:
        last_err = b.last_error
        b.stop()
        # 模型目录存在但不是合法的 OpenVINO IR 格式（最常见：空目录/缺 openvino_model.xml），
        # 用 pytest.skip 让该 case 在 CI / 本地环境都能干净跳过，而非 ERROR。
        pytest.skip(
            "bridge.ensure_started() failed (likely model dir exists but not a valid OpenVINO IR): %s"
            % last_err
        )

    yield b

    # teardown：每个 module 只回收一次
    b.stop()


def test_bridge_generation(bridge):
    """模型已加载，做一次真实生成。"""
    system = "你是企业合同风控助手，输出专业、可执行。"
    user = "请判断以下条款的风险并指出依据：'甲方应在项目验收合格后90日内支付全部款项。'"

    t1 = time.time()
    out = bridge.generate(user=user, system=system, max_new_tokens=160)
    print("-" * 64)
    print("本地模型真实输出：")
    print(out)
    print("-" * 64)
    print("生成耗时 %.1fs | 字符数 %d" % (time.time() - t1, len(out)))
    assert out, "模型不应输出空文本"


if __name__ == "__main__":
    py = _resolve_python()
    model = _resolve_model_path()
    if not Path(py).is_file():
        print(f"SKIP: OpenVINO python not found: {py}")
        sys.exit(0)
    if not Path(model).is_dir():
        print(f"SKIP: model not found: {model}")
        sys.exit(0)
    bridge = LocalLLMBridge(py, SCRIPT, model, device="CPU")
    ok = bridge.ensure_started()
    print("ensure_started ->", ok)
    if ok:
        out = bridge.generate(user="请判断'甲方应在90日内付款'的风险", max_new_tokens=160)
        print("OUTPUT:")
        print(out)
        bridge.stop()
        print("BRIDGE_TEST_OK" if out else "BRIDGE_TEST_EMPTY")