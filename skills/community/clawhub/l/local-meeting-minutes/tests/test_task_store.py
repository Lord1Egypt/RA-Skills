"""task_store 模块单元测试。"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import config
from task_store import (
    create_task, update_stage, update_chunk_progress, get_task,
    find_completed, get_in_progress_tasks, get_chunk_progress, mark_success,
    compute_file_hash, compute_params_fingerprint,
)


def _reset_settings(tmpdir):
    config._settings = None
    os.environ["SQLITE_PATH"] = os.path.join(tmpdir, "test.db")
    s = config.get_settings()
    s.sqlite_path = os.path.join(tmpdir, "test.db")
    return s


def test_compute_file_hash():
    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "wb") as f:
        f.write(b"test content")
    try:
        h = compute_file_hash(path)
        assert len(h) == 64
    finally:
        os.unlink(path)


def test_compute_file_hash_consistent():
    fd, path = tempfile.mkstemp()
    with os.fdopen(fd, "wb") as f:
        f.write(b"test content")
    try:
        h1 = compute_file_hash(path)
        h2 = compute_file_hash(path)
        assert h1 == h2
    finally:
        os.unlink(path)


def test_compute_params_fingerprint():
    fp1 = compute_params_fingerprint({"a": 1, "b": 2})
    fp2 = compute_params_fingerprint({"b": 2, "a": 1})
    assert fp1 == fp2


def test_compute_params_fingerprint_different():
    fp1 = compute_params_fingerprint({"a": 1})
    fp2 = compute_params_fingerprint({"a": 2})
    assert fp1 != fp2


def test_create_and_get_task():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-1", "hash1", "fp1")
        task = get_task("task-1")
        assert task is not None
        assert task["task_id"] == "task-1"
        assert task["file_hash"] == "hash1"


def test_update_stage():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-2", "hash2", "fp2")
        update_stage("task-2", "asr", 0.5, "processing")
        task = get_task("task-2")
        assert task["current_stage"] == "asr"
        assert task["progress"] == 0.5
        assert task["status"] == "processing"


def test_mark_success():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-3", "hash3", "fp3")
        mark_success("task-3", "/output/minutes.md")
        task = get_task("task-3")
        assert task["status"] == "success"
        assert task["result_path"] == "/output/minutes.md"
        assert task["progress"] == 1.0


def test_find_completed():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-4", "hash4", "fp4")
        mark_success("task-4", "/output/result.md")
        result = find_completed("hash4", "fp4")
        assert result is not None
        assert result["result_path"] == "/output/result.md"


def test_find_completed_not_found():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        result = find_completed("nonexistent", "nonexistent")
        assert result is None


def test_get_in_progress_tasks():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-5", "hash5", "fp5")
        update_stage("task-5", "asr", 0.3, "processing")
        tasks = get_in_progress_tasks()
        assert len(tasks) >= 1


def test_update_chunk_progress():
    with tempfile.TemporaryDirectory() as tmpdir:
        _reset_settings(tmpdir)
        create_task("task-6", "hash6", "fp6")
        update_chunk_progress("task-6", 0, "done", "/tmp/chunk0.json")
        chunks = get_chunk_progress("task-6")
        assert len(chunks) == 1
        assert chunks[0]["status"] == "done"