# -*- coding: utf-8 -*-
"""wiring-diagnosis 的不变量：决策树每支必须给可执行动作，出处不能空。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()

REQUIRED = ["何时使用", "第 1 步", "第 2 步", "第 3 步", "边界声明", "出处"]


def sections():
    out, cur, buf = {}, None, []
    for ln in TEXT.split("\n"):
        if ln.startswith("## "):
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = ln[3:].strip(), []
        elif cur:
            buf.append(ln)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def test_sections_present():
    have = sections()
    missing = [s for s in REQUIRED if not any(k.startswith(s) for k in have)]
    assert not missing, "缺章节 %s，实际 %s" % (missing, list(have))


def test_every_symptom_has_actionable_steps():
    """2.x 每个症状的决策树至少 3 个分支，且每支是「动作 → 结论」而不是只给结论"""
    have = sections()
    step2 = next((v for k, v in have.items() if k.startswith("第 2 步")), "")
    assert step2, "缺第 2 步"
    branches = re.findall(r"^[├└]─\s*(.+)$", step2, re.M)
    assert len(branches) >= 15, "决策分支只有 %d 条，覆盖不足" % len(branches)
    # 判据：每条分支必须给出可执行动作（动词表）或显式「→结论」，不能是纯结论句
    ACT = ("测", "查", "量", "确认", "核对", "读", "换", "看", "交叉", "降低", "提高",
           "短接", "上电", "断电", "示波器", "万用表", "去掉", "试", "加")
    no_action = [b for b in branches if "→" not in b and not any(a in b for a in ACT)]
    assert not no_action, "有 %d 条分支既无动作也无结论箭头: %s" % (len(no_action), no_action[:2])


def test_symptom_sections_count():
    have = sections()
    subs = re.findall(r"^### 2\.\d+", have.get("第 2 步：按症状进决策树", ""), re.M)
    if not subs:
        subs = re.findall(r"^### 2\.\d+", TEXT, re.M)
    assert len(subs) >= 5, "症状分支只有 %d 个" % len(subs)


def test_sources_not_empty():
    """结论要能追溯：出处节必须指向具体案例库，不能留空话"""
    have = sections()
    key = next((k for k in have if k.startswith("出处")), None)
    assert key, "缺出处节"
    body = have[key].strip()
    assert len(body) >= 40, "出处节只有 %d 字，形同虚设" % len(body)
    assert re.search(r"samples/|\d+\s*个", body), "出处没指向具体案例库或数量"


def test_boundary_names_referrals():
    have = sections()
    key = next((k for k in have if "边界" in k), None)
    assert key, "缺边界声明"
    body = have[key]
    hit = [t for t in ("embedded-peripheral-pitfalls", "embedded-register-lookup",
                       "component-pitfalls", "silent-toolchain-failure-diagnosis") if t in body]
    assert hit, "边界声明没点名转介对象"
