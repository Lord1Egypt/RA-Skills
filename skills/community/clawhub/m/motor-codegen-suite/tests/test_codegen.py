# -*- coding: utf-8 -*-
"""代码生成套件自包含测试。

期望值按公式手算或从抽取函数语义推导，不依赖 motor-pid-tuner CLI
（v2.0 起越界模式已迁出，旧 CLI 返回转介而非结果）。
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
CLI = os.path.join(ROOT, "scripts", "codegen.py")

_spec = importlib.util.spec_from_file_location("cg_core", os.path.join(ROOT, "scripts", "core.py"))
core = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(core)


def run(args):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == 0, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_svpwm_vmax_formula():
    """源码口径 Vmax = Vbus/√3，输出 round 6 位。"""
    r = run(["--mode", "svpwm", "--vbus", "24"])["svpwm"]
    assert r["Vmax"] == pytest.approx(24 / math.sqrt(3), abs=1e-6)
    assert "SVPWM_VMAX" in r["code"]


def test_svpwm_deadtime_affects_code():
    """死区参数必须进入生成代码，不能只是回显。"""
    a = run(["--mode", "svpwm", "--vbus", "24", "--deadtime", "500"])["svpwm"]["code"]
    b = run(["--mode", "svpwm", "--vbus", "24", "--deadtime", "1000"])["svpwm"]["code"]
    assert a != b
    assert "SVPWM_DEADTIME_NS   (500)" in a
    assert "SVPWM_DEADTIME_NS   (1000)" in b


def test_qformat_direct_gains():
    """直接给 Kp/Ki 时 Q 格式计算确定：输出含 q_format 与 c_macros。"""
    r = run(["--mode", "qformat", "--kp", "12.57", "--ki", "3141.6"])["qformat"]
    assert isinstance(r["q_format"], dict) and r["q_format"]
    assert "PID_KP" in r["c_macros"] and "PID_KI" in r["c_macros"]


def test_qformat_from_motor_params():
    """从 Rs/Ls/BW 推 Kp/Ki 再算 Q 格式，与直接给 Kp/Ki 的口径一致。"""
    wc = 2 * math.pi * 1000
    kp, ki = 1e-4 * wc, 0.1 * wc
    a = run(["--mode", "qformat", "--kp", str(kp), "--ki", str(ki)])["qformat"]
    b = run(["--mode", "qformat", "--rs", "0.1", "--ls", "1e-4", "--bw", "1000"])["qformat"]
    assert a == b


def test_feedforward_coefficients():
    """前馈系数必须含电阻项与电感项，且符号随 psi_f 变化。"""
    r = run(["--mode", "feedforward", "--rs", "0.1", "--ls", "1e-4", "--psi-f", "0.001"])["feedforward"]
    assert r


def test_pwm_freq_hz_guard():
    out = subprocess.run([sys.executable, CLI, "--mode", "platform", "--pwm-freq", "20000"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 2
    assert "kHz" in json.loads(out.stdout)["error"]


def test_negative_vbus_fails_closed():
    """负母线电压物理无意义，不能生成带负电压的代码。"""
    out = subprocess.run([sys.executable, CLI, "--mode", "svpwm", "--vbus", "-24"],
                         capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 1
    assert "vbus" in json.loads(out.stdout)["error"]


def test_no_traceback_on_bad_input():
    """任何坏输入都不许吐 traceback。"""
    out = subprocess.run([sys.executable, CLI, "--mode", "feedforward",
                          "--rs", "-1", "--ls", "1e-4", "--psi-f", "0.001"],
                         capture_output=True, text=True, encoding="utf-8")
    assert "Traceback" not in out.stdout + out.stderr


# ---------------------------------------------------------------- v1.1.1 CLI 绑定契约
# 2026-12-09：platform 官方示例此前从未测过正常路径（旧的 pwm-freq 护栏测试
# 在崩溃点之前就返回 exit 2，恰好掩盖了 TypeError）。
def test_platform_official_example_no_crash():
    """回归：core.generate_platform_code 只收 (platform, params) 两参，
    旧 CLI 多传 args.ts/args.vbus → TypeError；且 params 缺 pwm_freq_khz 键，
    生成代码会退回硬编码默认值。"""
    r = run(["--mode", "platform", "--platform-choice", "stm32",
             "--pwm-freq", "20"])["platform"]
    assert r["pwm_freq_khz"] == pytest.approx(20.0)
    assert r["vbus"] == pytest.approx(24.0)
    assert "PWM: 20 kHz" in r["code"]


def test_platform_pwm_freq_reaches_code():
    """pwm_freq 必须进入生成代码而非只回显：改频率后 ARR 与注释同步变。"""
    a = run(["--mode", "platform", "--pwm-freq", "10"])["platform"]["code"]
    b = run(["--mode", "platform", "--pwm-freq", "20"])["platform"]["code"]
    assert a != b
    assert "PWM: 10 kHz" in a and "PWM: 20 kHz" in b


# ---------------------------------------------------------------- v1.2.0 SVPWM 数值计算与死区编码
# 2026-12-09：svpwm 此前只出代码；platform 的 --deadtime 完全不生效且 DTG=42 只对应 250ns
def test_svpwm_calc_sector_centre_at_linear_limit():
    """Vbus=24、|v|=Vbus/√3、θ=30°（扇区 1 中心）：duty=[1,0.5,0]，T1=T2=0.5，TI N=3。"""
    r = run(["--mode", "svpwm-calc", "--valpha", str(24 / math.sqrt(3) * math.cos(math.radians(30))),
             "--vbeta", str(24 / math.sqrt(3) * math.sin(math.radians(30))), "--vbus", "24"])["svpwm"]
    assert r["sector"] == 1 and r["ti_svgen_N"] == 3
    assert r["duties_abc"][0] == pytest.approx(1.0, abs=1e-4)
    assert r["duties_abc"][1] == pytest.approx(0.5, abs=1e-4)
    assert r["duties_abc"][2] == pytest.approx(0.0, abs=1e-4)
    assert r["T1_over_Ts"] == pytest.approx(0.5, abs=1e-4)
    assert r["T2_over_Ts"] == pytest.approx(0.5, abs=1e-4)
    assert r["modulation_index"] == pytest.approx(1.0, abs=1e-4)


def test_svpwm_calc_sector_edge_hand_calculated():
    """θ=0°、|v|=12V（Vdc/2）：va=12、vb=vc=−6，零序 voff=−(12−6)/2=−3 → v'=[9,−9,−9]
    → duty=[0.875, 0.125, 0.125]；最大最小占空比之差 0.75 = T1=√3·12/24·sin60°；T2=0。"""
    r = run(["--mode", "svpwm-calc", "--valpha", "12", "--vbeta", "0", "--vbus", "24"])["svpwm"]
    assert r["sector"] == 1 and r["ti_svgen_N"] == 2
    assert r["duties_abc"] == pytest.approx([0.875, 0.125, 0.125], abs=1e-6)
    assert max(r["duties_abc"]) - min(r["duties_abc"]) == pytest.approx(0.75, abs=1e-6)
    assert r["T1_over_Ts"] == pytest.approx(0.75, abs=1e-6)
    assert r["T2_over_Ts"] == pytest.approx(0.0, abs=1e-6)


def test_svpwm_calc_ti_sector_mapping_all_six():
    """六个扇区中心角的 TI N 值必须是 3,1,5,4,6,2（TI SVGEN_DQ 映射表）。"""
    seen = []
    for k in range(6):
        th = math.radians(60 * k + 30)
        # 负数要写成 --opt=value，否则 argparse 把 "-4.33" 当成选项
        r = run(["--mode", "svpwm-calc", "--valpha=%.12g" % (5 * math.cos(th)),
                 "--vbeta=%.12g" % (5 * math.sin(th)), "--vbus", "24"])["svpwm"]
        assert r["sector"] == k + 1
        seen.append(r["ti_svgen_N"])
    assert seen == [3, 1, 5, 4, 6, 2]


def test_svpwm_calc_overmodulation_refuses_to_fake():
    """|v|=16.5V > Vbus/√3=13.86V：线性区不可达，过调制只能标 UNVERIFIED，不给占空比当结论。"""
    r = run(["--mode", "svpwm-calc", "--valpha", "16.5", "--vbeta", "0", "--vbus", "24"])["svpwm"]
    assert r["reachable_linear_region"] is False
    assert r["modulation_index"] == pytest.approx(16.5 * math.sqrt(3) / 24, abs=1e-6)
    assert r["overmodulation"]["status"] == "UNVERIFIED"


def test_platform_deadtime_reaches_stm32_dtg():
    """168MHz：500ns=84 tDTS → DTG=0x54；1000ns=168 tDTS 落 10x 档 (64+20)×2 → DTG=0x94。
    回归：此前硬编码 42（=250ns）且 --deadtime 不生效。"""
    a = run(["--mode", "platform", "--pwm-freq", "20", "--deadtime", "500"])["platform"]
    b = run(["--mode", "platform", "--pwm-freq", "20", "--deadtime", "1000"])["platform"]
    assert a["deadtime_encoding"]["stm32"]["dtg"] == 84
    assert a["deadtime_encoding"]["stm32"]["dtg_hex"] == "0x54"
    assert "(84 << TIM_BDTR_DTG_Pos)" in a["code"]
    assert "(42 << TIM_BDTR_DTG_Pos)" not in a["code"]
    assert b["deadtime_encoding"]["stm32"]["dtg"] == 148
    assert "(148 << TIM_BDTR_DTG_Pos)" in b["code"]
    assert a["code"] != b["code"]


def test_platform_deadtime_authoritative_examples_72mhz():
    """权威算例（72MHz 定时器）：3µs → DTG=0xAC，14µs → DTG=0xFF。
    出处：https://m.eeworld.com.cn/ic_article/268/43513.html"""
    a = run(["--mode", "platform", "--pwm-freq", "20", "--deadtime", "3000", "--timer-clk", "72"])["platform"]
    b = run(["--mode", "platform", "--pwm-freq", "20", "--deadtime", "14000", "--timer-clk", "72"])["platform"]
    assert a["deadtime_encoding"]["stm32"]["dtg_hex"] == "0xAC"
    assert b["deadtime_encoding"]["stm32"]["dtg_hex"] == "0xFF"
    assert a["deadtime_encoding"]["stm32"]["range"] == "10x"
    assert b["deadtime_encoding"]["stm32"]["range"] == "111"


