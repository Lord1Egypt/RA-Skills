# -*- coding: utf-8 -*-
"""mcu-hardfault-live-verify 的不变量：模板代码要能编、验收判据不能缩水。"""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = io.open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()

REGS = ("CFSR", "HFSR", "BFAR", "MMFAR", "SHCSR")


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


def test_c_blocks_balanced():
    """贴给用户的固件模板必须花括号配平，否则复制过去编不过"""
    body = "\n".join(re.findall(r"```c\s*\n(.*?)```", TEXT, re.S))
    assert body.strip(), "没有 c 代码块"
    assert body.count("{") == body.count("}"), "C 模板花括号不配平: {=%d }=%d" % (
        body.count("{"), body.count("}"))
    assert body.count("(") == body.count(")"), "C 模板圆括号不配平"


def test_fault_registers_covered():
    """HardFault 取证离不开这几个寄存器，少一个就定位不到"""
    hit = [r for r in REGS if r in TEXT]
    assert len(hit) >= 3, "只提到 %s 这几个故障寄存器，取证链不完整" % hit


def test_acceptance_checklist_has_items():
    """验收清单是照抄用的，写在代码块里逐条打勾，条数塌了说明被删"""
    have = sections()
    key = next((k for k in have if k.startswith("验收判据")), None)
    assert key, "缺验收判据节"
    body = have[key]
    boxes = re.findall(r"^\s*\[ \]", body, re.M)
    bullets = re.findall(r"^\s*(?:[-*]|\d+\.)\s+", body, re.M)
    n = max(len(boxes), len(bullets))
    assert n >= 6, "验收判据只有 %d 条" % n


def test_boundary_names_referrals():
    have = sections()
    key = next((k for k in have if "边界" in k or "安全" in k), None)
    assert key, "缺边界/安全节"
    body = have[key]
    hit = [t for t in ("embedded-debug-trees", "embedded-register-verify",
                       "embedded-code-reviewer") if t in body]
    assert hit, "边界节没点名转介对象"


def test_safety_warns_about_flashing():
    """要动真板，必须有擦写/断电风险提示"""
    assert re.search(r"擦除|烧录|Flash|断电", TEXT), "没有真机操作风险提示"
