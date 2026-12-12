"""tracing 模块单元测试。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from tracing import new_trace_id, get_trace_id, set_trace_id, with_trace


def test_new_trace_id_returns_unique():
    t1 = new_trace_id()
    t2 = new_trace_id()
    assert t1 != t2
    assert len(t1) == 16
    assert len(t2) == 16


def test_get_trace_id_after_set():
    set_trace_id("test-trace-123")
    assert get_trace_id() == "test-trace-123"


def test_with_trace_context_manager():
    set_trace_id("outer")
    with with_trace("inner-trace") as tid:
        assert tid == "inner-trace"
        assert get_trace_id() == "inner-trace"
    assert get_trace_id() == "outer"


def test_with_trace_auto_generate():
    with with_trace() as tid:
        assert tid is not None
        assert len(tid) == 16
        assert get_trace_id() == tid


def test_with_trace_nested():
    with with_trace("outer-tid") as outer:
        assert get_trace_id() == "outer-tid"
        with with_trace("inner-tid") as inner:
            assert get_trace_id() == "inner-tid"
        assert get_trace_id() == "outer-tid"