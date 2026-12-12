"""
真实本地大模型推理测试（OpenVINO GenAI）。

目的：证明 DocGuard AI 在纯本地（CPU / OpenVINO INT4）条件下，
能够真正加载本地模型并完成推理，而非降级绕过大模型。

⚠️ pytest 收集阶段【不再】加载 4GB 模型 —— 模型加载挪到 fixture；
   未设置 DOCGUARD_LLM_MODEL 或模型路径不存在时整文件 skip。

注意：本测试需在已安装 openvino-genai 的 Python 环境中运行（例如你的本地推理 venv）。
模型路径通过环境变量 DOCGUARD_LLM_MODEL 指定，或从 model_config.yaml 的 model.path
（相对本 skill 根目录）读取；未指定时使用默认相对路径 .openvino/models/Qwen2.5-7B-Instruct-int4-ov。

运行：
    python -m pytest tests/test_local_llm_openvino.py -q -s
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

ROOT = Path(__file__).resolve().parent.parent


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
    """整文件级 skipif：模型不存在或 openvino_genai 缺失时跳过全部用例。

    pytest 默认会把模块级代码全跑一遍（包括顶层变量赋值），但如果这里
    提前 raise Skip，会被收集器忽略成 'skipped'，不会因 ImportError 崩 pytest。
    """
    try:
        import openvino_genai  # noqa: F401
    except ImportError:
        skip = pytest.mark.skip(reason="openvino_genai not installed")
        for item in items:
            item.add_marker(skip)
        return

    model_path = _resolve_model_path()
    if not Path(model_path).is_dir():
        skip = pytest.mark.skip(reason=f"model not found: {model_path} (set DOCGUARD_LLM_MODEL)")
        for item in items:
            item.add_marker(skip)


# ----------------------------------------------------------------------
# Fixture：仅在需要时加载模型（pytest 收集阶段不会触发）
# ----------------------------------------------------------------------
@pytest.fixture(scope="module")
def ov_pipeline():
    """惰性加载 OpenVINO LLM pipeline；加载失败抛 pytest.skip。"""
    try:
        import openvino_genai as ov_genai
    except ImportError:
        pytest.skip("openvino_genai not installed")

    model_path = _resolve_model_path()
    if not Path(model_path).is_dir():
        pytest.skip(f"model not found: {model_path}")

    print("=" * 64)
    print("REAL LOCAL LLM TEST  |  openvino_genai =", ov_genai.__version__)
    print("MODEL =", model_path)
    print("=" * 64)

    t0 = time.time()
    print("[1/3] 加载模型 (device=CPU, INT4 OpenVINO IR) ...")
    pipe = ov_genai.LLMPipeline(model_path, device="CPU")
    print("      模型加载完成，耗时 %.1f s" % (time.time() - t0))
    return pipe, ov_genai


def test_real_local_inference(ov_pipeline):
    """加载一次模型 + 一次真实生成；模型已在 fixture 阶段加载完毕。"""
    pipe, ov_genai = ov_pipeline
    tok = pipe.get_tokenizer()
    messages = [
        {"role": "system", "content": "你是企业合同风控助手，回答简洁、专业、可执行。"},
        {"role": "user", "content": "在采购合同中，'付款周期超过 60 天'这一条款可能带来哪些风险？请列举 3 条。"},
    ]
    prompt = tok.apply_chat_template(messages, add_generation_prompt=True)
    print("[2/3] 输入提示（已套用 Qwen2.5 chat 模板）:")
    print("      ", prompt[:120].replace("\n", "\\n"), "...")
    print("[3/3] 本地生成中 (max_new_tokens=160) ...")

    cfg = ov_genai.GenerationConfig()
    cfg.max_new_tokens = 160
    cfg.do_sample = False

    t1 = time.time()
    result = pipe.generate(prompt, config=cfg)
    gen_time = time.time() - t1

    print("-" * 64)
    print("模型输出（本地推理，无任何云端调用）:")
    print(result)
    print("-" * 64)
    print("首字+生成总耗时: %.1f s" % gen_time)
    print("输出字符数: %d" % len(result))
    assert len(result) > 0, "模型不应输出空文本"
    print("TEST_OK")


if __name__ == "__main__":
    # 直接 python 跑也兼容（fixture 自带 skip 语义不可用，需要手动）
    try:
        import openvino_genai  # noqa: F401
    except ImportError:
        print("SKIP: openvino_genai not installed")
        sys.exit(0)
    model = _resolve_model_path()
    if not Path(model).is_dir():
        print(f"SKIP: model not found: {model}")
        sys.exit(0)
    # 直接复用 pytest fixture 函数体
    pipe = ov_genai.LLMPipeline(model, device="CPU")
    tok = pipe.get_tokenizer()
    messages = [
        {"role": "system", "content": "你是企业合同风控助手。"},
        {"role": "user", "content": "请判断'甲方应在项目验收合格后90日内支付全部款项。'的风险"},
    ]
    prompt = tok.apply_chat_template(messages, add_generation_prompt=True)
    cfg = ov_genai.GenerationConfig()
    cfg.max_new_tokens = 160
    cfg.do_sample = False
    print(pipe.generate(prompt, config=cfg))
    print("TEST_OK")