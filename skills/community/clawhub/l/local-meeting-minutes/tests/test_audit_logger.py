"""audit_logger 模块单元测试。"""

import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import config
from audit_logger import log, cleanup_old_logs
from tracing import set_trace_id


def _reset_settings(tmpdir):
    config._settings = None
    s = config.get_settings()
    s.audit_log_path = os.path.join(tmpdir, "audit.jsonl")
    return s


def test_log_writes_jsonl():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        set_trace_id("test-trace")
        log(
            caller="test",
            file_hash="abc123",
            stage="asr",
            duration_ms=100.0,
            status="success",
        )
        s = config.get_settings()
        assert os.path.exists(s.audit_log_path)
        with open(s.audit_log_path, "r", encoding="utf-8") as f:
            line = f.readline()
            entry = json.loads(line)
            assert entry["caller"] == "test"
            assert entry["file_hash"] == "abc123"
            assert entry["stage"] == "asr"
            assert entry["status"] == "success"
            assert entry["trace_id"] == "test-trace"


def test_log_multiple_entries():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        for i in range(5):
            log(caller="test", file_hash=f"hash{i}", stage="asr", duration_ms=100.0, status="success")
        s = config.get_settings()
        with open(s.audit_log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 5


def test_cleanup_old_logs():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        import time
        s = config.get_settings()
        os.makedirs(os.path.dirname(s.audit_log_path), exist_ok=True)
        with open(s.audit_log_path, "w", encoding="utf-8") as f:
            old_entry = json.dumps({"timestamp": time.time() - 40 * 86400, "trace_id": "old"})
            new_entry = json.dumps({"timestamp": time.time(), "trace_id": "new"})
            f.write(old_entry + "\n")
            f.write(new_entry + "\n")
        cleanup_old_logs()
        with open(s.audit_log_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            assert len(lines) == 1
            entry = json.loads(lines[0])
            assert entry["trace_id"] == "new"


def test_cleanup_nonexistent_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        cleanup_old_logs()