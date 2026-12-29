# -*- coding: utf-8 -*-
"""参数辨识技能自包含测试（不依赖 motor-pid-tuner CLI）。"""
import json
import math
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "identify.py")


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_preset_2207_values():
    """手算核对：psi_f = Kt/(1.5·pole_pairs) = 0.0065/10.5。"""
    r = run(["--mode", "preset", "--preset-name", "2207-1500KV"])["preset"]
    assert r["Rs"] == pytest.approx(0.052)
    assert r["Ls"] == pytest.approx(8.5e-6)
    assert r["Kt"] == pytest.approx(0.0065)
    assert r["psi_f"] == pytest.approx(0.0065 / (1.5 * 7), abs=1e-8)


def test_preset_count_is_ten():
    r = run(["--mode", "preset"])["preset"]
    assert r["count"] == 10
    assert len(r["available_presets"]) == 10


def test_preset_unknown_reports_available():
    d = run(["--mode", "preset", "--preset-name", "NOPE"])["preset"]
    assert "error" in d and "available" in d
    assert "2207-1500KV" in d["available"]


def test_tempcomp_output_structure():
    r = run(["--mode", "tempcomp", "--rs", "0.052", "--ls", "8.5e-6",
             "--psi-f", "0.000619", "--bw", "1000"])["tempcomp"]
    assert r  # 非空；具体补偿值由函数按磁钢类型推导


def test_missing_required_param_fails():
    d = run(["--mode", "sensitivity"], expect=1)
    assert "error" in d


# ---------------------------------------------------------------- v1.1.1 CLI 绑定契约
# 2026-12-09：sensitivity/validate 正常路径此前一条测试都没有，两处参数错位漏网。
def test_sensitivity_official_example_no_crash():
    """回归：旧 CLI 多传 args.bw（core 只收 3 参）且 base_params 缺 "bw" 键
    （函数内 base_params["bw"] 会 KeyError）。"""
    r = run(["--mode", "sensitivity", "--rs", "0.052", "--ls", "8.5e-6",
             "--j", "0.001", "--kt", "0.0065", "--bw", "1000"])["sensitivity"]
    assert r["base_bandwidth_hz"] == pytest.approx(1000.0)
    assert r["results"]


def test_sensitivity_current_loop_rs_only_moves_ki():
    """手算：电流环 Kp=Ls·ωc 与 Rs 无关，Ki=Rs·ωc；Rs ±30% → Ki ±30%、Kp 0%。"""
    rows = run(["--mode", "sensitivity", "--rs", "0.052", "--ls", "8.5e-6",
                "--j", "0.001", "--kt", "0.0065", "--bw", "1000"])["sensitivity"]["results"]
    rs_rows = [x for x in rows if x["param"] == "Rs"]
    assert len(rs_rows) == 2
    assert {round(x["Kp_deviation_pct"], 4) for x in rs_rows} == {0.0}
    assert {round(x["Ki_deviation_pct"], 4) for x in rs_rows} == {-30.0, 30.0}


def test_validate_binding_pole_pairs_bw_pwm_freq():
    """回归：旧 CLI 把 bw→pole_pairs、pwm_freq→bw、pole_pairs→pwm_freq 传，
    exit 0 不崩溃但所有校验结论全错。正确绑定下三条范围检查逐字出现。"""
    r = run(["--mode", "validate", "--rs", "0.052", "--ls", "8.5e-6",
             "--j", "0.001", "--kt", "0.0065", "--bw", "1000",
             "--pwm-freq", "20", "--pole-pairs", "7"])["validate"]
    checks = r["passed_checks"]
    assert "pole_pairs = 7 : 范围正常" in checks
    assert "bw = 1000.0 Hz: 范围正常" in checks
    assert "pwm_freq = 20.0 kHz: 范围正常" in checks
    assert "PWM频率/带宽 = 20.0 >= 20: 充足" in checks


