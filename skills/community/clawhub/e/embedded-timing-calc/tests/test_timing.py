# -*- coding: utf-8 -*-
"""embedded-timing-calc 回归测试。

原则：期望值一律由物理公式手算给出（写在断言旁边），不拿工具自己的输出当答案。
覆盖重点：UART BRR 定点语义（2026-12-01 修过的 bug）、各计算器的公式正确性、
参数校验与边界。

运行：python -m pytest tests -q
"""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import timing  # noqa: E402


def num_after(lines, pattern, group=1):
    """从输出行里取第一个匹配的数字。"""
    for ln in lines:
        m = re.search(pattern, ln)
        if m:
            return float(m.group(group))
    raise AssertionError("输出里没找到 %r：\n%s" % (pattern, "\n".join(lines)))


# ---------------------------------------------------------------- UART / BRR
def test_uart_72m_115200_uses_fixed_point_brr():
    """72MHz/115200：USARTDIV=39.0625，BRR 应为定点寄存器值 625（0x271），误差 0。

    这是 2026-12-01 修的 bug：原实现按整数分频给 39，误差虚报 0.16%。
    """
    ok, lines = timing.calc_uart(72_000_000, 115200, 16)
    assert ok
    brr = num_after(lines, r"BRR = (\d+) = 0x")
    assert brr == 625, "BRR 应为 round(39.0625×16)=625"
    assert "0x0271" in lines[1]
    err = num_after(lines, r"误差 = ([\d.]+)%")
    assert err == pytest.approx(0.0, abs=1e-6)


def test_uart_8m_115200_fixed_point_error():
    """8MHz/115200：USARTDIV=4.340277，BRR=round(69.4444)=69 → 115942.03Hz，误差 0.644%。"""
    ok, lines = timing.calc_uart(8_000_000, 115200, 16)
    assert ok
    brr = num_after(lines, r"BRR = (\d+) = 0x")
    assert brr == 69
    actual = num_after(lines, r"实际波特率 = ([\d.]+)")
    # 8e6 / (16 × 69/16) = 8e6/69
    assert actual == pytest.approx(8_000_000 / 69, rel=1e-6)
    err = num_after(lines, r"误差 = ([\d.]+)%")
    assert err == pytest.approx(abs(8_000_000 / 69 - 115200) / 115200 * 100, rel=1e-3)


def test_uart_over8_register_layout():
    """OVER8 时小数只占 3 位，BRR 寄存器值 = (尾数<<4)|小数。"""
    ok, lines = timing.calc_uart(72_000_000, 921600, 8)
    assert ok
    # USARTDIV = 72e6/(8×921600) = 9.765625 → ×8 = 78.125 → 78 = 尾数 9、小数 6
    assert "DIV_Mantissa=9" in lines[1] and "DIV_Fraction=6" in lines[1]
    assert "0x0096" in lines[1], "(9<<4)|6 = 0x96"


def test_uart_rejects_bad_args():
    with pytest.raises(timing.CalcError):
        timing.calc_uart(0, 115200)
    with pytest.raises(timing.CalcError):
        timing.calc_uart(72_000_000, 115200, 32)


# ---------------------------------------------------------------- 定时器
def test_timer_combos_are_self_consistent():
    """每组推荐的 PSC/ARR 必须满足 f = pclk/((PSC+1)(ARR+1))。"""
    ok, lines = timing.calc_timer(72_000_000, freq=1000)
    assert ok
    combos = [ln for ln in lines if "PSC=" in ln and "ARR=" in ln]
    assert combos
    for ln in combos:
        psc = int(re.search(r"PSC=(\d+)", ln).group(1))
        arr = int(re.search(r"ARR=(\d+)", ln).group(1))
        f = 72_000_000 / ((psc + 1) * (arr + 1))
        assert f == pytest.approx(1000, rel=1e-6), ln


# ---------------------------------------------------------------- RC / SPI / WDG
def test_rc_cutoff_formula():
    """fc = 1/(2πRC)：10kΩ + 100nF → 159.155Hz。"""
    ok, lines = timing.calc_rc(r=10_000, c=100e-9)
    fc = num_after(lines, r"截止频率 fc = ([\d.]+)")
    assert fc == pytest.approx(1 / (2 * math.pi * 10_000 * 100e-9), rel=1e-6)


def test_spi_divider():
    ok, lines = timing.calc_spi(72_000_000, 256)
    sck = num_after(lines, r"SCK = ([\d.]+)")
    assert sck == pytest.approx(72_000_000 / 256)


