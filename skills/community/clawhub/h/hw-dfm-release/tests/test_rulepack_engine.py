# -*- coding: utf-8 -*-
"""rulepack_engine.py 离线单元测试（纯标准库 unittest/pytest 均可）。"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPT = os.path.join(SKILL, "scripts", "rulepack_engine.py")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import rulepack_engine as RE  # noqa: E402


def _good_rule(rid="r1"):
    return {"id": rid, "title": "钢网面积比下限", "metric": "stencilAreaRatio", "op": ">=",
            "threshold": 0.66, "unit": "ratio", "severity": "ERROR",
            "source": "references/gerber-bom-stencil-panel-rules.md §3（IPC-7525 面积比 0.66）"}


def _pack_with(rule):
    p = RE.build_template(1, "测试单大类包")
    p["categories"][0]["name"] = "钢网"
    RE.add_or_update_rule(p, "cat-01", rule)
    return p


def test_template_12_categories_and_validate():
    t = RE.build_template(12)
    assert len(t["categories"]) == 12
    v = RE.validate_pack(t)
    assert v["valid"] and v["categoryCount"] == 12 and v["activeRuleCount"] == 0
    assert v["unverified"][0]["id"] == "RP-NO-ACTIVE-RULES"
    with pytest.raises(ValueError):
        RE.build_template(0)


def test_add_rule_and_replace_semantics():
    p = RE.build_template(2)
    p["categories"][0]["name"] = "钢网"
    p["categories"][1]["name"] = "拼板"
    assert RE.add_or_update_rule(p, "cat-01", _good_rule()) == "added"
    with pytest.raises(ValueError):
        RE.add_or_update_rule(p, "cat-01", _good_rule())  # 未 --replace 拒绝重复 id
    r2 = dict(_good_rule(), threshold=0.7)
    assert RE.add_or_update_rule(p, "cat-01", r2, replace=True) == "replaced"
    assert p["categories"][0]["rules"][0]["threshold"] == 0.7
    with pytest.raises(ValueError):
        RE.add_or_update_rule(p, "cat-99", _good_rule("r-x"))  # 不静默新建大类
    with pytest.raises(ValueError):
        RE.add_or_update_rule(p, "cat-01", dict(_good_rule("r-s"), source="待填"))


def test_validate_rejects_bad_rules_and_bool_threshold():
    # 声明 12 大类只填 1 类时，其余 11 个空大类必须列入 unverified 使 passedAllRules=False
    p12 = _pack_with(_good_rule())
    p12["categories"] = RE.build_template(12)["categories"]
    RE.add_or_update_rule(p12, "cat-01", _good_rule())
    res12 = RE.evaluate_pack(p12, {"metrics": {"stencilAreaRatio": {"value": 0.7, "unit": "ratio"}}})
    assert res12["status"] == "CONDITIONAL_UNVERIFIED" and not res12["passedAllRules"]
    assert sum(1 for u in res12["unverified"] if u["id"] == "RP-CATEGORY-EMPTY") == 11

    bad_cases = [
        dict(_good_rule(), threshold=True),      # 布尔拒绝
        dict(_good_rule(), unit=""),             # 缺 unit
        dict(_good_rule(), op="!="),             # 非法 op
        dict(_good_rule(), source="TO" + "DO"),       # 占位 source
    ]
    for br in bad_cases:
        assert RE.validate_rule(br), br
    p = _pack_with(_good_rule())
    p["categories"].append({"id": "cat-02", "name": "拼板", "rules": [_good_rule()]})  # 跨大类重复 id 也拒绝
    v = RE.validate_pack(p)
    assert not v["valid"] and any(e["id"] == "RP-DUP-ID" for e in v["errors"])


def test_eval_status_and_exit_codes(tmp_path):
    p = _pack_with(_good_rule())
    assert RE.evaluate_pack(p, {"metrics": {"stencilAreaRatio": {"value": 0.7, "unit": "ratio"}}})["passedAllRules"]
    ng = RE.evaluate_pack(p, {"metrics": {"stencilAreaRatio": {"value": 0.6, "unit": "ratio"}}})
    assert ng["status"] == "FAIL" and not ng["passedAllRules"]
    bare = RE.evaluate_pack(p, {"metrics": {"stencilAreaRatio": 0.7}})
    assert bare["status"] == "CONDITIONAL_UNVERIFIED" and not bare["passedAllRules"]
    mm = RE.evaluate_pack(p, {"metrics": {"stencilAreaRatio": {"value": 0.7, "unit": "mm"}}})
    assert mm["status"] == "FAIL" and mm["findings"][0]["id"] == "RP-UNIT-MISMATCH"

    # WARN 非 strict rc=0 但 status=WARN 且 passedAllRules=False；--strict rc=1；--out A1 回读
    w = _good_rule("w1")
    w.update({"severity": "WARN", "op": "<=", "metric": "gapMm", "threshold": 0.8, "unit": "mm"})
    pw = _pack_with(w)
    pp, mp, out = tmp_path / "p.json", tmp_path / "m.json", tmp_path / "out.json"
    pp.write_text(json.dumps(pw, ensure_ascii=False), encoding="utf-8")
    mp.write_text(json.dumps({"metrics": {"gapMm": {"value": 1.0, "unit": "mm"}}}), encoding="utf-8")
    r1 = subprocess.run([sys.executable, SCRIPT, "eval", "--pack", str(pp), "--measurements", str(mp), "--out", str(out)], capture_output=True, text=True)
    assert r1.returncode == 0 and json.loads(r1.stdout)["status"] == "WARN"
    assert json.loads(out.read_text(encoding="utf-8"))["status"] == "WARN"
    r2 = subprocess.run([sys.executable, SCRIPT, "eval", "--pack", str(pp), "--measurements", str(mp), "--strict"], capture_output=True, text=True)
    assert r2.returncode == 1 and json.loads(r2.stdout)["passedAllRules"] is False


def test_selftest_and_template_cli_a1(tmp_path):
    assert RE.run_selftest()["selftest"] == "PASS"
    out = tmp_path / "t12.json"
    r = subprocess.run([sys.executable, SCRIPT, "template", "--categories", "12", "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["writtenAndReadBack"] == str(out) and len(json.loads(out.read_text(encoding="utf-8"))["categories"]) == 12
