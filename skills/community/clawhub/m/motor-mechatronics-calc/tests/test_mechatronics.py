# -*- coding: utf-8 -*-
"""motor-mechatronics-calc 回归测试。期望值全部按定义/公式手算，不读工具输出当断言源。"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "mechatronics.py")

_spec = importlib.util.spec_from_file_location("mech", CLI)
mech = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mech)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    assert "Traceback" not in out.stdout + out.stderr
    return json.loads(out.stdout)


# ---------------------------------------------------------------- 谐振
def test_resonance_double_inertia_hand_calculated():
    """Jm=Jl=1e-4、Ks=100：far=√(100/1e-4)/2π=159.155Hz；fr=far·√2=225.079Hz。"""
    r = mech.resonance(1e-4, 1e-4, 100)
    assert r["anti_resonance_Hz"] == pytest.approx(1000.0 / (2 * math.pi), rel=1e-12)
    assert r["resonance_Hz"] == pytest.approx(1000.0 * math.sqrt(2) / (2 * math.pi), rel=1e-12)
    assert r["ratio_fr_over_far"] == pytest.approx(math.sqrt(2), abs=1e-6)


def test_resonance_identity_fr_squared_minus_far_squared():
    """恒等式 fr² − far² = Ks/Jm（与负载无关的那一项）。"""
    r = mech.resonance(3e-4, 1.2e-3, 2500)
    assert r["resonance_Hz"] ** 2 - r["anti_resonance_Hz"] ** 2 == pytest.approx(
        2500 / 3e-4 / (2 * math.pi) ** 2, rel=1e-9)


def test_resonance_bandwidth_verdict_stays_unverified():
    """1/3 反谐振是经验口径，不能标 PASS 当标准。"""
    assert mech.resonance(1e-4, 1e-4, 100)["verdict"]["status"] == "UNVERIFIED"


# ---------------------------------------------------------------- 陷波器
def test_notch_bilinear_coefficients_hand_calculated():
    """f=50Hz、Ts=1ms、ζz=0.1、ζp=0.707：ωn=314.159、c=2000。
    num(z)：z² 系数 4e6+62.832·2000+98696，z 系数 2·98696−2·4e6，常数 4e6−62.832·2000+98696；
    den(z) 同法（ζp）；再按 a0 归一。"""
    r = mech.notch(50, 1e-3, 0.1, 0.707)
    wn = 2 * math.pi * 50
    c = 2000.0
    n1, m1 = 2 * 0.1 * wn, 2 * 0.707 * wn
    num = [c * c + n1 * c + wn * wn, 2 * wn * wn - 2 * c * c, c * c - n1 * c + wn * wn]
    den = [c * c + m1 * c + wn * wn, 2 * wn * wn - 2 * c * c, c * c - m1 * c + wn * wn]
    assert r["discrete_bilinear"]["b"] == pytest.approx([v / den[0] for v in num], rel=1e-9)
    assert r["discrete_bilinear"]["a"] == pytest.approx([1.0, den[1] / den[0], den[2] / den[0]], rel=1e-9)


def test_notch_depth_is_zeta_ratio():
    """连续域在 ωn 处 |N(jωn)| = ζz/ζp = 0.1/0.707 = 0.1414。"""
    r = mech.notch(225, 50e-6, 0.1, 0.707)
    assert r["depth_at_wn_linear"] == pytest.approx(0.1 / 0.707, abs=1e-6)


def test_notch_above_nyquist_rejected():
    with pytest.raises(ValueError):
        mech.notch(30000, 1e-3)          # 奈奎斯特 500Hz


def test_notch_dc_gain_is_unity():
    """陷波器在 z=1（直流）处增益必须为 1，否则会改变低频闭环。"""
    r = mech.notch(225, 50e-6)["discrete_bilinear"]
    b, a = r["b"], r["a"]
    assert sum(b) / sum(a) == pytest.approx(1.0, rel=1e-12)


# ---------------------------------------------------------------- 编码器
def test_encoder_resolution_hand_calculated():
    """2500 线×4 倍频 = 10000 CPR：角度 0.036°；1ms 窗 M 法分辨率 60/(10000·0.001)=6rpm；
    3000rpm 时每窗 500 脉冲、量化 0.2%；4 对极电角度分辨率 0.144°。"""
    r = mech.encoder_resolution(2500, 4, 1e-3, 3000, 4)
    assert r["angle_resolution_deg"] == pytest.approx(0.036)
    assert r["electrical_angle_resolution_deg"] == pytest.approx(0.144)
    assert r["speed_resolution_rpm_Mmethod"] == pytest.approx(6.0)
    assert r["pulses_per_window_at_max_rpm"] == pytest.approx(500.0)
    assert r["speed_quantization_percent_at_max_rpm"] == pytest.approx(0.2)


def test_encoder_mult_must_be_valid():
    with pytest.raises(ValueError):
        mech.encoder_resolution(2500, 3)


# ---------------------------------------------------------------- 霍尔 / 对齐 / 极对数
def test_hall_table_six_states_and_lookup():
    t = mech.hall_table()
    assert [x["hall"] for x in t["table"]] == ["101", "100", "110", "010", "011", "001"]
    assert [x["center_deg"] for x in t["table"]] == [30, 90, 150, 210, 270, 330]
    s = mech.hall_table("100")["state"]
    assert s["elec_angle_from_deg"] == 60 and s["center_deg"] == 90


def test_hall_illegal_states_rejected():
    for st in (0, 7):
        with pytest.raises(ValueError):
            mech.hall_table(st)


def test_align_offset_electrical_angle_hand_calculated():
    """对齐读数 100、CPR=4000、7 对极；运行读数 1100 → 机械 90° → 电角度 630 mod 360 = 270°。"""
    r = mech.align_offset(100, 4000, 7, enc_now=1100)
    assert r["offset_deg_mech"] == pytest.approx(9.0)
    assert r["mech_angle_deg_now"] == pytest.approx(90.0)
    assert r["elec_angle_deg_now"] == pytest.approx(270.0)


def test_pole_pairs_from_hall_and_bemf():
    assert mech.pole_pairs_count(hall_edges=42)["pole_pairs"] == 7
    assert mech.pole_pairs_count(bemf_cycles=7)["pole_pairs"] == 7
    r = mech.pole_pairs_count(hall_edges=42, bemf_cycles=7)
    assert r["consistent"] is True
    assert mech.pole_pairs_count(hall_edges=42, bemf_cycles=8)["pole_pairs"] is None


def test_pole_pairs_edges_not_multiple_of_six_rejected():
    with pytest.raises(ValueError):
        mech.pole_pairs_count(hall_edges=40)


# ---------------------------------------------------------------- CLI
@pytest.mark.parametrize("args", [
    ["--calc", "resonance", "--j-motor", "1e-4", "--j-load", "1e-4", "--k-shaft", "100"],
    ["--calc", "notch", "--f-notch", "225", "--ts", "0.001"],
    ["--calc", "encoder-res", "--ppr", "2500", "--mult", "4", "--ts-s", "0.001"],
    ["--calc", "hall-table"],
    ["--calc", "align-offset", "--enc-align", "100", "--cpr", "4000", "--pole-pairs", "7"],
    ["--calc", "pole-pairs", "--hall-edges", "42"],
])
def test_cli_every_entry_runs(args):
    r = run(args)
    assert "error" not in r and r["schema"] == 1


@pytest.mark.parametrize("args", [
    ["--calc", "resonance"],
    ["--calc", "notch"],
    ["--calc", "encoder-res"],
    ["--calc", "align-offset", "--enc-align", "100", "--cpr", "4000"],
    ["--calc", "pole-pairs"],
    ["--calc", "resonance", "--j-motor", "-1", "--j-load", "1e-4", "--k-shaft", "100"],
])
def test_cli_missing_or_bad_input_fails_closed(args):
    d = run(args, expect=1)
    assert "error" in d