# ---------------------------------------------------------------- v1.2.0 真·辨识计算
# 2026-12-09：人设声称"离线注入/在线 RLS"，此前没有任何一项由测量值到参数的计算
def test_rs_measure_y_and_temperature_scaling():
    """Y 接 2V/5A → R_term=0.4Ω、Rs=0.2Ω；60°C 折算回 25°C：0.2/(1+0.00393×35)=0.175816。"""
    r = run(["--mode", "rs-measure", "--v-dc", "2", "--i-dc", "5", "--conn", "y", "--temp-c", "60"])["rs_measure"]
    assert r["R_terminal_ohm"] == pytest.approx(0.4)
    assert r["Rs_measured_ohm"] == pytest.approx(0.2)
    assert r["Rs_at_ref_temp_ohm"] == pytest.approx(0.2 / (1 + 0.00393 * 35), abs=1e-6)


def test_rs_measure_delta_is_three_halves():
    """Δ 接两端之间是 Rs∥2Rs = (2/3)Rs → Rs = 1.5·R_term。"""
    r = run(["--mode", "rs-measure", "--v-dc", "2", "--i-dc", "5", "--conn", "delta"])["rs_measure"]
    assert r["Rs_measured_ohm"] == pytest.approx(0.6)


def test_ls_measure_impedance_triangle():
    """|Z|=2Ω、Rs=0.5Ω → X=√(4−0.25)=1.936492；L=X/(2π·1000)=3.08202e-4 H。"""
    r = run(["--mode", "ls-measure", "--v-rms", "2", "--i-rms", "1", "--f-hz", "1000", "--rs", "0.5"])["ls_measure"]
    assert r["X_ohm"] == pytest.approx(math.sqrt(3.75), rel=1e-6)
    assert r["L_H"] == pytest.approx(math.sqrt(3.75) / (2 * math.pi * 1000), rel=1e-9)
    assert r["phase_deg"] == pytest.approx(math.degrees(math.atan2(math.sqrt(3.75), 0.5)), abs=1e-3)


def test_ls_measure_invalid_when_impedance_below_rs():
    """|Z| ≤ Rs 是无效测量（电压太低/频率太低），必须报错不给结果。"""
    d = run(["--mode", "ls-measure", "--v-rms", "0.4", "--i-rms", "1", "--f-hz", "1000", "--rs", "0.5"], expect=1)
    assert "error" in d


def test_flux_measure_faraday():
    """线反电动势 1Vpp、电周期 1ms：Vph_pk=1/2/√3，ωe=2π/0.001 → ψf=4.59441e-5 Wb。"""
    r = run(["--mode", "flux-measure", "--v-line-pp", "1", "--t-elec", "0.001"])["flux_measure"]
    assert r["psi_f_Wb"] == pytest.approx((1 / 2 / math.sqrt(3)) / (2 * math.pi / 0.001), rel=1e-9)


def test_inertia_measure_net_torque():
    """Kt·I=0.013Nm，扣摩擦 0.001 → 净 0.012Nm；1000rpm/0.5s：Δω=104.7198 → J=5.72958e-5。"""
    r = run(["--mode", "inertia-measure", "--kt", "0.0065", "--current", "2",
             "--rpm-change", "1000", "--time-s", "0.5", "--friction-torque", "0.001"])["inertia_measure"]
    assert r["J_kg_m2"] == pytest.approx(0.012 * 0.5 / (2 * math.pi * 1000 / 60), rel=1e-9)
    assert r["T_friction_Nm"] == pytest.approx(0.001)


def test_rls_forgetting_memory_length():
    """N≈1/(1−λ)：Ts=50µs、记忆窗 0.5s → N=10000、λ=0.9999；λ=0.99 → N=100。"""
    a = run(["--mode", "rls", "--ts", "50e-6", "--memory-s", "0.5"])["rls"]
    assert a["effective_memory_samples"] == pytest.approx(10000.0)
    assert a["lambda"] == pytest.approx(0.9999, abs=1e-8)
    b = run(["--mode", "rls", "--ts", "50e-6", "--lam", "0.99"])["rls"]
    assert b["effective_memory_samples"] == pytest.approx(100.0)