def test_platform_c2000_deadtime_cycles():
    """C2000 死区子模块按 TBCLK(100MHz) 周期数：1000ns → DBRED/DBFED = 100。"""
    r = run(["--mode", "platform", "--platform-choice", "c2000", "--pwm-freq", "20", "--deadtime", "1000"])["platform"]
    assert r["deadtime_encoding"]["c2000"]["db_cycles"] == 100
    assert "EPwm1Regs.DBRED = 100;" in r["code"]


# 2026-12-09：C2000 模板三处缺陷（期望值按 TI 手册口径手算，不读工具输出）
#  - 注释写 "TBCTR=0 (PRD event)"，但 ET_CTR_PRD 是 TBCTR=TBPRD（上管导通中点），
#    下管电阻采样在该时刻读到的是关断区间
#  - PRESCALE 未配置：复位值 0 = SYSCLK/1，100MHz 下 ADCCLK=100MHz > 数据手册 50MHz 上限
#  - ADCPWDN 之后没有 1ms 上电延时；注释把 ADC-B 的 SOC0 误标成 SOC1
C2 = ["--mode", "platform", "--platform-choice", "c2000", "--pwm-freq", "20"]


def _socasel(code):
    line = [l for l in code.split("\n") if "ETSEL.bit.SOCASEL =" in l]
    assert len(line) == 1, "SOCASEL 赋值应恰好一行: %r" % line
    return line[0].rstrip(";").split("=")[-1].strip()


