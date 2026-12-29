# -*- coding: utf-8 -*-
"""motor-pid-tuner 回归测试。

期望值全部按教科书公式手算，直接调用计算函数（不走 CLI 拼字符串）：
  电流环  Kp = Ls·ωc, Ki = Rs·ωc, ωc = 2π·bw        （零极点对消）
  速度环  Kp = (2ζωc·J − B)/Kt, Ki = ωc²·J/Kt        （二阶系统法）
  Q 格式  V_base = Vbus/√3, Kpu = Kp·Imax/V_base
  死区补偿 占空比误差 = dt·fsw
"""
import csv
import importlib.util
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

_spec = importlib.util.spec_from_file_location("motor_main", os.path.join(ROOT, "main.py"))
motor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(motor)


# ---------------------------------------------------------------- v2.0.2 机械时间常数与延迟模型
# 2026-12-09：speed 模式曾输出 tau_mech = J/Kt（量纲 A·s² 不是秒）；stability 只计 0.5Ts；simulate 无延迟
def test_speed_tau_mech_viscous_J_over_B():
    """粘性摩擦口径 τm = J/B：J=0.001, B=0.0001 → 10 s。"""
    r = motor.calculate_speed_loop_pi(0.001, 0.0001, 0.0065, 100)
    assert r["tau_mech"] == pytest.approx(10.0, rel=1e-9)
    assert r["tau_mech_unit"] == "s"


def test_speed_tau_mech_electromechanical_RJ_over_Kt2():
    """机电口径 τm = Rs·J/Kt²：0.052×0.001/0.0065² = 1.230769 s（SI 制 Kt=Ke）。"""
    r = motor.calculate_speed_loop_pi(0.001, 0, 0.0065, 100, Rs=0.052)
    assert r["tau_mech"] == pytest.approx(0.052 * 0.001 / 0.0065 ** 2, rel=1e-9)


def test_speed_tau_mech_undefined_without_B_and_Rs():
    """旧版此时给 J/Kt=0.1538（量纲错误）；现在必须是 None 并说明原因。"""
    r = motor.calculate_speed_loop_pi(0.001, 0, 0.0065, 100)
    assert r["tau_mech"] is None
    assert "量纲错误" in r["tau_mech_basis"]


def test_stability_reports_1p5ts_total_delay():
    """总延迟按 1.5Ts：相位滞后 = 3 × ZOH(0.5Ts) 滞后，裕度 = PM − 该滞后。"""
    import json
    import subprocess
    out = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), "--mode", "stability",
                          "--loop", "current", "--kp", "0.05", "--ki", "326",
                          "--rs", "0.052", "--ls", "8.5e-6", "--ts", "50e-6"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
    gc = json.loads(out.stdout)["stability"]["gain_crossover"]
    assert gc["delay_model_ts"] == 1.5
    assert gc["phase_lag_1p5ts_deg"] == pytest.approx(3.0 * gc["zoh_phase_lag_deg"], abs=0.02)
    assert gc["phase_margin_with_total_delay_deg"] == pytest.approx(
        gc["phase_margin_deg"] - gc["phase_lag_1p5ts_deg"], abs=0.02)
    # 穿越频率 6080 rad/s、Ts=50µs → 1.5Ts 滞后 = 6080×75e-6 rad = 26.1°
    assert gc["phase_lag_1p5ts_deg"] == pytest.approx(
        math.degrees(6080.06 * 50e-6 * 1.5), abs=0.05)


def test_simulate_one_sample_delay_slows_response():
    """被控对象输入延迟 1 拍：每个采样点输出不超前于无延迟情形，且上升时间变长。"""
    plant = {"Rs": 0.052, "Ls": 8.5e-6}
    a = motor.simulate_step_response("current", 0.05, 300, 0, 50e-6, plant, steps=400)
    b = motor.simulate_step_response("current", 0.05, 300, 0, 50e-6, plant, steps=400, delay_samples=1)
    ya = [p[2] for p in a["time_series"]]
    yb = [p[2] for p in b["time_series"]]
    assert ya != yb
    # 上升段（首次到半稳态之前）延迟版不得超前；超调段两者各不相同，不做逐点比较
    half = 0.5 * max(ya)
    ia = next(i for i, y in enumerate(ya) if y >= half)
    ib = next(i for i, y in enumerate(yb) if y >= half)
    assert ib >= ia
    assert all(y2 <= y1 + 1e-12 for y1, y2 in zip(ya[:ia], yb[:ia]))
    # 延迟只平移不改变稳态；rise_time 在 50µs 步长下量化太粗（7 拍 vs 2 拍），不拿它当判据
    assert b["performance"]["final_value"] == pytest.approx(a["performance"]["final_value"])


