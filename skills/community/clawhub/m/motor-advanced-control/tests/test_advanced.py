# -*- coding: utf-8 -*-
"""高级策略技能自包含测试（不依赖 motor-pid-tuner CLI）。"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "advanced.py")


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_protection_thresholds_hand_calculated():
    """10A 额定：warn=12、derate=11、trip=15、hw=20（1.2/1.1/1.5/2.0 倍）。"""
    oc = run(["--mode", "protection", "--rated-current", "10", "--vbus", "24"])["protection"]["overcurrent"]
    assert oc["warning_A"] == pytest.approx(12.0)
    assert oc["derating_A"] == pytest.approx(11.0)
    assert oc["trip_A"] == pytest.approx(15.0)
    assert oc["hardware_trip_A"] == pytest.approx(20.0)


def test_protection_scales_with_rated_current():
    a = run(["--mode", "protection", "--rated-current", "5", "--vbus", "24"])["protection"]["overcurrent"]
    b = run(["--mode", "protection", "--rated-current", "10", "--vbus", "24"])["protection"]["overcurrent"]
    assert b["trip_A"] == pytest.approx(2 * a["trip_A"])


def test_deadtime_comp_scales_with_pwm_freq():
    a = run(["--mode", "deadtime-comp", "--vbus", "24", "--pwm-freq", "10", "--deadtime", "500"])
    b = run(["--mode", "deadtime-comp", "--vbus", "24", "--pwm-freq", "20", "--deadtime", "500"])
    assert a != b


def test_observer_output_present():
    r = run(["--mode", "observer", "--rs", "0.052", "--ls", "8.5e-6",
             "--psi-f", "0.000619", "--bw", "1000"])["observer"]
    assert r


def test_pwm_freq_guard():
    d = run(["--mode", "deadtime-comp", "--vbus", "24", "--pwm-freq", "20000"], expect=2)
    assert "kHz" in d["error"]


def test_missing_rated_current_fails():
    d = run(["--mode", "protection"], expect=1)
    assert "error" in d


# ---------------------------------------------------------------- v1.1 异常护栏
def test_zero_pwm_freq_returns_json_not_traceback():
    """回归：pwm_freq=0 曾直接 ZeroDivisionError traceback，必须 fail-closed。"""
    out = subprocess.run([sys.executable, CLI, "--mode", "deadtime-comp",
                          "--vbus", "24", "--pwm-freq", "0", "--deadtime", "500"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 1
    assert "Traceback" not in out.stdout + out.stderr
    d = json.loads(out.stdout)
    assert "pwm-freq" in d["error"] and "为正" in d["error"]


def test_zero_rated_current_fails_closed():
    """零额定电流是物理无意义输入，不能静默给 0 阈值。"""
    out = subprocess.run([sys.executable, CLI, "--mode", "protection",
                          "--rated-current", "0", "--vbus", "24"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 1
    assert "rated-current" in json.loads(out.stdout)["error"]


def test_psi_f_zero_allowed():
    """psi_f=0 对表贴式永磁机合法，不应被误拦。"""
    d = run(["--mode", "observer", "--rs", "0.052", "--ls", "8.5e-6",
             "--psi-f", "0", "--bw", "1000"])
    assert "observer" in d


# ---------------------------------------------------------------- v1.1.1 CLI 绑定契约
# 2026-12-09：拆分出的技能的测试此前只测 core 函数，CLI 参数绑定层裸奔，
# fieldweak / startup 两个模式官方示例直接崩溃或算出荒谬值。以下按官方示例钉死。
import math


def test_fieldweak_binding_psi_f_in_denominator():
    """回归：core.calculate_field_weakening(psi_f, Ls, ...) 曾按 (args.ls,
    args.psi_f) 传入，电感当磁链 → omega_base=1.63e6 rad/s（基速 1556 万 rpm）。
    正确公式 omega_base = Vmax/psi_f，psi_f 在分母。期望值全部手算。"""
    r = run(["--mode", "fieldweak", "--ls", "8.5e-6", "--psi-f", "0.000619",
             "--rated-speed", "1000", "--max-speed", "3000"])["fieldweakening"]
    assert r["omega_base_rad_s"] == pytest.approx(24 / math.sqrt(3) / 0.000619, rel=1e-4)
    assert r["Id_fw_max_demag_A"] == pytest.approx(-0.000619 / 8.5e-6, rel=1e-4)
    assert r["omega_base_rad_s"] < 1e6, "psi_f/Ls 互换会给出百万量级基速"


def test_fieldweak_psi_f_doubling_halves_base_speed():
    """psi_f 在分母：磁链翻倍 → 基速严格减半（钉死不是 Ls 在分母）。"""
    base = ["--mode", "fieldweak", "--ls", "8.5e-6",
            "--rated-speed", "1000", "--max-speed", "3000"]
    a = run(base + ["--psi-f", "0.000619"])["fieldweakening"]["omega_base_rad_s"]
    b = run(base + ["--psi-f", "0.001238"])["fieldweakening"]["omega_base_rad_s"]
    assert b == pytest.approx(a / 2, rel=1e-9)


def test_startup_all_method_produces_three_stages():
    """回归：曾把 startup_method 字符串塞进 rated_speed_rpm 位，乘 0.05 时崩溃。"""
    r = run(["--mode", "startup", "--rs", "0.052", "--ls", "8.5e-6",
             "--psi-f", "0.000619", "--j", "0.001", "--kt", "0.0065"])["startup"]
    assert "if_method" in r and "hfi_method" in r
    comb = r["combined_strategy"]
    assert all(k in comb for k in ("stage_1", "stage_2", "stage_3"))


def test_startup_if_only_excludes_hfi():
    """--startup-method if 只出 I/F、不出 HFI，证明 method 落在正确参数位。"""
    r = run(["--mode", "startup", "--rs", "0.052", "--ls", "8.5e-6",
             "--psi-f", "0.000619", "--j", "0.001", "--kt", "0.0065",
             "--startup-method", "if"])["startup"]
    assert "if_method" in r and "hfi_method" not in r


# ---------------------------------------------------------------- v1.2.0 dq 轴转矩 / MTPA / 弱磁轨迹
# 2026-12-09：人设与 README 声称有 MTPA，全仓无公式；fieldweak 官方示例只输出单点 Id=0
IPMSM = ["--psi-f", "0.08", "--ld", "0.0002", "--lq", "0.0008", "--pole-pairs", "4"]


def test_torque_pm_plus_reluctance_hand_calculated():
    """Te=1.5·4·[0.08·100+(0.0002−0.0008)·(−50)·100] = 6·(8+3) = 66 Nm；磁阻占 3/11=27.273%。"""
    r = run(["--mode", "torque"] + IPMSM + ["--id", "-50", "--iq", "100"])["torque"]
    assert r["Te_pm_Nm"] == pytest.approx(48.0)
    assert r["Te_reluctance_Nm"] == pytest.approx(18.0)
    assert r["Te_Nm"] == pytest.approx(66.0)
    assert r["reluctance_share_percent"] == pytest.approx(300.0 / 11.0, abs=1e-3)


def test_mtpa_is_true_extremum_by_grid_search():
    """MCAF 5.53 给出的工作点必须是极值：同转矩下网格搜到的最小电流点与它重合（|Δid|<0.05A）。"""
    m = run(["--mode", "mtpa"] + IPMSM + ["--iq", "100"])["mtpa"]
    te = m["Te_Nm"]
    best = None
    for k in range(0, 4001):
        id_ = -100.0 + k * 0.05                      # [−100, 100] A 步进 0.05A
        denom = 0.08 + (0.0002 - 0.0008) * id_
        iq = te / (1.5 * 4 * denom)
        if iq <= 0:
            continue
        amp = math.hypot(id_, iq)
        if best is None or amp < best[0]:
            best = (amp, id_)
    assert abs(best[1] - m["id_A"]) < 0.05
    assert m["I_peak_A"] <= best[0] + 1e-9            # 解析点不劣于网格最优点
    assert m["id_A"] == pytest.approx(-53.51838, abs=1e-4)


def test_mtpa_saves_current_versus_id0():
    """MTPA 点 Te=67.267Nm；id=0 控制同转矩需 iq=140.14A，而 MTPA 电流 113.42A → 省 19.07%。"""
    m = run(["--mode", "mtpa"] + IPMSM + ["--iq", "100"])["mtpa"]
    assert m["id0_control_iq_A"] == pytest.approx(140.13878, abs=1e-4)
    assert m["current_saving_percent"] == pytest.approx(19.066, abs=1e-3)


def test_mtpa_surface_pmsm_degenerates_to_id0():
    """Ld=Lq（凸极率=1）时 MTPA 退化为 id=0，不能做除零运算。"""
    m = run(["--mode", "mtpa", "--psi-f", "0.12", "--ld", "0.00008", "--lq", "0.00008",
             "--pole-pairs", "4", "--iq", "100"])["mtpa"]
    assert m["id_A"] == 0.0 and m["is_salient"] is False
    assert m["current_saving_percent"] == pytest.approx(0.0)


def test_mtpa_current_magnitude_form_consistent_with_iq_form():
    """给电流幅值 Is 反解出的 (id,iq) 必须落在同一 MTPA 轨迹上：平方和=Is²，且与 iq 形式互推一致。"""
    a = run(["--mode", "mtpa"] + IPMSM + ["--iq", "100"])["mtpa"]
    b = run(["--mode", "mtpa"] + IPMSM + ["--is", str(round(a["I_peak_A"], 9))])["mtpa"]
    assert b["id_A"] ** 2 + b["iq_A"] ** 2 == pytest.approx(round(a["I_peak_A"], 9) ** 2, rel=1e-9)
    assert b["iq_A"] == pytest.approx(100.0, abs=1e-4)


def test_dq_trajectory_spmsm_hand_calculated():
    """SPMSM ψf=0.12、L=80µH、Vbus=540（Vmax=311.77V）、Imax=200A、4 对极：
    3000rpm 未到基速 → Te=1.5·4·0.12·200=144Nm、id=0；
    9000rpm：ωe·ψf=452V > Vmax，弱磁到 Imax 也压不住 → 不可达。"""
    args = ["--mode", "dq-trajectory", "--psi-f", "0.12", "--ld", "0.00008", "--lq", "0.00008",
            "--vbus", "540", "--imax", "200", "--pole-pairs", "4", "--rpm-list", "3000", "9000"]
    pts = run(args)["dq_trajectory"]["points"]
    assert pts[0]["reachable"] is True and pts[0]["region"] == "恒转矩区"
    assert pts[0]["Te_max_Nm"] == pytest.approx(144.0, abs=1e-6)
    assert pts[0]["id_A"] == pytest.approx(0.0, abs=1e-9)
    assert pts[1]["reachable"] is False
    # 不可达的物理判据：把 id 压到 −Imax 后剩余磁链仍超过电压极限
    assert 0.12 - 0.00008 * 200 > 311.769 / (4 * 2 * math.pi * 9000 / 60)


def test_dq_trajectory_base_speed_point_is_both_limited():
    """6200rpm 恰在基速（Vmax/ψf 对应 6199rpm）附近：id 被推离 0，应判为电压参与受限，而不是恒转矩区。"""
    args = ["--mode", "dq-trajectory", "--psi-f", "0.12", "--ld", "0.00008", "--lq", "0.00008",
            "--vbus", "540", "--imax", "200", "--pole-pairs", "4", "--rpm-list", "6200"]
    p = run(args)["dq_trajectory"]["points"][0]
    assert p["reachable"] is True
    assert p["id_A"] < 0 and p["region"] != "恒转矩区"
    assert p["voltage_utilization"] == pytest.approx(1.0, abs=1e-3)


def test_fieldweak_not_in_fw_region_is_announced():
    """回归：官方示例 max_speed 远低于基速，此前静默输出单点 Id=0；现在必须显式提示。"""
    r = run(["--mode", "fieldweak", "--ls", "8.5e-6", "--psi-f", "0.000619",
             "--rated-speed", "1000", "--max-speed", "3000"])["fieldweakening"]
    assert r["region_notice"]["status"] == "NOT_IN_FW_REGION"
    assert "不参与弱磁计算" in r["rated_speed_note"]


def test_startup_code_matches_three_criteria_and_deadtime_uses_current():
    """ClawScan SDI-4 回归：生成代码必须真的实现文档写的判据。"""
    a = run(["--mode", "startup", "--rs", "0.1", "--ls", "0.0001", "--psi-f", "0.01",
             "--pole-pairs", "7", "--j", "0.0001", "--kt", "0.01", "--method", "if"])
    code = a["startup"]["if_method"]["c_code"]
    assert "stable_ms" in code and "i_err" in code and "curr_ok" in code, code
    d = run(["--mode", "deadtime-comp", "--vbus", "24", "--pwm-freq", "20", "--deadtime", "500"])
    c = d["deadtime_comp"]["compensation"]["c_code"]
    assert "id * cosf(theta_elec)" in c and "sa * dt_comp" in c
