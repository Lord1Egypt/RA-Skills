# -*- coding: utf-8 -*-
"""功率级选型计算回归测试。

期望值全部按权威公式手算，不读工具输出当断言源：
  Rb = Vdc²/Pmax；Tmin = 四段延迟之和；Vds 需 ≥ (Vbus+尖峰)×1.2
"""
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import powerstage_calc as ps  # noqa: E402  （sys.path 已前置 scripts/）


def test_brake_resistor_formula():
    """48V/200W → Rb = 2304/200 = 11.52Ω。"""
    r = ps.brake_resistor(48, 200)
    assert r["Rb_ohm"] == pytest.approx(11.52, rel=1e-9)
    assert r["peak_current_A"] == pytest.approx(48 / 11.52, abs=0.001)  # 输出按3位小数取整
    assert "Q17" in r["source"]


def test_brake_resistor_chop_uses_ov_trip_not_vbus():
    """'下调20~30V'是相对过压阈值(1.2×Vbus)，不是相对额定母线。"""
    r = ps.brake_resistor(310, 2000, 25)
    assert r["ov_trip_reference_V"] == pytest.approx(372.0, rel=1e-9)
    assert r["chop_on_voltage_V"] == pytest.approx(347.0, rel=1e-9)
    assert r["chop_on_voltage_V"] != pytest.approx(310 - 25)


def test_brake_resistor_rejects_chop_below_bus():
    """开启电压 1.2×Vdc−delta ≤ Vdc（如 48V 下调 25V）→ 拒绝，防制动电阻持续导通。"""
    r = ps.brake_resistor(48, 200, 25)
    assert "error" in r and r["chop_on_voltage_V"] == pytest.approx(32.6)


def test_brake_resistor_rejects_bad_input():
    assert "error" in ps.brake_resistor(0, 200)
    assert "error" in ps.brake_resistor(48, -1)


def test_sampling_window_sum():
    """500+200+800+300 = 1800 ns = 1.8µs；无实测窗口时只能 UNVERIFIED。"""
    r = ps.sampling_window(500, 200, 800, 300)
    assert r["Tmin_ns"] == 1800
    assert r["Tmin_us"] == pytest.approx(1.8)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert ps.sampling_window(500, 200, 800, 300, window_ns=2500)["verdict"]["status"] == "PASS"
    assert ps.sampling_window(500, 200, 800, 300, window_ns=1500)["verdict"]["status"] == "FAIL"


def test_sampling_window_rejects_negative():
    assert "error" in ps.sampling_window(-1, 200, 800, 300)


def test_vds_margin_pass():
    """母线48V+尖峰20V：min_required_V=68V（不含裕量），含 1.2 裕量门限 required_with_margin_V=81.6V；100V器件 PASS。"""
    r = ps.mosfet_vds_margin(48, 20, 100)
    assert r["min_required_V"] == pytest.approx(68.0)
    assert r["required_with_margin_V"] == pytest.approx(81.6)
    assert r["suggested_tier_V"] == 100
    assert r["verdict"]["status"] == "PASS"


def test_vds_margin_fail():
    """60V器件 < 81.6V 需求 → FAIL，不放水。"""
    r = ps.mosfet_vds_margin(48, 20, 60)
    assert r["verdict"]["status"] == "FAIL"


def test_vds_missing_device_is_unverified():
    """没给器件耐压 → UNVERIFIED，不默认推荐具体型号当结论。"""
    r = ps.mosfet_vds_margin(48, 20)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert r["suggested_tier_V"] == 100  # 参考档位可以给，但不下判定


def test_bus_cap_no_invented_value():
    """缺 ΔV_allow/ESR → UNVERIFIED，不编容值。"""
    r = ps.bus_cap_ripple(5, 20000)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "ΔV_allow" in r["required_input"][0]


def test_every_output_has_source_or_error():
    """每条成功输出必须带 source——无出处的结论不许出。"""
    outputs = [
        ps.brake_resistor(48, 200),
        ps.sampling_window(500, 200, 800, 300),
        ps.mosfet_vds_margin(48, 20, 100),
        ps.bus_cap_ripple(5, 20000),
    ]
    for o in outputs:
        assert "source" in o, "输出缺 source: %s" % list(o.keys())


# ---------------------------------------------------------------- v1.1.1 CLI 绑定契约
# 2026-12-09：以上 10 项全部测 core 函数，CLI 层一条没测，_check_positive 误拦漏网。
import json
import subprocess

CLI = os.path.join(ROOT, "scripts", "powerstage_calc.py")

OFFICIAL_EXAMPLES = [
    ["--calc", "brake-resistor", "--vdc", "310", "--pmax", "2000", "--chop-delta", "25"],
    ["--calc", "sampling-window", "--deadtime-ns", "500", "--driver-delay-ns", "200",
     "--opamp-settle-ns", "800", "--adc-hold-ns", "300"],
    ["--calc", "vds-margin", "--vdc", "48", "--spike", "20", "--vds", "100"],
    ["--calc", "bus-cap", "--i-ripple", "5", "--freq", "20000"],
]


@pytest.mark.parametrize("args", OFFICIAL_EXAMPLES)
def test_official_cli_examples_exit_zero(args):
    """回归：_check_positive 曾把默认 0 的 i-ripple/freq 做全局正性校验，
    除 bus-cap 外三个官方示例一律被误拦 exit 1（--i-ripple 必须为正（收到 0））。"""
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
    assert "error" not in json.loads(out.stdout)


