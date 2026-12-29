# -*- coding: utf-8 -*-
"""振铃分析测试：期望值按 TI SLPA010 公式手算 + 物理自洽性核对。

关键回归：SLPA010 PDF→文本转换时 L_P 分式丢了平方，
        按物理 LC 谐振复原后，两条 R_snub 公式必须自洽。
"""
import importlib.util
import json
import math
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "ringing.py")

_spec = importlib.util.spec_from_file_location("rg", CLI)
rg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rg)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_80_percent_voltage_margin():
    """25V 管允许 20V；22V 峰值 FAIL，利用率 88%。"""
    r = rg.voltage_margin(22, 25)
    assert r["allowed_V"] == pytest.approx(20.0)
    assert r["utilization_percent"] == pytest.approx(88.0)
    assert r["verdict"]["status"] == "FAIL"
    assert rg.voltage_margin(18, 25)["verdict"]["status"] == "PASS"


def test_parasitic_inductance_physical_definition():
    """Fp=100MHz, Cp=1nF → L=1/((2π×1e8)²×1e-9)=2.533nH。"""
    r = rg.parasitic_inductance(100e6, 1e-9)
    expected = 1 / ((2 * math.pi * 100e6) ** 2 * 1e-9)
    assert r["L_parasitic_H"] == pytest.approx(expected, rel=1e-9)
    assert r["L_parasitic_nH"] == pytest.approx(2.533, abs=0.001)


def test_snubber_two_formulas_agree():
    """关键自洽：R=1/(4πFP·CP) 必须等于 ½√(LP/CP)。"""
    fp, cp = 100e6, 1e-9
    r = rg.snubber_design(fp, cp)
    expected = 1 / (4 * math.pi * fp * cp)
    assert r["R_snub_ohm"] == pytest.approx(expected, abs=1e-4)  # 输出 round 4 位
    assert r["R_snub_alt_ohm"] == pytest.approx(r["R_snub_ohm"], abs=1e-9)
    assert r["C_snub_range_F"] == [pytest.approx(0.5e-9), pytest.approx(2e-9)]


def test_snubber_loss():
    """½×1nF×24²×20kHz = 5.76mW。"""
    r = rg.snubber_loss(1e-9, 24, 20000)
    assert r["P_snub_W"] == pytest.approx(0.00576, rel=1e-9)


def test_idrive_measured_tier():
    """TI SLVA714 实测档：10/20mA → 35/65/160MHz 全 <0 dBμV/m。"""
    r = rg.idrive_emi_reference(10)
    assert r["measured_tier"] == [10, 20]
    assert r["data"]["MHz35_dBuVm"] == "<0"
    assert r["verdict"]["status"] == "PASS"


def test_idrive_unmeasured_tier_unverified():
    """非实测档（如 33mA）→ UNVERIFIED，不外推。"""
    r = rg.idrive_emi_reference(33)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "nearest_measured_tier" in r


def test_bad_input_fails_closed():
    d = run(["--calc", "voltage-margin", "--v-peak", "-1", "--v-breakdown", "25"], expect=1)
    assert "error" in d
