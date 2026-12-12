"""summary_pipeline 模块单元测试。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from summary_pipeline import SummaryResult, run, _rule_based_summary, _check_hallucination, _compress_to_length
from structure_pipeline import Topic, Decision, ActionItem


def _make_topics():
    return [Topic("项目进度", 0, 10000, 0), Topic("预算讨论", 10000, 20000, 1)]


def _make_decisions():
    return [Decision("决定下周发布", 0), Decision("通过预算方案", 1)]


def _make_action_items():
    return [ActionItem("完成测试", "张三", "下周三", 0)]


def test_summary_result_defaults():
    r = SummaryResult()
    assert r.summary == ""
    assert r.warnings == []


def test_rule_based_summary_concise():
    topics = _make_topics()
    decisions = _make_decisions()
    summary = _rule_based_summary(topics, decisions, "concise")
    assert "项目进度" in summary
    assert "预算讨论" in summary


def test_rule_based_summary_bullet():
    topics = _make_topics()
    decisions = _make_decisions()
    summary = _rule_based_summary(topics, decisions, "bullet")
    assert "- 议题" in summary or "- 决议" in summary


def test_check_hallucination_numbers():
    summary = "项目编号12345已完成"
    transcript = "项目编号12345已完成"
    result = _check_hallucination(summary, transcript)
    assert "12345" in result


def test_check_hallucination_detects_fake_numbers():
    summary = "项目编号99999已完成"
    transcript = "项目编号12345已完成"
    result = _check_hallucination(summary, transcript)
    assert "[未核实]" in result


def test_compress_to_length_no_change():
    text = "短文本"
    result = _compress_to_length(text, 100)
    assert result == text


def test_compress_to_length_truncates():
    text = "a" * 200
    result = _compress_to_length(text, 50)
    assert len(result) < len(text)
    assert "[已截断" in result


def test_run_empty_topics():
    result = run([], [], [])
    assert result.summary == "无会议内容"


def test_run_valid():
    topics = _make_topics()
    decisions = _make_decisions()
    items = _make_action_items()
    result = run(topics, decisions, items, style="concise")
    assert result.summary != ""
    assert len(result.warnings) > 0


def test_run_bullet_style():
    topics = _make_topics()
    decisions = _make_decisions()
    result = run(topics, decisions, [], style="bullet")
    assert result.summary != ""


def test_run_with_transcript_excerpt():
    topics = _make_topics()
    decisions = _make_decisions()
    result = run(topics, decisions, [], transcript_excerpt="项目进度预算讨论", style="concise")
    assert result.summary != ""