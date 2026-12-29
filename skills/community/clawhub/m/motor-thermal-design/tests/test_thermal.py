# -*- coding: utf-8 -*-
"""热设计测试：期望值全部来自 TI DRV8962 数据手册公开算例，手算核对。

手册算例：VM=24V, IL=3A, Rds=53mΩ, Vd=1V, tD=300ns, tRF=70ns, f=20kHz
  P_cond = 0.053×9 = 0.477 W
  P_sw   = [(2×1×300e-9)+(24×70e-9)]×3×20000 = 1.9e-6×3×20000 = 0.114 W
           （手册把 tD 算进两项 → 0.1368W，本实现按手册原式）
  P_HB   = 0.614 W（手册值）
  P_TOT  = 4×0.614+0.096 = 2.552 W（手册值）
  Tj     = 25+2.552×22.2 = 81.654°C（手册 81.7°C）
"""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "thermal.py")

_spec = importlib.util.spec_from_file_location("th", CLI)
th = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(th)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_half_bridge_matches_ti_datasheet():
    """TI 手册算例 P_HB=0.614W。"""
    r = th.half_bridge_loss(3, 0.053, 1.0, 300, 24, 70, 20)
    assert r["P_cond_W"] == pytest.approx(0.477, abs=1e-6)
    assert r["P_HB_W"] == pytest.approx(0.614, abs=0.001)
    assert "DRV8962" in r["source"]


def test_total_loss_matches_ti_datasheet():
    """4 半桥 + 静态功耗 → 2.552W。"""
    r = th.total_loss(4, 0.614, 0.096)
    assert r["P_TOT_W"] == pytest.approx(2.552, abs=1e-6)


def test_junction_temp_matches_ti_datasheet():
    """Tj = 25 + 2.552×22.2 = 81.654°C（手册 81.7°C）。"""
    r = th.junction_temp(2.552, 25, 22.2, 150)
    assert r["Tj_C"] == pytest.approx(81.654, abs=0.001)
    assert r["verdict"]["status"] == "PASS"
    assert r["margin_C"] == pytest.approx(68.346, abs=0.001)


def test_junction_temp_fail_when_over_limit():
    """超结温上限必须 FAIL，不能和稀泥。"""
    r = th.junction_temp(10, 25, 20, 150)
    assert r["Tj_C"] == pytest.approx(225.0)
    assert r["verdict"]["status"] == "FAIL"


def test_theta_ja_sensitivity():
    """同功耗下 θJA 加倍 → 温升加倍（线性关系）。"""
    a = th.junction_temp(2, 25, 10)
    b = th.junction_temp(2, 25, 20)
    assert (b["Tj_C"] - 25) == pytest.approx(2 * (a["Tj_C"] - 25))


def test_reverse_recovery_formula():
    """E_RR = VIN×IL×tRR + VIN×QRR（TI SLYY193 Eq.4）。"""
    r = th.reverse_recovery_loss(24, 3, 50, 1e-7)
    assert r["E_RR_J"] == pytest.approx(24 * 3 * 50e-9 + 24 * 1e-7, rel=1e-6)
    assert "SLYY193" in r["source"]


def test_bad_input_fails_closed():
    d = run(["--calc", "junction-temp", "--p-tot", "-1", "--theta-ja", "22"], expect=1)
    assert "error" in d