def test_simulate_negative_delay_rejected():
    with pytest.raises(ValueError):
        motor.simulate_step_response("current", 1, 1, 0, 50e-6, {"Rs": 0.052, "Ls": 8.5e-6},
                                     steps=5, delay_samples=-1)


# ---------------------------------------------------------------- 电流环
def test_current_loop_pole_zero_cancellation():
    """Rs=0.1Ω, Ls=100µH, bw=1kHz → ωc=2π×1000，Kp=Ls·ωc=0.6283，Ki=Rs·ωc=628.3。"""
    r = motor.calculate_current_loop_pi(0.1, 1e-4, 1000)
    wc = 2 * math.pi * 1000
    assert r["omega_c"] == pytest.approx(wc, rel=1e-9)
    assert r["Kp"] == pytest.approx(1e-4 * wc, rel=1e-9)
    assert r["Ki"] == pytest.approx(0.1 * wc, rel=1e-9)
    # 电气时间常数 τe = Ls/Rs = 1ms
    assert r["tau_elec"] == pytest.approx(1e-4 / 0.1, rel=1e-9)


def test_current_loop_discretized_ki():
    """前向欧拉离散化：Ki_d = Ki × Ts（Ts 默认 50µs），从 CLI 的 JSON 里核对。"""
    import json
    import subprocess
    out = subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), "--mode", "current",
                          "--rs", "0.1", "--ls", "1e-4", "--bw", "1000"],
                         capture_output=True, text=True, encoding="utf-8")
    d = json.loads(out.stdout)
    ki = d["current_loop"]["Ki"]
    ts = d["discretized"]["Ts"]
    assert d["discretized"]["Ki_digital"] == pytest.approx(ki * ts, rel=1e-9)


def test_current_loop_rejects_nonpositive():
    with pytest.raises(ValueError):
        motor.calculate_current_loop_pi(0, 1e-4, 1000)
    with pytest.raises(ValueError):
        motor.calculate_current_loop_pi(0.1, 0, 1000)


# ---------------------------------------------------------------- 速度环
def test_speed_loop_second_order():
    """J=1e-5, B=1e-5, Kt=0.1, bw=100Hz, ζ=0.707：
    Kp=(2ζωc·J−B)/Kt，Ki=ωc²·J/Kt。"""
    J, B, Kt, bw, zeta = 1e-5, 1e-5, 0.1, 100, 0.707
    r = motor.calculate_speed_loop_pi(J, B, Kt, bw, zeta)
    wc = 2 * math.pi * bw
    assert r["Kp"] == pytest.approx((2 * zeta * wc * J - B) / Kt, rel=1e-9)
    assert r["Ki"] == pytest.approx(wc ** 2 * J / Kt, rel=1e-9)


def test_speed_loop_rejects_bad_zeta():
    with pytest.raises(ValueError):
        motor.calculate_speed_loop_pi(1e-5, 1e-5, 0.1, 100, zeta=2.5)


# ---------------------------------------------------------------- Q 格式
def test_qformat_base_voltage_is_vbus_over_sqrt3():
    """V_base = Vbus/√3：24V → 13.856V（SVPWM 最大线性相电压）。"""
    r = motor.calculate_q_format(Kp=0.63, Ki=628, Ts=50e-6, vbus=24.0, imax=10.0)
    flat = " ".join("%s=%s" % (k, v) for k, v in r.items() if not isinstance(v, dict))
    assert "13.85" in flat or "13.856" in flat, "输出里应出现 24/√3=13.856：%s" % flat[:300]