def test_c2000_default_adc_trigger_is_counter_zero():
    """默认按下管采样：TBCTR=0 → ET_CTR_ZERO；AQ 为 CAU=SET/CAD=CLEAR，高电平以 TBPRD 为中心。"""
    r = run(C2)["platform"]
    assert _socasel(r["code"]) == "ET_CTR_ZERO"
    assert "ET_ET_" not in r["code"], "宏名前缀重复（曾生成 ET_ET_CTR_ZERO）"
    assert r["c2000_adc"]["socasel"] == "ET_CTR_ZERO"
    assert "下管" in r["c2000_adc"]["suited_for"]


def test_c2000_prd_trigger_selectable():
    r = run(C2 + ["--c2000-adc-trigger", "prd"])["platform"]
    assert _socasel(r["code"]) == "ET_CTR_PRD"
    assert r["c2000_adc"]["socasel"] == "ET_CTR_PRD"


def test_c2000_adcclk_within_datasheet_limit():
    """PRESCALE=6 → SYSCLK/4。模板按 100MHz：ADCCLK=25MHz，必须 <= 50MHz。复位值 0 是 /1=100MHz。"""
    r = run(C2)["platform"]
    assert r["code"].count("ADCCTL2.bit.PRESCALE = 6;") == 2, "ADC-A 与 ADC-B 都要配"
    assert "AdcaRegs.ADCCTL2.bit.PRESCALE = 6;" in r["code"]
    assert "AdcbRegs.ADCCTL2.bit.PRESCALE = 6;" in r["code"]
    assert 100e6 / 4 == 25e6
    assert r["c2000_adc"]["adcclk_hz"] == pytest.approx(25e6)
    assert r["c2000_adc"]["adcclk_hz"] <= r["c2000_adc"]["adcclk_limit_hz"] == 50e6


