# -*- coding: utf-8 -*-
"""silent-toolchain-failure-diagnosis 的不变量：症状覆盖不能缩水，每类要给判据。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()


def whole_package():
    """SKILL.md + references/ 全文。

    2026-12-02 拆分册后，六个症状搬进了 references/；覆盖要求在"整个包"里成立，
    不再要求必须在 SKILL.md 正文里——否则一拆分册测试就假红，逼人不敢拆。
    """
    parts = [TEXT]
    ref = os.path.join(ROOT, "references")
    if os.path.isdir(ref):
        for f in sorted(os.listdir(ref)):
            if f.endswith(".md"):
                parts.append(io.open(os.path.join(ref, f), encoding="utf-8").read())
    return "\n".join(parts)


PACKAGE = whole_package()
CN = ["一", "二", "三", "四", "五", "六"]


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


def test_six_symptoms_present():
    """六类症状在整个包（SKILL.md + references）里必须都在，且每类有实质内容"""
    for c in CN:
        key = "症状" + c
        assert key in PACKAGE, "缺「%s」——这一类静默失败就没覆盖" % key
    # 拆分后主文档要有路由表把读者指过去，否则分册等于藏起来了
    assert "参" in TEXT or "references/" in TEXT, "主文档没有指向分册的路由"


def test_each_symptom_has_substance():
    """每类症状都要有判据+验证动作，不能只剩标题"""
    have, cur, buf = {}, None, []
    for ln in PACKAGE.split("\n"):
        if ln.startswith("## "):
            if cur:
                have[cur] = "\n".join(buf)
            cur, buf = ln[3:].strip(), []
        elif cur:
            buf.append(ln)
    if cur:
        have[cur] = "\n".join(buf)
    thin = []
    for k, v in have.items():
        if not k.startswith("症状"):
            continue
        n = len(re.sub(r"\s", "", v))
        if n < 150:
            thin.append((k, n))
    assert not thin, "以下症状节内容过薄: %s" % thin


def test_core_criterion_section():
    have = sections()
    key = next((k for k in have if "核心判据" in k), None)
    assert key, "缺核心判据节——没有判据就变成猜"
    assert len(re.sub(r"\s", "", have[key])) >= 150, "核心判据过薄"


def test_deliverable_template_exists():
    have = sections()
    key = next((k for k in have if "交付物" in k), None)
    assert key, "缺交付物模板节"
    assert "```" in have[key] or "|" in have[key], "交付物模板既无代码块也无表格"


def test_boundary_present():
    assert "不用于：" in TEXT or re.search(r"^##\s*边界", TEXT, re.M), "缺边界声明"
