# -*- coding: utf-8 -*-
"""服务契约测试（degraded 模式）：验证 Agent 宿主调用契约，
不依赖任何本地模型权重——对应官方 local-ai-skill-authoring 的
"模型缺失时服务不崩溃"要求。"""

import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    """隔离输出目录，避免污染真实收藏架。"""
    out = str(tmp_path / "output")
    monkeypatch.setenv("BLINDBOX_OUTPUT_DIR", out)
    monkeypatch.setenv("BLINDBOX_MODELS_DIR", str(tmp_path / "models"))
    # server 在 import 时读取环境变量，这里重新加载模块
    for mod in list(sys.modules):
        if mod.startswith("server") or mod.startswith("forge"):
            del sys.modules[mod]
    import server  # noqa: F401
    return server


def test_status_returns_ready(env):
    resp = env.handle_status()
    assert resp["ok"] is True
    assert resp["state"] == "ready"
    assert resp["models_missing"] != "none"  # 测试环境无模型，应如实报告


def test_open_preview_mode(env):
    """preview 模式：不加载模型也能完整走通抽卡 + DNA + 展示页渲染。"""
    resp = env.handle_open({"action": "open", "theme": "cyberpunk", "preview": True})
    assert resp["ok"] is True
    assert resp["preview"] is True
    ch = resp["character"]
    assert ch["name"] and ch["rarity"] in ("N", "R", "SR", "SSR", "UR")
    assert os.path.isfile(resp["showcase_html"])
    # 展示页占位符必须全部替换完成
    with open(resp["showcase_html"], encoding="utf-8") as f:
        html = f.read()
    assert "{{" not in html and "}}" not in html
    assert ch["name"] in html


def test_open_without_models_reports_missing(env):
    """模型缺失时 open 不崩溃，返回可操作的错误提示。"""
    resp = env.handle_open({"action": "open", "theme": "pet"})
    assert resp["ok"] is False
    assert "setup" in resp.get("error", "") or resp.get("hint")


def test_open_with_seed_reproducible(env):
    a = env.handle_open({"action": "open", "theme": "pet", "seed": 42, "preview": True})
    b = env.handle_open({"action": "open", "theme": "pet", "seed": 42, "preview": True})
    assert a["character"]["name"] == b["character"]["name"]
    assert a["character"]["prompt"] == b["character"]["prompt"]


def test_collection_records_opens(env):
    env.handle_open({"action": "open", "theme": "dark", "seed": 5, "preview": True})
    resp = env.handle_collection()
    assert resp["ok"] is True
    assert resp["collection"]["total"] >= 1
    assert "by_rarity" in resp["collection"]


def test_dispatch_unknown_action(env):
    resp = env.dispatch({"action": "nope"})
    assert resp["ok"] is False


def test_dispatch_shutdown(env):
    assert env.dispatch({"action": "shutdown"})["bye"] is True


def test_json_contract_serializable(env):
    """响应必须是可 JSON 序列化的纯数据（Agent 宿主契约）。"""
    resp = env.handle_open({"action": "open", "theme": "space", "seed": 1, "preview": True})
    json.dumps(resp, ensure_ascii=False)
