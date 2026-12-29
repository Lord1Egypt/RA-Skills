# -*- coding: utf-8 -*-
"""效率地图测试：期望值按公开公式手算 + 物理趋势核对。

公开算例参数（15kW SPMSM）：Rs=8mΩ, ψf=0.12Wb, L=0.08mH, 4极, 48V, 6000rpm。
不依赖任何第三方数据集。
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
CLI = os.path.join(ROOT, "scripts", "effmap.py")

_spec = importlib.util.spec_from_file_location("ef", CLI)
ef = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ef)

RS, PSI, L, PP = 0.008, 0.12, 0.00008, 4


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_single_point_hand_calculated():
    """铜损 P_cu=1.5·Rs·iq²，iq=T/(1.5·ψf)；T=100Nm → iq=555.6A → P_cu≈3704W。"""
    r = ef.losses_at_point(3000, 100, RS, PSI, L, PP, B_gap=1.0)
    iq = 100 / (1.5 * PSI)
    assert r["iq_A"] == pytest.approx(iq, rel=1e-6)
    assert r["P_cu_W"] == pytest.approx(1.5 * RS * iq ** 2, rel=1e-6)
    assert r["P_out_W"] == pytest.approx(100 * 2 * math.pi * 3000 / 60, rel=1e-6)


def test_zero_torque_is_none_not_zero():
    """空载无有效输出，效率应为 None（NA），不是 0%。"""
    r = ef.losses_at_point(3000, 0, RS, PSI, L, PP)
    assert r["eta_percent"] is None


def test_map_nature_is_estimated():
    r = ef.build_map(RS, PSI, L, PP, (1000, 6000), (0, 100), 5, B_gap=1.0)
    assert r["nature"] == "ESTIMATED"
    assert "非台架实测" in r["warning"]
    assert len(r["eta_grid_percent"]) == 5


def test_physical_trend_copper_dominates_low_speed():
    """低速大转矩铜损主导：1000rpm 下 25Nm 效率 < 100Nm? 反例验证铜损随 T²。"""
    a = ef.losses_at_point(1000, 25, RS, PSI, L, PP, B_gap=1.0)
    b = ef.losses_at_point(1000, 100, RS, PSI, L, PP, B_gap=1.0)
    assert b["P_cu_W"] == pytest.approx(16 * a["P_cu_W"], rel=1e-6)  # 电流 4 倍 → 铜损 16 倍
    assert a["eta_percent"] > b["eta_percent"]


def test_peak_in_reasonable_range():
    """公开算例参数下峰值效率应在 85~99%（车用 PMSM 典型）。"""
    r = ef.build_map(RS, PSI, L, PP, (1000, 6000), (0, 100), 5, B_gap=1.0)
    assert 85 < r["peak_efficiency"]["eta_percent"] < 99


def test_own_csv_measured_path():
    """用户自有实测数据：效率列与功率列两种格式都支持。"""
    text = "rpm,torque,eta\n1000,10,88\n2000,20,92\n3000,30,94\n"
    r = ef.from_own_csv(text)
    assert r["nature"] == "USER_PROVIDED_MEASURED"
    assert r["point_count"] == 3
    assert r["peak"]["eta_percent"] == 94.0
    text2 = "rpm,tq,pin,pout\n1000,10,1000,880\n2000,20,2000,1840\n3000,30,3000,2820\n"
    r2 = ef.from_own_csv(text2)
    assert r2["points"][0]["eta_percent"] == pytest.approx(88.0)


def test_bad_input_fails_closed():
    d = run(["--mode", "estimate", "--rs", "-1", "--psi-f", str(PSI),
             "--L", str(L), "--pole-pairs", str(PP), "--rpm-range", "1000", "6000",
             "--torque-range", "0", "100"], expect=1)
    assert "error" in d


# ---------------------------------------------------------------- v1.1.0 可运行域校验
# 2026-12-09：此前不校验电压/电流极限，6000rpm/100Nm 点手算需母线 524.6V 仍照给效率值
EST = ["--mode", "estimate", "--rs", str(RS), "--psi-f", str(PSI), "--L", str(L),
       "--pole-pairs", str(PP), "--rpm-range", "1000", "6000", "--torque-range", "0", "100", "--points", "3"]


def test_high_speed_high_torque_is_unreachable_at_400v():
    """6000rpm、100Nm：iq=100/(1.5·0.12)=138.9A，|v|≈sqrt((ωe·L·iq)²+(ωe·ψf+Rs·iq)²)=302.9V
    > 400/√3=230.9V → id=0 控制到不了，eta 必须是 null 且 reachable=false。"""
    r = run(EST + ["--vbus", "400"])
    cells = r["cells"]
    assert cells[2][2]["reachable"] is False
    assert cells[2][2]["eta_percent"] is None
    assert r["eta_grid_percent"][2][2] is None
    we = 4 * 2 * math.pi * 6000 / 60
    iq = 100 / (1.5 * PSI)
    v_need = math.hypot(we * L * iq, RS * iq + we * PSI)
    assert cells[2][2]["Vdq_amplitude_V"] == pytest.approx(v_need, abs=0.01)
    assert v_need > 400 / math.sqrt(3)


def test_peak_efficiency_excludes_unreachable_cells():
    """峰值效率只能在可达格里选：400V 下 6000rpm 行全不可达，峰值不应落在 6000rpm。"""
    r = run(EST + ["--vbus", "400"])
    assert r["peak_efficiency"]["rpm"] != 6000.0
    assert r["operating_envelope"]["checked"] is True
    assert r["operating_envelope"]["unreachable_cells"] == 3


def test_current_limit_marks_cells():
    """Imax=50A、iq=T/(1.5·ψf)=T/0.18：10Nm → 55.6A 超限不可达；5Nm → 27.8A 可达。"""
    r = run(["--mode", "estimate", "--rs", str(RS), "--psi-f", str(PSI), "--L", str(L),
             "--pole-pairs", str(PP), "--rpm-range", "1000", "6000", "--torque-range", "0", "10",
             "--points", "3", "--imax", "50"])
    assert r["cells"][0][2]["reachable"] is False
    assert "电流极限" in r["cells"][0][2]["unreachable_reason"]
    assert r["cells"][0][1]["reachable"] is True


def test_without_limits_envelope_is_not_checked():
    """不给 --vbus/--imax 时行为与旧版一致，但必须显式声明"未校验可运行域"。"""
    r = run(EST)
    assert r["operating_envelope"]["checked"] is False
    assert "reachable" not in r["cells"][2][2]
    assert r["eta_grid_percent"][2][1] is not None


def test_invalid_limits_fail_closed():
    for extra in (["--vbus", "0"], ["--imax", "-1"]):
        d = run(EST + extra, expect=1)
        assert "error" in d