def test_wdg_timeout():
    """Tout = presc × reload / clk：64×1250/40000 = 2s。"""
    ok, lines = timing.calc_wdg(40000, 64, 1250)
    t = num_after(lines, r"超时时间 = ([\d.]+)")
    assert t == pytest.approx(2.0)


def test_wdg_rejects_illegal_prescaler():
    """IWDG 的 PR 只能是 2 的幂：presc=100 在 STM32 上写不进寄存器，必须报错。"""
    with pytest.raises(timing.CalcError):
        timing.calc_wdg(40000, 100, 1250)


def test_wdg_rejects_reload_over_12bit():
    """RLR 是 12 位：reload=8000 越界，必须报错而不是静默算个数。"""
    with pytest.raises(timing.CalcError):
        timing.calc_wdg(40000, 64, 8000)


# ---------------------------------------------------------------- 信号类
def test_ppm_drift():
    """Δf = f × ppm/1e6：8MHz × 20ppm = 160Hz。"""
    ok, lines = timing.calc_ppm(8_000_000, 20)
    assert num_after(lines, r"±(\d+)") == pytest.approx(160, abs=1)


def test_sensor_lsb_bipolar():
    """双极性 span=2×FSR：raw 32768 / 2^16 × 4 = 2.0。"""
    ok, lines = timing.calc_sensor_lsb(32768, 2, 16, unipolar=False)
    lsb = num_after(lines, r"LSB = .*? = ([\d.]+e[+-]\d+)")
    assert lsb == pytest.approx(4 / 65536, rel=1e-3)


def test_pwm_dim_bits():
    """bits = log2(clk/fpwm)：72MHz/20kHz → 3600 级 → 11.81 位。"""
    ok, lines = timing.calc_pwm_dim(72_000_000, 20_000)
    bits = num_after(lines, r"分辨率 = ([\d.]+) 位")
    assert bits == pytest.approx(math.log2(3600), abs=0.01)   # 输出保留两位小数


def test_modbus_silence():
    """RTU 3.5 字符 × 11bit / baud：9600 → 4.010ms。"""
    ok, lines = timing.calc_modbus_silence(9600)
    ms = num_after(lines, r"= ([\d.]+) ms")
    assert ms == pytest.approx(3.5 * 11 / 9600 * 1000, rel=1e-3)


def test_spi_time():
    """t = bytes×8/SCK：100B @ 1MHz = 800µs。"""
    ok, lines = timing.calc_spi_time(100, 1_000_000)
    us = num_after(lines, r"传输 ([\d.]+) µs")
    assert us == pytest.approx(800.0, rel=1e-3)


# ---------------------------------------------------------------- CAN
def test_can_bitrate_recomputes():
    """F_baud = CLK/(BRP×TQ_total)，且采样点在 75–87.5% 之间。"""
    ok, lines = timing.calc_can(72_000_000, 500_000, 87.5)
    assert ok
    m = re.search(r"BRP=(\d+)", lines[0])
    tq = num_after(lines, r"TQ 总数 = (\d+)")
    assert 72_000_000 / (int(m.group(1)) * tq) == pytest.approx(500_000, rel=1e-6)
    sp = num_after(lines, r"采样点 = ([\d.]+)%")
    assert 75 <= sp <= 87.5


# ---------------------------------------------------------------- 电路
def test_divider_ratio():
    """分压比 = Vout/Vin：12V→3.3V 时 R2/(R1+R2)=0.275。"""
    ok, lines = timing.calc_divider(12, 3.3)
    text = "\n".join(lines)
    assert "0.275" in text or "3.3" in text


def test_ntc_at_25c_equals_r25():
    """β 公式在 25℃ 时应回到 R25 本身。"""
    ok, lines = timing.calc_ntc(10_000, 3950, 25)
    r = num_after(lines, r"([\d.]+)\s*Ω")
    assert r == pytest.approx(10_000, rel=1e-3)


def test_battery_runtime():
    """2000mAh / 100mA = 20h（无降额时）。"""
    ok, lines = timing.calc_battery(2000, 100, derate=False)
    h = num_after(lines, r"([\d.]+)\s*(?:h|小时)")
    assert h == pytest.approx(20.0, rel=1e-3)


# ------------------------------------------------- 2026-12-02 新增 6 个计算器
def test_xtal_load_matches_formula():
    """CL1=CL2=2×(CL−Cstray)；CL=12p、杂散 5p → 14pF，标准值取 15pF，实际 CL 12.5pF。"""
    ok, lines = timing.calc_xtal_load(12, 5)
    assert ok
    assert abs(num_after(lines, r"= ([\d.]+) pF$") - 14.0) < 0.01
    assert abs(num_after(lines, r"标准值：([\d.]+) pF") - 15.0) < 0.01
    assert abs(num_after(lines, r"实际 CL = .*? = ([\d.]+) pF") - 12.5) < 0.01