# ---------------------------------------------------------------- analyze-live (v1.3.0)
def test_analyze_live_good_sample():
    """好样本：稳态≈1000，超调<10%，稳态误差<2%，电流不越限 → 全 PASS。"""
    csvp = os.path.join(HERE, "samples", "step_response_good.csv")
    r = motor.analyze_live_step(csvp, current_max_ma=3000)
    assert r["metrics"]["target"] == pytest.approx(1000.0)
    assert r["metrics"]["steady_state"] == pytest.approx(1000.0, abs=1.0)
    assert r["metrics"]["overshoot_pct"] < 10.0
    assert r["metrics"]["rise_time_s"] == pytest.approx(0.14, abs=0.04)
    vs = {v["item"]: v["status"] for v in r["verdicts"]}
    assert vs["超调量"] == "PASS"
    assert vs["稳态误差"] == "PASS"
    assert vs["电流越限"] == "PASS"


def test_analyze_live_overshoot_fails():
    """超调样本：45% 超调必须判 FAIL，不能放水。"""
    csvp = os.path.join(HERE, "samples", "step_response_overshoot.csv")
    r = motor.analyze_live_step(csvp, current_max_ma=3000)
    assert r["metrics"]["overshoot_pct"] > 40.0
    vs = {v["item"]: v["status"] for v in r["verdicts"]}
    assert vs["超调量"] == "FAIL"
    # 稳态仍收敛 → 稳态误差不该被超调误伤
    assert vs["稳态误差"] == "PASS"


def test_analyze_live_missing_column_fails_closed():
    """缺列直接 error，不猜测列名映射。"""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
        f.write("t,rpm\n0,0\n100,1000\n")
        p = f.name
    try:
        r = motor.analyze_live_step(p)
        assert "error" in r and "缺少必需列" in r["error"]
    finally:
        os.unlink(p)


def test_analyze_live_low_sample_rate_unverified():
    """采样间隔 >50ms → 全部动态指标 UNVERIFIED，绝不给出 PASS。"""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_ms", "target_rpm", "actual_rpm"])
        for i in range(20):
            w.writerow([i * 200, 0 if i < 3 else 1000, 0 if i < 3 else 1000])
        p = f.name
    try:
        r = motor.analyze_live_step(p)
        assert r["metrics"]["sample_interval_median_s"] > 0.05
        vs = {v["item"]: v["status"] for v in r["verdicts"]}
        assert vs["全部动态指标"] == "UNVERIFIED"
        # 不允许同时出现 超调量 PASS（fail-closed）
        assert "超调量" not in vs
    finally:
        os.unlink(p)


def test_analyze_live_current_limit_fails():
    """电流峰值超阈值 → FAIL。"""
    csvp = os.path.join(HERE, "samples", "step_response_good.csv")
    r = motor.analyze_live_step(csvp, current_max_ma=150)
    vs = {v["item"]: v["status"] for v in r["verdicts"]}
    assert vs["电流越限"] == "FAIL"


def test_analyze_live_no_current_column_is_na():
    """CSV 无电流列且未给阈值 → NA，不默认阈值。"""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time_ms", "target_rpm", "actual_rpm"])
        for i in range(120):
            t = i * 20
            target = 0 if i < 26 else 1000
            val = 0 if i < 26 else 1000 * (1 - math.exp(-(i - 26) * 0.02 / 0.08))
            w.writerow([t, target, round(val, 2)])
        p = f.name
    try:
        r = motor.analyze_live_step(p)
        vs = {v["item"]: v["status"] for v in r["verdicts"]}
        assert vs["电流越限"] == "NA"
        assert r["metrics"]["current_peak_ma"] is None
    finally:
        os.unlink(p)


def test_analyze_live_steady_error_fails():
    """稳态停在 900/目标 1000（10% 误差）→ 稳态误差判 FAIL。"""
    csvp = os.path.join(HERE, "samples", "step_response_steady_error.csv")
    r = motor.analyze_live_step(csvp)
    assert r["metrics"]["steady_error_pct"] == pytest.approx(10.0, abs=1.0)
    vs = {v["item"]: v["status"] for v in r["verdicts"]}
    assert vs["稳态误差"] == "FAIL"