def test_bad_vdc_still_fails_closed():
    """护栏键列表收敛后不能放松：vdc=0 仍必须被拒。"""
    out = subprocess.run([sys.executable, CLI, "--calc", "brake-resistor",
                          "--vdc", "0", "--pmax", "200"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 1
    assert "error" in json.loads(out.stdout)


# ---------------------------------------------------------------- v1.2.0 bus-cap 实算与两相电流重构
# 2026-12-09：bus-cap 给足输入仍只回 UNVERIFIED（半成品）；电流重构无计算入口
def test_bus_cap_solves_capacitance():
    """C = Ipp/(8·f·ΔV)：5A、20kHz、ΔV=1V、ESR=0 → 31.25µF；给足 --esr 才 PASS。"""
    r = ps.bus_cap_ripple(5, 20000, dv_allow=1.0, esr_ohm=0.0)
    assert r["C_min_F"] == pytest.approx(5 / (8 * 20000 * 1.0), rel=1e-12)
    assert r["C_min_uF"] == pytest.approx(31.25)
    assert r["verdict"]["status"] == "PASS"


def test_bus_cap_missing_esr_is_unverified():
    """缺 ESR 不得静默按 0Ω 报 PASS：只给 ESR=0 下限并记 UNVERIFIED。"""
    r = ps.bus_cap_ripple(5, 20000, dv_allow=1.0)
    assert r["C_min_uF"] == pytest.approx(31.25)
    assert r["esr_assumed_zero"] is True
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "ESR" in r["verdict"]["reason"]


def test_bus_cap_esr_eats_ripple_budget():
    """ESR=0.1Ω 先占 5×0.1=0.5V，电容只剩 0.5V 预算 → C=62.5µF；ESR 上限 = ΔV/I = 0.2Ω。"""
    r = ps.bus_cap_ripple(5, 20000, dv_allow=1.0, esr_ohm=0.1)
    assert r["dv_esr_V"] == pytest.approx(0.5)
    assert r["C_min_uF"] == pytest.approx(62.5)
    assert r["esr_max_ohm"] == pytest.approx(0.2)


def test_bus_cap_esr_over_budget_fails_closed():
    d = ps.bus_cap_ripple(5, 20000, dv_allow=1.0, esr_ohm=0.3)
    assert "error" in d


def test_bus_cap_without_dv_stays_unverified():
    """不给 --dv-allow 仍然不拍脑袋给容值。"""
    r = ps.bus_cap_ripple(5, 20000)
    assert r["verdict"]["status"] == "UNVERIFIED" and "C_min_F" not in r


def test_current_recon_kcl_clarke_park():
    """ia=0、ib=1 → ic=−1；iβ=(1−(−1))/√3=1.154701；θ=90° → id=1.154701、iq=0。"""
    r = ps.current_recon(0, 1, 90.0)
    assert r["phase_currents_A"] == {"ia": 0.0, "ib": 1.0, "ic": -1.0}
    assert r["alpha_beta_A"]["i_alpha"] == pytest.approx(0.0, abs=1e-9)
    assert r["alpha_beta_A"]["i_beta"] == pytest.approx(2 / math.sqrt(3), abs=1e-6)
    assert r["dq_A"]["id"] == pytest.approx(2 / math.sqrt(3), abs=1e-6)
    assert r["dq_A"]["iq"] == pytest.approx(0.0, abs=1e-9)


def test_current_recon_zero_offset_removed():
    """ia=1.01 带零偏 0.01 → 1.0；θ=0° → id=1.0。"""
    r = ps.current_recon(1.01, -0.5, 0.0, offset_a=0.01)
    assert r["phase_currents_A"]["ia"] == pytest.approx(1.0)
    assert r["dq_A"]["id"] == pytest.approx(1.0)
    assert r["phase_currents_A"]["ic"] == pytest.approx(-0.5)


def test_current_recon_three_phase_sum_check():
    """给了实测 ic 时做三相和校验：残差 0.5A → UNVERIFIED；残差 0 → PASS。"""
    bad = ps.current_recon(1, -0.5, None, ic=0.0)
    assert bad["three_phase_sum_A"] == pytest.approx(0.5)
    assert bad["zero_offset_check"]["status"] == "UNVERIFIED"
    ok = ps.current_recon(1, -0.5, None, ic=-0.5)
    assert ok["zero_offset_check"]["status"] == "PASS"


def test_cli_bus_cap_and_current_recon():
    for args in (["--calc", "bus-cap", "--i-ripple", "5", "--freq", "20000", "--dv-allow", "1"],
                 ["--calc", "current-recon", "--ia", "0", "--ib", "1", "--theta-el", "90"]):
        out = subprocess.run([sys.executable, CLI] + args, capture_output=True, text=True, encoding="utf-8")
        assert out.returncode == 0, out.stdout + out.stderr
        assert "error" not in json.loads(out.stdout)


def test_sampling_window_missing_inputs_unverified():
    """缺任何一项采样时序输入 → UNVERIFIED，不能拿 0 当读数给出 PASS。"""
    r = ps.sampling_window(500, 0, 800, 300)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "--driver-delay-ns" in r["required_input"]
    assert r["Tmin_ns"] is None


def test_vds_margin_missing_spike_unverified():
    """缺 --spike 不再按 0V 给 PASS：必须 UNVERIFIED 并列出所缺输入。"""
    r = ps.mosfet_vds_margin(48, None, 100)
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "suggested_tier_V" in r and r["suggested_tier_V"] is None