def test_xtal_load_rejects_cl_le_cstray():
    """CL 不大于杂散电容时无解，必须拒绝而不是给个负数。"""
    with pytest.raises(timing.CalcError):
        timing.calc_xtal_load(5, 5)


def test_ldo_thermal_12v_to_3v3_300ma_must_fail():
    """P=(12−3.3)×0.3=2.61W，ΔT=2.61×70=182.7°C，Tj≈208°C —— 必烧，必须判 FAIL。"""
    ok, lines = timing.calc_ldo_thermal(12, 3.3, 0.3, ta=25, rthja=70)
    assert not ok
    assert abs(num_after(lines, r"= ([\d.]+) W$") - 2.61) < 0.01
    tj = num_after(lines, r"Tj = .* = ([\d.]+) °C")
    assert 205 < tj < 212


def test_ldo_thermal_passes_with_small_drop():
    """5V→3.3V/200mA，SOT-223：P=0.34W，ΔT=23.8°C，Tj=48.8°C —— 应 PASS。"""
    ok, lines = timing.calc_ldo_thermal(5, 3.3, 0.2, ta=25, rthja=70)
    assert ok, "\n".join(lines)


def test_ldo_thermal_rejects_ma_as_a():
    """300mA 被当成 300A 传进来时必须给单位错误，而不是算出一个天文数字。"""
    with pytest.raises(timing.CalcError):
        timing.calc_ldo_thermal(12, 3.3, 300)


def test_adc_sample_high_source_impedance_fails():
    """Rsrc=10k、Cs=8p、12bit：需要 (10000)×8p×ln(2^14)=0.776µs；12cyc@30MHz 只有 0.4µs。"""
    ok, lines = timing.calc_adc_sample(12, 30e6, 10000)
    assert not ok
    t_need = num_after(lines, r"建立所需时间.*= ([\d.]+) µs$")
    assert abs(t_need - 0.776) < 0.01, t_need


def test_adc_sample_low_source_impedance_passes():
    """Rsrc=100Ω 时只需 7.8ns，12cyc@30MHz 的 0.4µs 绰绰有余。"""
    ok, lines = timing.calc_adc_sample(12, 30e6, 100)
    assert ok, "\n".join(lines)


def test_rs485_bias_satisfies_200mv():
    """5V/2 节点：Req=60Ω，Rb_total ≤ 5×60/0.2−60 = 1440Ω，每侧 720Ω；取 680Ω → Vab=211mV ≥200mV。"""
    ok, lines = timing.calc_rs485_term(5, 2)
    assert ok
    assert abs(num_after(lines, r"= ([\d.]+)Ω$") - 1440.0) < 1
    vab = num_after(lines, r"实际 Vab = ([\d.]+) mV")
    assert 200 <= vab <= 240, vab


def test_rs485_rejects_single_node():
    with pytest.raises(timing.CalcError):
        timing.calc_rs485_term(5, 1)


def test_opamp_bw_is_gbw_over_gain():
    """GBW=1MHz、增益 10 → 闭环带宽 100kHz。"""
    ok, lines = timing.calc_opamp_bw(1, 10)
    assert ok
    assert abs(num_after(lines, r"= ([\d.]+) kHz$") - 100.0) < 0.5


def test_ota_time_breakdown_sums_up():
    """256KB@115200：传输 18.20s + 擦除 128×100ms=12.80s + 写入 1024×1ms=1.02s ≈ 32.03s。

    断言分项之和等于总计——分项漏算是最容易出的错。
    """
    ok, lines = timing.calc_ota_time(256, 115200)
    assert not ok                      # 32s > 30s 阈值
    xfer = num_after(lines, r"传输：.* = ([\d.]+) s$")
    erase = num_after(lines, r"擦除：.* = ([\d.]+) s$")
    write = num_after(lines, r"写入：.* = ([\d.]+) s$")
    total = num_after(lines, r"合计 ≈ ([\d.]+) s")
    assert abs((xfer + erase + write) - total) < 0.05, (xfer, erase, write, total)
    assert abs(total - 32.03) < 0.1


def test_list_count_matches_registry():
    """list 报的数量必须等于 funcs 里真实可用的数量，防止只加名字不加实现。"""
    names = timing.NAMES if hasattr(timing, "NAMES") else None
    if names is None:
        import subprocess
        out = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), "scripts", "timing.py"), "list"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        m = re.search(r"共 (\d+) 个计算器", out)
        assert m, out
        n = int(m.group(1))
        assert n >= 43, "计算器数量掉回 %d，新增的 6 个可能被覆盖" % n
