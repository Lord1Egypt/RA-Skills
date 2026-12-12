"""Unit tests for local model auto-discovery.

These tests are dependency-free: no real llama-server or model files needed.
They construct a fake WorkBuddy ``local-models`` directory and a tiny
``state.json`` to exercise the discovery code paths.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

# Windows-safe UTF-8
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

import pytest

from server.services.local_model_discovery import (
    DEFAULT_LLAMA_PORTS,
    WORKBUDDY_LOCAL_MODELS_DIR,
    WORKBUDDY_STATE_JSON,
    DiscoveryResult,
    IRModel,
    GGUFModel,
    discover_local_models,
    should_auto_discover,
    _looks_like_ov_ir,
)


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------

@pytest.fixture
def fake_workbuddy_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect Path.home() to a tmp dir with a synthetic state.json + gguf."""
    home = tmp_path / "home"
    home.mkdir()
    files_dir = home / ".workbuddy" / "local-models" / "files"
    files_dir.mkdir(parents=True)
    gguf = files_dir / "fake-7b-q4.gguf"
    gguf.write_bytes(b"GGUF" + b"\x00" * 4096)  # 4 KiB stand-in
    state = {
        "downloaded": {
            "fake-7b-q4": {
                "version": "1.0.0",
                "enabled": True,
                "filePath": str(gguf),
            },
            "disabled-model": {
                "version": "1.0.0",
                "enabled": False,
                "filePath": str(gguf),
            },
        },
        "partialDownloads": {},
    }
    (home / ".workbuddy" / "local-models" / "state.json").write_text(
        json.dumps(state), encoding="utf-8"
    )
    monkeypatch.setattr(Path, "home", lambda: home)
    return home


@pytest.fixture
def fake_ov_skill_root(tmp_path: Path) -> Path:
    """Build a fake skill root with one valid + one invalid OV IR directory."""
    skill = tmp_path / "skill"
    (skill / ".openvino" / "models").mkdir(parents=True)

    valid = skill / ".openvino" / "models" / "qwen3-8b-int4-ov"
    valid.mkdir()
    (valid / "openvino_model.xml").write_text("<xml/>", encoding="utf-8")
    (valid / "openvino_model.bin").write_bytes(b"\x00" * 1024)
    (valid / "config.json").write_text("{}", encoding="utf-8")

    invalid = skill / ".openvino" / "models" / "not-an-ir"
    invalid.mkdir()
    (invalid / "README.md").write_text("just docs", encoding="utf-8")
    return skill


def _free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


@pytest.fixture
def llama_mock_server():
    """Spin up a tiny HTTP server that pretends to be llama-server on a free port."""
    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            if self.path.endswith("/models"):
                body = json.dumps({"data": [{"id": "fake-gguf"}]}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format, *args):  # silence noise
            return

    port = _free_port()
    srv = HTTPServer(("127.0.0.1", port), _Handler)
    t = Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield port
    finally:
        srv.shutdown()
        srv.server_close()


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------

def test_should_auto_discover_truthy_cases():
    for cfg in [{}, {"path": ""}, {"path": "auto"}, {"auto_discover": True}]:
        assert should_auto_discover(cfg), f"expected True for {cfg}"


def test_should_auto_discover_false_when_explicit():
    for cfg in [
        {"path": "/some/explicit/path"},
        {"auto_discover": False},
        {"auto_discover": False, "path": "/x"},
    ]:
        assert not should_auto_discover(cfg), f"expected False for {cfg}"


def test_looks_like_ov_ir(tmp_path: Path):
    d_xml = tmp_path / "xml_only"
    d_xml.mkdir()
    (d_xml / "openvino_model.xml").write_text("x")
    assert _looks_like_ov_ir(d_xml)

    d_bin = tmp_path / "bin_only"
    d_bin.mkdir()
    (d_bin / "openvino_model.bin").write_bytes(b"\x00")
    assert _looks_like_ov_ir(d_bin)

    d_none = tmp_path / "neither"
    d_none.mkdir()
    assert not _looks_like_ov_ir(d_none)


def test_ir_models_scanned(fake_ov_skill_root: Path):
    """Discovery finds the valid IR and skips the invalid one."""
    r = discover_local_models(fake_ov_skill_root, llama_ports=())
    names = [m.name for m in r.ir_models]
    assert names == ["qwen3-8b-int4-ov"], f"unexpected IRs: {names}"
    assert r.preferred_ir and r.preferred_ir.endswith("qwen3-8b-int4-ov")


def test_gguf_from_state_json(fake_workbuddy_home: Path, tmp_path: Path):
    """State.json discovery filters disabled entries."""
    skill = tmp_path / "skill"
    skill.mkdir()
    r = discover_local_models(skill, llama_ports=())
    names = [m.name for m in r.gguf_models]
    assert names == ["fake-7b-q4"], f"unexpected GGUF models: {names}"
    # File path is absolute
    assert r.gguf_models[0].file_path.endswith("fake-7b-q4.gguf")
    # Size matches the 4 KiB stub
    assert r.gguf_models[0].size_bytes >= 4096
    # No server reachable yet
    assert not r.gguf_models[0].server_reachable
    # warnings include state.json discovery success note (optional)


def test_gguf_attach_endpoint_via_server(
    fake_workbuddy_home: Path, tmp_path: Path, llama_mock_server: int
):
    """When a llama-server is reachable on a probed port, all GGUF models are tagged."""
    skill = tmp_path / "skill"
    skill.mkdir()
    r = discover_local_models(skill, llama_ports=(llama_mock_server,))
    assert r.probed_ports == [llama_mock_server]
    assert r.preferred_gguf is not None
    assert r.preferred_gguf.server_reachable
    assert r.preferred_gguf.server_endpoint == f"http://127.0.0.1:{llama_mock_server}/v1"


def test_env_var_endpoint_takes_precedence(
    fake_workbuddy_home: Path, tmp_path: Path, llama_mock_server: int
):
    """DOCGUARD_LLAMA_SERVER_ENDPOINT overrides port probing."""
    skill = tmp_path / "skill"
    skill.mkdir()
    ep = f"http://127.0.0.1:{llama_mock_server}/v1"
    os.environ["DOCGUARD_LLAMA_SERVER_ENDPOINT"] = ep
    try:
        r = discover_local_models(skill, llama_ports=())
        assert r.preferred_gguf is not None
        assert r.preferred_gguf.server_endpoint == ep
        # probed_ports sentinel -1 indicates env var path was used
        assert -1 in r.probed_ports
    finally:
        del os.environ["DOCGUARD_LLAMA_SERVER_ENDPOINT"]


def test_no_models_found_emits_warning(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Empty skill root + bogus home → empty result + warnings, no crash."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "nope")
    r = discover_local_models(tmp_path / "skill")
    assert r.ir_models == []
    assert r.gguf_models == []
    assert r.preferred_ir is None
    assert r.preferred_gguf is None
    assert any("state.json missing" in w for w in r.warnings)


def test_probing_unused_port_is_safe(fake_workbuddy_home: Path, tmp_path: Path):
    """A port with nothing listening must not raise; it just stays unreached."""
    skill = tmp_path / "skill"
    skill.mkdir()
    port = _free_port()  # bound & closed → nothing listening
    r = discover_local_models(skill, llama_ports=(port,))
    assert r.probed_ports == [port]
    assert r.preferred_gguf is None
    # No crash; gguf list still populated from state.json
    assert any(m.name == "fake-7b-q4" for m in r.gguf_models)