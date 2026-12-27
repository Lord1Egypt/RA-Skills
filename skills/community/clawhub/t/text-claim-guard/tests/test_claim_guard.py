# -*- coding: utf-8 -*-
"""text-claim-guard 回归测试。

期望值全部按事实保全定义手推，不读工具输出当断言源：
  - 数字/标识符/模态/量词/否定 任一变化 → 必须 flag
  - 完全相同 → clean
  - 仅标点变化 → punctuation，且可用 --licensed-rule 豁免
  - 新增/删除句子 → 必须给理由
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import claim_guard as guard  # noqa: E402  （脚本目录在 sys.path 首位）


def kinds_for(before, after):
    return guard.compare_pair(before, after)


# ---------------------------------------------------------------- 数字
def test_number_change_is_flagged():
    assert "number" in kinds_for("测试共 126 组数据。", "测试共 200 组数据。")


def test_number_change_when_other_number_stable():
    """一个数字变、另一个不变——仍须抓到，不被稳定数字掩盖。"""
    assert "number" in kinds_for("采集 126 组，其中 100 组来自真机。",
                                 "采集 126 组，其中 120 组来自真机。")


def test_same_numbers_not_flagged():
    assert "number" not in kinds_for("采集 126 组数据。", "已采集 126 组数据。")


# ---------------------------------------------------------------- 模态与量词
def test_modality_must_to_can_is_flagged():
    """必须→可以：数量相同但强制程度相反，必须抓到。"""
    assert "modality" in kinds_for("该参数必须小于 10 A。", "该参数可以小于 10 A。")


def test_quantifier_all_to_some_is_flagged():
    """所有→部分：数量相同但范围相反，必须抓到。"""
    assert "quantifier" in kinds_for("所有样本均已通过校验。", "部分样本均已通过校验。")


def test_modality_same_word_not_flagged():
    assert "modality" not in kinds_for("该参数必须小于 10 A。", "该参数必须低于 10 A。")


# ---------------------------------------------------------------- 否定
def test_negation_removal_is_flagged():
    assert "negation" in kinds_for("未验证不代表通过。", "未验证代表通过。")


def test_negation_addition_is_flagged():
    assert "negation" in kinds_for("该结论成立。", "该结论不成立。")


def test_polarity_flagged_when_negation_kept_but_sentence_rewritten():
    """否定词完全相同但句子被大幅重写 → polarity（否定对象可能被悄悄换了）。"""
    assert "polarity" in kinds_for(
        "未验证的项不代表通过，因为该方法在采样率不足时会被判定为无证据。",
        "采样率不足时判为无证据的方法，其未验证项绝不代表通过。")


def test_pure_reorder_is_not_false_positive():
    """纯子句调序、相似度仍高 → 不误报 polarity（阈值设计意图）。"""
    assert "polarity" not in kinds_for(
        "未验证的项不代表通过；本次测试共有 126 组数据，其中 100 组来自真机，其余为仿真。",
        "本次测试共有 126 组数据，其中 100 组来自真机，其余为仿真；未验证的项不代表通过。")


# ---------------------------------------------------------------- 标识符
def test_identifier_version_change_is_flagged():
    assert "identifier" in kinds_for("`motor-pid-tuner` 的 v1.3.0 已发布。",
                                     "`motor-pid-tuner` 的 v1.2.0 已发布。")


def test_backtick_identifier_addition_is_flagged():
    assert "identifier" in kinds_for("该工具已发布。", "该工具 `motor-pid-tuner` 已发布。")


# ---------------------------------------------------------------- 标点与授权
def test_punctuation_only_change_is_punctuation():
    assert kinds_for("该参数必须小于 10 A。", "该参数必须小于 10 A!") == ["punctuation"]


def test_licensed_rule_exempts_punctuation():
    original = "该参数必须小于 10 A。"
    revised = "该参数必须小于 10 A!"
    report = guard.check(original, revised, licensed_rules=["style-punctuation"])
    assert report["summary"]["clean"] is True


def test_licensed_rule_does_not_exempt_fact_change():
    """授权规则不能豁免数字/模态这类事实变更。"""
    report = guard.check("该参数必须小于 10 A。", "该参数可以小于 12 A。",
                         licensed_rules=["style-punctuation"])
    assert report["summary"]["clean"] is False
    kinds = [k for f in report["findings"] for k in f.get("kinds", [])]
    assert "number" in kinds and "modality" in kinds


def test_factual_category_as_rule_name_is_ignored():
    """事实类名字当规则键（number/modality 等）不产生任何豁免。"""
    original = "该参数必须小于 10 A。"
    revised = "该参数可以小于 12 A。"
    for bad in ("number", "modality", "negation", "quantifier", "identifier",
                "punctuation", "style-number", "number-style"):
        legal = guard.check(original, revised, licensed_rules=[bad])
        assert legal["summary"]["clean"] is False, bad
        assert legal["settings"]["licensed_rules_effective"] == []


def test_rule_name_with_substring_is_not_a_match():
    """规则名不做子串匹配：斜杠/拼接名字不生效。"""
    r = guard.check("该参数必须小于 10 A。", "该参数必须小于 10 A!",
                    licensed_rules=["x-style-punctuation"])
    assert r["summary"]["clean"] is False
    assert "punctuation" in [k for f in r["findings"] for k in f.get("kinds", [])]


def test_multiple_rules_only_exempt_covered():
    """多条规则混合时，只豁免被白名单覆盖的类型；带事实变更仍 flag。"""
    r1 = guard.check("该参数必须小于 10 A。", "该参数必须小于 10 A!",
                     licensed_rules=["style-punctuation", "number"])
    assert r1["summary"]["clean"] is True
    assert r1["settings"]["licensed_rules_ignored"] == ["number"]
    r2 = guard.check("该参数必须小于 10 A。", "该参数可以小于 12 A!",
                     licensed_rules=["style-punctuation"])
    assert r2["summary"]["clean"] is False


# ---------------------------------------------------------------- 整篇对齐
def test_identical_text_is_clean():
    text = "本次测试共采集 126 组数据。\n所有样本均已通过校验。"
    report = guard.check(text, text)
    assert report["summary"]["clean"] is True
    assert report["summary"]["findings"] == 0


def test_added_sentence_is_flagged():
    report = guard.check("本次测试共采集 126 组数据。",
                         "本次测试共采集 126 组数据。\n另有 3 组来自仿真。")
    assert any(f["type"] == "added" for f in report["findings"])


def test_deleted_sentence_is_flagged():
    report = guard.check("本次测试共采集 126 组数据。\n所有样本均已通过校验。",
                         "本次测试共采集 126 组数据。")
    assert any(f["type"] == "deleted" for f in report["findings"])


def test_sample_files_end_to_end():
    """真实样本：clean 稿无 finding，bad 稿 6 条全被抓。"""
    def read(name):
        with open(os.path.join(HERE, "samples", name), encoding="utf-8") as f:
            return f.read()

    original = read("original.txt")
    clean = guard.check(original, read("clean_revised.txt"))
    bad = guard.check(original, read("bad_revised.txt"))
    assert clean["summary"]["clean"] is True
    assert bad["summary"]["findings"] == 6
    kinds = [k for f in bad["findings"] for k in f.get("kinds", [])]
    for expected in ("number", "quantifier", "modality", "negation", "identifier"):
        assert expected in kinds, "%s 未被抓到" % expected
