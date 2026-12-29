# -*- coding: utf-8 -*-
"""选型计算测试：期望值全部手算或从权威公式推导，不读工具输出当断言源。"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "selection.py")

_spec = importlib.util.spec_from_file_location("sel", CLI)
sel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sel)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_electrical_freq_ti_eq1():
    """7 对极 3000rpm → 7×3000/60 = 350Hz。"""
    r = sel.electrical_freq(3000, 7)
    assert r["electrical_freq_Hz"] == pytest.approx(350.0)
    assert "SLLU335" in r["source"]


def test_kt_from_kv():
    """KV=1500 → Kt=60/(2π×1500)=0.0063662 Nm/A。"""
    r = sel.kt_ke_conversion(kv_rpm_v=1500)
    assert r["Kt_Nm_per_A"] == pytest.approx(60 / (2 * math.pi * 1500), rel=1e-6)
    assert r["KV_rpm_per_V"] == pytest.approx(1500.0, rel=1e-6)


def test_kt_ke_si_identity():
    """Kt=Ke 在 SI 制成立；反算 KV 应回到输入。"""
    kt = 0.0065
    r = sel.kt_ke_conversion(kt_nm_a=kt)
    assert r["Ke_Vs_per_rad"] == pytest.approx(kt)
    assert r["KV_rpm_per_V"] == pytest.approx(60 / (2 * math.pi * kt), rel=1e-6)


def test_bemf_measurement_ti_eq5():
    """E_PH=1000mV, T_E=0.001s → Ke=1000×0.001/√3=0.577350 mV/Hz。"""
    r = sel.bemf_from_measurement(1000, 0.001)
    assert r["Ke_mV_per_Hz"] == pytest.approx(1000 * 0.001 / math.sqrt(3), rel=1e-5)
    assert "Eq.5" in r["source"]


def test_inertia_reflection_and_ratio():
    """J_L=0.01, N=5 → 反射 0.01/25=0.0004；J_M=0.001 → ratio=0.4 <1 UNVERIFIED。"""
    r = sel.inertia_ratio(0.01, 0.001, 5)
    assert r["J_reflected"] == pytest.approx(0.0004)
    assert r["inertia_ratio"] == pytest.approx(0.4)
    assert r["verdict"]["status"] == "UNVERIFIED"


def test_inertia_ratio_high_fails():
    """J_L=0.02, J_M=0.001 → ratio=20 >10 → FAIL，不和稀泥。"""
    r = sel.inertia_ratio(0.02, 0.001)
    assert r["inertia_ratio"] == pytest.approx(20.0)
    assert r["verdict"]["status"] == "FAIL"


def test_stall_current_brushed_vs_bldc():
    """有刷 2A → 5-10 倍=10~20A；无刷 → UNVERIFIED 由控制器限流决定。"""
    a = sel.stall_current(2, "brushed")
    assert a["range_A"] == [10.0, 20.0]
    b = sel.stall_current(2, "bldc")
    assert b["verdict"]["status"] == "UNVERIFIED"
    assert b["stall_current_A"] is None


def test_mechanical_power():
    """T=0.1Nm, n=3000rpm → ω=2π×50=314.159rad/s → P=31.4159W。"""
    r = sel.power_torque_speed(0.1, 3000)
    assert r["omega_rad_s"] == pytest.approx(2 * math.pi * 50, rel=1e-6)
    assert r["P_mech_W"] == pytest.approx(0.1 * 2 * math.pi * 50, rel=1e-6)


def test_bad_input_fails_closed():
    d = run(["--calc", "elec-freq", "--rpm", "-1"], expect=1)
    assert "error" in d