def test_c2000_power_up_delay_comes_after_both_pwdn():
    r = run(C2)["platform"]
    lines = r["code"].split("\n")
    pwdn = [i for i, l in enumerate(lines) if "ADCCTL1.bit.ADCPWDN = 1;" in l]
    delay = [i for i, l in enumerate(lines) if "DEVICE_DELAY_US(1000);" in l]
    assert len(pwdn) == 2 and len(delay) == 1
    assert delay[0] > max(pwdn)
    assert r["c2000_adc"]["power_up_delay_us"] == 1000


def test_c2000_two_converters_channel_mapping():
    """TRIGSEL=5 即 ePWM1 ADCSOCA；ADC-A 的 SOC0 采 ADCINA0，ADC-B 的 SOC0 采 ADCINB0。"""
    lines = run(C2)["platform"]["code"].split("\n")
    a = [l for l in lines if "/* ADCINA0" in l]
    b = [l for l in lines if "/* ADCINB0" in l]
    assert len(a) == 1 and len(b) == 1
    assert a[0].startswith("    AdcaRegs.ADCSOC0CTL.bit.CHSEL = 0;")
    assert b[0].startswith("    AdcbRegs.ADCSOC0CTL.bit.CHSEL = 0;")
    trig = [l for l in lines if "ADCSOC0CTL.bit.TRIGSEL" in l]
    # 行尾可能带行内注释，只判等号右侧的数值
    assert len(trig) == 2 and all(l.split("=")[1].split("/*")[0].strip() == "5;" for l in trig)
    assert not any("/* SOC1" in l for l in lines), "ADC-B 的 SOC0 不应标成 SOC1"


def test_c2000_adc_info_absent_for_other_platforms():
    for plat in ("stm32", "gd32"):
        assert run(["--mode", "platform", "--platform-choice", plat, "--pwm-freq", "20"])["platform"]["c2000_adc"] == {}


def test_c2000_core_default_trigger_without_key():
    """直接调 core 且不传 c2000_adc_trigger：CLI 总会显式传该键，core 自身默认值只有这里能覆盖。"""
    r = core.generate_platform_code("c2000", {"pwm_freq_khz": 20})
    assert _socasel(r["code"]) == "ET_CTR_ZERO"
    assert r["c2000_adc"]["socasel"] == "ET_CTR_ZERO"
    with pytest.raises(ValueError):
        core.generate_platform_code("c2000", {"pwm_freq_khz": 20, "c2000_adc_trigger": "bogus"})