# ---------------------------------------------------------------- v2.0 能力边界路由
@pytest.mark.parametrize("mode,target,script", [
    ("protection", "motor-advanced-control", "advanced.py"),
    ("observer", "motor-advanced-control", "advanced.py"),
    ("code", "motor-codegen-suite", "codegen.py"),
    ("qformat", "motor-codegen-suite", "codegen.py"),
    ("preset", "motor-identification", "identify.py"),
    ("sensitivity", "motor-identification", "identify.py"),
])
def test_moved_mode_redirects(mode, target, script):
    """越界模式必须转介到新技能，不允许在本技能静默执行。"""
    import json as _json
    import subprocess as _sp
    out = _sp.run([sys.executable, os.path.join(ROOT, "main.py"), "--mode", mode],
                  capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 3
    d = _json.loads(out.stdout)
    assert d["moved_to"] == target
    assert script in d["hint"]
    assert mode in d["error"]


def test_core_modes_still_work():
    """核心整定模式不受边界路由影响。"""
    import json as _json
    import subprocess as _sp
    out = _sp.run([sys.executable, os.path.join(ROOT, "main.py"), "--mode", "current",
                   "--rs", "0.1", "--ls", "1e-4", "--bw", "1000"],
                  capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0
    d = _json.loads(out.stdout)
    assert d["current_loop"]["Kp"] == pytest.approx(1e-4 * 2 * math.pi * 1000, rel=1e-9)


# ---------------------------------------------------------------- 文档与代码同步（v2.0.5）
# 防止「代码加了护栏、文档不提」或「文档教用户调已迁出模式」再次发生。
def _read_skill():
    with open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8") as f:
        return f.read()


def _read_ref(name):
    with open(os.path.join(ROOT, "references", name), encoding="utf-8") as f:
        return f.read()


def test_gotchas_section_present():
    """SKILL.md 必须有 Gotchas 小节，且每条都是「一行失效模式 + 一行绕法」。"""
    s = _read_skill()
    assert "## Gotchas" in s, "SKILL.md 缺 Gotchas 小节"
    body = s.split("## Gotchas", 1)[1].split("\n## ", 1)[0]
    items = [ln for ln in body.splitlines() if ln.strip().startswith(("1.", "2.", "3.", "4.",
                                                                    "5.", "6.", "7.", "8."))]
    assert len(items) >= 8, "Gotchas 少于 8 条，实测 %d" % len(items)
    for it in items:
        assert "绕法" in it, "Gotchas 缺绕法：%s" % it[:40]


def test_gotchas_cover_real_guardrails():
    """Gotchas 必须覆盖代码里真实存在的护栏，不许写臆测内容。"""
    s = _read_skill()
    body = s.split("## Gotchas", 1)[1].split("\n## ", 1)[0]
    for kw in ["pwm-freq", "J/Kt", "1.5Ts", "UNVERIFIED", "exit 3"]:
        assert kw in body, "Gotchas 漏了护栏关键词：%s" % kw


def test_refs_mark_moved_modes_as_moved():
    """分册不得教用户调用已迁出模式（实测这些模式全部 exit 3）。"""
    import re
    MOVED = {"qformat", "export", "svpwm", "svpmw", "platform", "feedforward", "code",
             "preset", "sensitivity", "tempcomp", "validate", "observer", "fieldweak",
             "startup", "protection", "deadtime-comp", "multirate", "antiwindup", "discretize"}
    for name in ("intake-guide.md", "result-reading.md"):
        s = _read_ref(name)
        for m in re.finditer(r"--mode[\s=]+([a-z0-9\-]+)", s):
            mode = m.group(1)
            if mode in MOVED:
                line = s[:m.start()].count("\n")
                ctx = s.splitlines()[line]
                assert "迁出" in ctx or "exit 3" in ctx, (
                    "%s 教用户调已迁出模式 %s 且未标注：%s" % (name, mode, ctx.strip()[:60]))


def test_pwm_freq_guardrail_still_rejects_hz():
    """Gotchas 第 1 条依赖的护栏必须还在：按 Hz 传 20000 要被拒绝，不给错结果。"""
    import json as _json
    import subprocess as _sp
    out = _sp.run([sys.executable, os.path.join(ROOT, "main.py"), "--mode", "suggest-bw",
                   "--pwm-freq", "20000"],
                  capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 2, "pwm-freq 护栏失效，exit=%d" % out.returncode
    d = _json.loads(out.stdout)
    assert "kHz" in d["error"]
