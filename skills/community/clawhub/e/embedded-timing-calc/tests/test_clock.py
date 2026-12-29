# -*- coding: utf-8 -*-
"""时钟树求解器回归测试。

期望值来自芯片手册的已知配置，不拿工具输出当答案：
  - STM32F407 8MHz→168MHz：M=8,N=336,P=2,Q=7；APB1/4=42，APB2/2=84，5WS（RM0090）
  - STM32F103 8MHz→72MHz：PLLMUL=9；APB1/2=36，2WS（RM0008）
  - STM32G431 16MHz→170MHz：M=4,N=85,P=2；APB1/1=170（RM0440）

运行：python -m pytest tests -q
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import clock_solver  # noqa: E402


def test_f407_8m_168m_canonical():
    r = clock_solver.solve("STM32F407", 8_000_000, 168_000_000, need_usb=True)
    s = r["solutions"][0]
    assert (s["m"], s["n"], s["p"], s["q"]) == (8, 336, 2, 7)
    assert s["sysclk"] == pytest.approx(168e6)
    assert s["hclk"] == pytest.approx(168e6)
    assert s["pclk1"] == pytest.approx(42e6)
    assert s["pclk2"] == pytest.approx(84e6)
    assert s["flash_ws"] == 5


def test_f407_25m_168m_uses_1mhz_input():
    r = clock_solver.solve("STM32F407", 25_000_000, 168_000_000)
    s = r["solutions"][0]
    assert s["m"] == 25, "25MHz/25=1MHz，落在 1–2MHz 输入窗"
    assert s["sysclk"] == pytest.approx(168e6)


def test_f407_target_over_max_warns():
    r = clock_solver.solve("STM32F407", 8_000_000, 200_000_000)
    assert r["solutions"][0]["sysclk"] == pytest.approx(168e6)
    assert r["warnings"], "目标超上限必须明确告警，不能静默给最近值"


def test_f103_8m_72m():
    r = clock_solver.solve("STM32F103", 8_000_000, 72_000_000)
    s = r["solutions"][0]
    assert s["mul"] == 9
    assert s["pclk1"] == pytest.approx(36e6)
    assert s["pclk2"] == pytest.approx(72e6)
    assert s["flash_ws"] == 2


def test_f103_16m_hits_72m_via_hse_div2():
    """16MHz 直接 ×4=64、×5=80 超限；但 HSE/2=8MHz ×9=72 是合法路径。"""
    r = clock_solver.solve("STM32F103", 16_000_000, 72_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(72e6)
    assert s["hse_div2"] is True
    assert s["mul"] == 9


def test_f103_5m_cannot_hit_72m_exactly():
    """5MHz 的整数倍：×14=70、×15=75 超限；/2 后 ×16=40，都到不了 72。"""
    r = clock_solver.solve("STM32F103", 5_000_000, 72_000_000)
    assert r["solutions"][0]["sysclk"] != pytest.approx(72e6)


def test_g431_16m_170m():
    r = clock_solver.solve("STM32G431", 16_000_000, 170_000_000)
    s = r["solutions"][0]
    assert (s["m"], s["n"], s["p"]) == (4, 85, 2)
    assert s["pclk1"] == pytest.approx(170e6)
    assert s["flash_ws"] == 4, "G4 Range1 boost 170MHz 应为 4WS"


def test_unknown_chip_refuses():
    with pytest.raises(clock_solver.ClockError) as ei:
        clock_solver.solve("STM32X999", 8_000_000, 480_000_000)
    assert ei.value.code == "E_CHIP_UNKNOWN"


def test_h7_ioc_validation_and_no_solve(tmp_path):
    """H7 的 .ioc 只有 VCOInput1/VCO1Output，没有 PLLM/PLLN。"""
    p = tmp_path / "h7.ioc"
    p.write_text("""Mcu.Name=STM32H743XIHx
RCC.SYSCLKFreq_VALUE=400000000
RCC.AHB12Freq_Value=200000000
RCC.APB1Freq_Value=100000000
RCC.APB2Freq_Value=100000000
RCC.VCOInput1Freq_Value=5000000
RCC.VCO1OutputFreq_Value=800000000
""", encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["sysclk"] == pytest.approx(400e6)
    assert data["solution"]["hclk"] == pytest.approx(200e6)
    r = clock_solver.solve("STM32H743", 25_000_000, 400_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(400e6)
    assert 192e6 <= s["vco"] <= 836e6
    assert s["p"] % 2 == 0, "H7 的 PLL1P 只能偶数"


def test_h5_solve_generic_pll():
    r = clock_solver.solve("STM32H563", 8_000_000, 250_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(250e6)
    assert 128e6 <= s["vco"] <= 560e6
    assert s["p"] % 2 == 0
    assert 1 <= s["m"] <= 63 and 4 <= s["n"] <= 512


def test_u0_solve_uses_p_divider():
    r = clock_solver.solve("STM32U083", 16_000_000, 56_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(56e6)
    assert 96e6 <= s["vco"] <= 344e6
    assert 2 <= s["p"] <= 32
    assert 1 <= s["m"] <= 8 and 4 <= s["n"] <= 127


def test_u5_solve_uses_r_divider():
    r = clock_solver.solve("STM32U5A5", 16_000_000, 160_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(160e6)
    assert s["r"] in (1, 2), "U5 的 SYSCLK 走 PLL1R，R=1 或 2 都可"
    assert s["vco"] / s["r"] == pytest.approx(160e6)
    assert s["p"] is None


def test_h5_ioc_validation(tmp_path):
    p = tmp_path / "h5.ioc"
    p.write_text("""Mcu.Name=STM32H563ZITx
RCC.HSE_VALUE=8000000
RCC.PLLM=4
RCC.PLLN=250
RCC.SYSCLKFreq_VALUE=250000000
RCC.AHBFreq_Value=250000000
RCC.APB1Freq_Value=250000000
RCC.APB2Freq_Value=250000000
RCC.VCOInputFreq_Value=4000000
RCC.VCOOutputFreq_Value=500000000
""", encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["sysclk"] == pytest.approx(250e6)
    assert data["solution"]["pclk1"] == pytest.approx(250e6)


def test_u5_ioc_uses_r_divider_not_pll1p(tmp_path):
    """U5 的 SYSCLK 来自 PLL1R；PLL1P=8 是另一路输出，不能当系统分频。"""
    p = tmp_path / "u5.ioc"
    p.write_text("""Mcu.Name=STM32U5A5ZJTxQ
RCC.HSE_VALUE=16000000
RCC.PLLN=20
RCC.PLL1P=8
RCC.SYSCLKFreq_VALUE=160000000
RCC.AHBFreq_Value=160000000
RCC.APB1Freq_Value=160000000
RCC.APB2Freq_Value=160000000
RCC.VCOInputFreq_Value=16000000
RCC.VCOOutputFreq_Value=320000000
""", encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["sysclk"] == pytest.approx(160e6)
    assert data["solution"]["p"] == 2, "应按 VCO/SYSCLK 反推 P=2，而不是用 PLL1P=8"


def test_h5_overclock_rejected(tmp_path):
    p = tmp_path / "h5_bad.ioc"
    p.write_text("""Mcu.Name=STM32H563ZITx
RCC.SYSCLKFreq_VALUE=300000000
RCC.AHBFreq_Value=300000000
RCC.VCOInputFreq_Value=4000000
RCC.VCOOutputFreq_Value=600000000
""", encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert not ok
    assert any("超过上限" in e for e in data["errors"])


def test_xtal_out_of_range():
    with pytest.raises(clock_solver.ClockError) as ei:
        clock_solver.solve("STM32F103", 32_000_000, 72_000_000)
    assert ei.value.code == "E_XTAL"


IOC_OK = """Mcu.Name=STM32F407VGTx
RCC.HSE_VALUE=8000000
RCC.PLLSourceVirtual=RCC_PLLSOURCE_HSE
RCC.PLLM=8
RCC.PLLN=336
RCC.PLLP=DIV2
RCC.PLLQ=DIV7
RCC.AHBCLKDivider=RCC_SYSCLK_DIV1
RCC.APB1CLKDivider=RCC_HCLK_DIV4
RCC.APB2CLKDivider=RCC_HCLK_DIV2
"""


def test_ioc_parse_and_validate_ok(tmp_path):
    p = tmp_path / "ok.ioc"
    p.write_text(IOC_OK, encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    assert ioc["RCC.PLLM"] == "8"
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    assert cfg["m"] == 8 and cfg["n"] == 336 and cfg["q"] == 7
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["pclk1"] == pytest.approx(42e6)
    assert data["solution"]["flash_ws"] == 5


def test_ioc_wrong_apb1_divider_rejected(tmp_path):
    bad = IOC_OK.replace("RCC.APB1CLKDivider=RCC_HCLK_DIV4", "RCC.APB1CLKDivider=RCC_HCLK_DIV1")
    p = tmp_path / "bad.ioc"
    p.write_text(bad, encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert not ok
    assert any("PCLK1" in e or "APB1" in e for e in data["errors"])


def test_rcc_codegen_contains_expected_fields():
    r = clock_solver.solve("STM32F407", 8_000_000, 168_000_000, need_usb=True)
    code = clock_solver.generate_rcc("STM32F407", r["solutions"][0])
    assert "PLLM = 8" in code
    assert "PLLN = 336" in code
    assert "PLLQ = 7" in code
    assert "FLASH_LATENCY_5" in code


# 以下三条来自本机 113 个真实 CubeMX .ioc 的实测形态（2026-12-02）
IOC_G4_REAL = """Mcu.Name=STM32G431C(6-8-B)Ux
RCC.HSE_VALUE=24000000
RCC.PLLM=RCC_PLLM_DIV4
RCC.PLLN=85
RCC.SYSCLKFreq_VALUE=170000000
RCC.VCOInputFreq_Value=4000000
RCC.VCOOutputFreq_Value=340000000
"""

IOC_F103_REAL = """Mcu.Name=STM32F103C(8-B)Tx
RCC.PLLMUL=RCC_PLL_MUL9
RCC.PLLSourceVirtual=RCC_PLLSOURCE_HSE
RCC.SYSCLKFreq_VALUE=72000000
"""


def test_g4_real_shape_derives_p_and_defaults_to_hsi(tmp_path):
    """真实 G4 .ioc 不写 PLLP，PLLM 是 RCC_PLLM_DIV4，且默认走 HSI。"""
    p = tmp_path / "g4.ioc"
    p.write_text(IOC_G4_REAL, encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    assert cfg["m"] == 4 and cfg["n"] == 85
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["p"] == 2
    assert data["solution"]["sysclk"] == pytest.approx(170e6)
    assert data["solution"]["fin"] == pytest.approx(4e6), "源是 HSI 16MHz/4，不是 HSE 24MHz/4"


def test_f103_real_shape_missing_hse_defaults_to_8m(tmp_path):
    """真实 F103 .ioc 常常不写 HSE_VALUE；按默认 8MHz 校验并标注假设。"""
    p = tmp_path / "f103.ioc"
    p.write_text(IOC_F103_REAL, encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["sysclk"] == pytest.approx(72e6)
    assert any("HSE_VALUE" in a for a in data["assumptions"])


def test_missing_apb1_divider_is_unverified_not_failure(tmp_path):
    """缺 APB1 分频键不等于 /1：没有证据时标未验证，不能判超频。"""
    p = tmp_path / "f103_nodiv.ioc"
    p.write_text(IOC_F103_REAL, encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    assert data["solution"]["sysclk"] == pytest.approx(72e6)
    assert "APB1" in data["solution"]["unverified_bus"]


def test_computed_vs_declared_mismatch_is_failure(tmp_path):
    """PLLMUL=16 算出来 128MHz，.ioc 声明 72MHz：必须失败，不能只警告。"""
    p = tmp_path / "f103_bad.ioc"
    p.write_text(IOC_F103_REAL.replace("RCC_PLL_MUL9", "RCC_PLL_MUL16"), encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert not ok
    assert any("不一致" in e or "超过上限" in e for e in data["errors"])


def _run(args):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "timing.py")] + args,
        capture_output=True, text=True, encoding="utf-8", env=env)


def test_cli_exit_codes():
    ok = _run(["clock", "--chip", "STM32F103", "--xtal", "8000000", "--target", "72000000"])
    assert ok.returncode == 0, ok.stdout + ok.stderr
    over = _run(["clock", "--chip", "STM32F407", "--xtal", "8000000", "--target", "200000000"])
    assert over.returncode == 1
    unknown = _run(["clock", "--chip", "STM32X999", "--xtal", "8000000", "--target", "480000000"])
    assert unknown.returncode == 3
    missing = _run(["clock", "--chip", "STM32F407"])
    assert missing.returncode == 2


def test_cli_json_has_schema_fields():
    import json
    p = _run(["clock", "--chip", "STM32F407", "--xtal", "8000000",
              "--target", "168000000", "--usb", "--json"])
    assert p.returncode == 0, p.stdout + p.stderr
    d = json.loads(p.stdout)
    assert d["calc"] == "clock"
    assert d["pass"] is True
    assert d["solutions"][0]["m"] == 8


def test_vco_window_rejects(tmp_path):
    """VCO 窗口来自 DS：H5 128-560、H7 192-960（PLL1 wide）、U5 128-544。"""
    cases = [
        ("STM32H563ZITx", 600_000_000, 300_000_000),
        ("STM32H743XIHx", 970_000_000, 485_000_000),
        ("STM32U5A5ZJTxQ", 600_000_000, 300_000_000),
    ]
    for chip_name, vco, sysclk in cases:
        p = tmp_path / ("vco_%s.ioc" % chip_name)
        p.write_text(
            "Mcu.Name=%s\n"
            "RCC.SYSCLKFreq_VALUE=%d\n"
            "RCC.AHBFreq_Value=%d\n"
            "RCC.APB1Freq_Value=%d\n"
            "RCC.APB2Freq_Value=%d\n"
            "RCC.VCOInputFreq_Value=4000000\n"
            "RCC.VCOOutputFreq_Value=%d\n"
            % (chip_name, sysclk, sysclk, sysclk, sysclk, vco), encoding="utf-8")
        ioc = clock_solver.parse_ioc(str(p))
        chip = clock_solver.load_chip(ioc["Mcu.Name"])
        cfg = clock_solver.config_from_ioc(ioc)
        ok, lines, data = clock_solver.validate_config(chip, cfg)
        assert not ok, chip_name
        assert any("VCO" in e for e in data["errors"]), (chip_name, data["errors"])


def test_flash_wait_tables(tmp_path):
    """Flash 等待表来自 RM：H5 VOS0 5WS@250、H7 VOS0 4WS@240、G4 4WS@170、U5 0WS@160、L431 4WS@80、U083 2WS@56。"""
    cases = [
        ("STM32H563ZITx", 250_000_000, 250_000_000, 5),
        ("STM32H743XIHx", 400_000_000, 240_000_000, 4),
        ("STM32G431CBTx", 170_000_000, 170_000_000, 4),
        ("STM32U5A5ZJTxQ", 160_000_000, 160_000_000, 0),
        ("STM32L431RCTx", 80_000_000, 80_000_000, 4),
        ("STM32U083RCTx", 56_000_000, 56_000_000, 2),
    ]
    for chip_name, sysclk, hclk, want_ws in cases:
        p = tmp_path / ("fw_%s.ioc" % chip_name)
        p.write_text(
            "Mcu.Name=%s\n"
            "RCC.SYSCLKFreq_VALUE=%d\n"
            "RCC.AHBFreq_Value=%d\n"
            "RCC.APB1Freq_Value=%d\n"
            "RCC.APB2Freq_Value=%d\n"
            "RCC.VCOInputFreq_Value=4000000\n"
            "RCC.VCOOutputFreq_Value=%d\n"
            % (chip_name, sysclk, hclk, min(hclk, 120_000_000), min(hclk, 120_000_000), sysclk * 2), encoding="utf-8")
        ioc = clock_solver.parse_ioc(str(p))
        chip = clock_solver.load_chip(ioc["Mcu.Name"])
        cfg = clock_solver.config_from_ioc(ioc)
        ok, lines, data = clock_solver.validate_config(chip, cfg)
        assert ok, (chip_name, data["errors"])
        assert data["solution"]["flash_ws"] == want_ws, (chip_name, data["solution"]["flash_ws"])


def test_high_family_codegen_fields():
    cases = [
        ("STM32H563", 8_000_000, 250_000_000,
         ["RCC_PLL1_SOURCE_HSE", "RCC_PLL1_VCORANGE_WIDE", "APB3CLKDivider", "FLASH_LATENCY_5"]),
        ("STM32H743", 25_000_000, 400_000_000,
         ["RCC_PLLSOURCE_HSE", "RCC_PLL1VCOWIDE", "SYSCLKDivider", "APB4CLKDivider"]),
        ("STM32U5A5", 16_000_000, 160_000_000,
         ["RCC_PLLMBOOST_DIV1", "RCC_PLLVCIRANGE", "PLLR =", "APB3CLKDivider"]),
        ("STM32U083", 16_000_000, 56_000_000,
         ["RCC_PLLM_DIV", "RCC_PLLP_DIV", "APB1CLKDivider", "FLASH_LATENCY_2"]),
    ]
    for chip, xtal, target, tokens in cases:
        r = clock_solver.solve(chip, xtal, target)
        code = clock_solver.generate_rcc(chip, r["solutions"][0])
        for token in tokens:
            assert token in code, (chip, token, code[:400])


def test_f429_table_distinct_from_f407():
    """F429/F427/F437/F439 走 180 MHz 独立表；F405/F407 仍为 168 MHz。"""
    f407 = clock_solver.load_chip("STM32F407")
    f405 = clock_solver.load_chip("STM32F405")
    f429 = clock_solver.load_chip("STM32F429")
    assert f407["chip"] == "STM32F407"
    assert f407["sysclk_max"] == 168_000_000
    assert f405["sysclk_max"] == 168_000_000
    assert "STM32F429" not in (f407.get("aliases") or [])
    assert f429["chip"] == "STM32F429"
    assert f429["sysclk_max"] == 180_000_000
    for name in ("STM32F427", "STM32F437", "STM32F439", "STM32F429ZIT6"):
        c = clock_solver.load_chip(name)
        assert c["chip"] == "STM32F429", name
        assert c["sysclk_max"] == 180_000_000, name


def test_f429_8m_180m_canonical():
    r = clock_solver.solve("STM32F429", 8_000_000, 180_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(180e6)
    assert s["hclk"] == pytest.approx(180e6)
    assert s["pclk1"] == pytest.approx(45e6)
    assert s["pclk2"] == pytest.approx(90e6)
    assert s["flash_ws"] == 5
    assert abs(s["vco"] / s["p"] - 180e6) <= 1


def test_f407_cannot_reach_180m():
    r = clock_solver.solve("STM32F407", 8_000_000, 180_000_000)
    assert r["solutions"][0]["sysclk"] == pytest.approx(168e6)
    assert r["warnings"], "F407 目标 180 MHz 应告警并落在 168 MHz"


def test_f429_vs_f407_flash_wait_at_180m():
    """2.7-3.6 V 档：F429 表到 180 MHz/5WS；F407 表止于 168，180 MHz 查不到。
    同档下 168 MHz 两者都是 5 WS，不要假装 WS 数不同。"""
    f429 = clock_solver.load_chip("STM32F429")
    f407 = clock_solver.load_chip("STM32F407")
    assert clock_solver.flash_wait(f429, 180_000_000) == 5
    assert clock_solver.flash_wait(f407, 180_000_000) is None
    assert clock_solver.flash_wait(f407, 168_000_000) == 5
    assert clock_solver.flash_wait(f429, 168_000_000) == 5


def test_f429_rcc_codegen_overdrive_at_180m():
    """F429 8 MHz→180 MHz 必须按 RM0090 §5.1.4 写出 Scale 1 + 过驱。"""
    r = clock_solver.solve("STM32F429", 8_000_000, 180_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(180e6)
    assert s.get("overdrive") is True
    assert s["flash_ws"] == 5
    code = clock_solver.generate_rcc("STM32F429", s)
    assert "PWR_REGULATOR_VOLTAGE_SCALE1" in code
    assert "HAL_PWREx_EnableOverDrive" in code
    assert "FLASH_LATENCY_5" in code


def test_f429_rcc_codegen_no_overdrive_at_168m():
    r = clock_solver.solve("STM32F429", 8_000_000, 168_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(168e6)
    assert not s.get("overdrive")
    code = clock_solver.generate_rcc("STM32F429", s)
    assert "HAL_PWREx_EnableOverDrive" not in code
    # 手册出处注释里会提到 ODEN/ODSWEN，只禁止生成可执行过驱调用
    body = code.split("*/", 1)[-1]
    assert "EnableOverDrive" not in body
    assert "__HAL_PWR_VOLTAGESCALING_CONFIG" not in body


def test_f407_rcc_codegen_still_has_no_overdrive():
    r = clock_solver.solve("STM32F407", 8_000_000, 168_000_000, need_usb=True)
    code = clock_solver.generate_rcc("STM32F407", r["solutions"][0])
    assert "HAL_PWREx_EnableOverDrive" not in code
    assert "PLLM = 8" in code
    assert "FLASH_LATENCY_5" in code


def test_f429_flash_wait_voltage_ranges():
    """RM0090 Rev 22 Table 12。未给电压时默认 2.7-3.6 V（5 WS@180）。"""
    f429 = clock_solver.load_chip("STM32F429")
    assert clock_solver.flash_wait(f429, 180_000_000) == 5
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=3.3) == 5
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.7) == 5  # 交界取更高电压档
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.5) == 7
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.4) == 7
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.2) == 8
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.1) == 8
    assert clock_solver.flash_wait(f429, 180_000_000, vdd=2.0) is None
    assert clock_solver.flash_wait(f429, 168_000_000, vdd=2.0) == 8


def test_f429_default_voltage_warns_and_keeps_5ws():
    r = clock_solver.solve("STM32F429", 8_000_000, 180_000_000)
    assert r["solutions"][0]["flash_ws"] == 5
    assert r["solutions"][0].get("flash_voltage") == "2.7-3.6V"
    assert any("未指定 VDD" in n and "2.7-3.6" in n for n in r.get("notes") or [])
    # 缺省电压说明不是失败：不应因此把成功的 180 MHz 方案打成 warning-only 失败
    assert not any("未指定 VDD" in w for w in r.get("warnings") or [])


def test_f429_low_voltage_cannot_reach_180m():
    """1.8-2.1 V 无过驱，Table 12 止于 168 MHz。"""
    r = clock_solver.solve("STM32F429", 8_000_000, 180_000_000, vdd=2.0)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(168e6)
    assert not s.get("overdrive")
    assert s["flash_ws"] == 8
    assert r["warnings"]
    code = clock_solver.generate_rcc("STM32F429", s)
    assert "HAL_PWREx_EnableOverDrive" not in code


def test_f407_flash_wait_table11_optional_ranges():
    """Table 11 多电压档；2.7-3.6 V 既有点不变，168 MHz 仍为 5 WS。"""
    f407 = clock_solver.load_chip("STM32F407")
    assert clock_solver.flash_wait(f407, 168_000_000) == 5
    assert clock_solver.flash_wait(f407, 168_000_000, vdd=3.3) == 5
    assert clock_solver.flash_wait(f407, 168_000_000, vdd=2.5) == 6
    assert clock_solver.flash_wait(f407, 168_000_000, vdd=2.2) == 7
    assert clock_solver.flash_wait(f407, 168_000_000, vdd=2.0) is None
    assert clock_solver.flash_wait(f407, 160_000_000, vdd=2.0) == 7
    assert f407["sysclk_max"] == 168_000_000
    assert f407["bus"]["APB1_max"] == 42_000_000
    assert f407["bus"]["APB2_max"] == 84_000_000


def test_h7_codegen_clocktype_uses_real_hal_macros():
    """H7 HAL 没有 RCC_CLOCKTYPE_PCLK3/PCLK4，APB3/APB4 用 D1PCLK1/D3PCLK1。

    真实编译发现：H723 HAL 里只有 SYSCLK/HCLK/D1PCLK1/PCLK1/PCLK2/D3PCLK1，
    生成 PCLK3/PCLK4 会直接编译失败。
    """
    r = clock_solver.solve("STM32H743", 25_000_000, 400_000_000)
    code = clock_solver.generate_rcc("STM32H743", r["solutions"][0])
    assert "RCC_CLOCKTYPE_D3PCLK1" in code
    assert "RCC_CLOCKTYPE_PCLK3" not in code
    assert "RCC_CLOCKTYPE_PCLK4" not in code


def test_h743_480m_uses_vco_960_and_p2():
    """DS12110 Table 147：PLL1 VCO wide 到 960 MHz；480 MHz 用 VCO 960/P2。"""
    r = clock_solver.solve("STM32H743", 25_000_000, 480_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(480e6)
    assert s["vco"] == pytest.approx(960e6)
    assert s["p"] == 2
    assert s["hclk"] == pytest.approx(240e6)
    assert s["flash_ws"] == 4


def test_h723_550m_uses_p1_and_275_ahb():
    """H72x/H73x 的 PLL1P 允许 P=1；AHB 275、APB 137.5、Flash 3 WS。"""
    r = clock_solver.solve("STM32H723", 25_000_000, 550_000_000)
    s = r["solutions"][0]
    assert s["sysclk"] == pytest.approx(550e6)
    assert s["p"] == 1
    assert s["hclk"] == pytest.approx(275e6)
    assert s["pclk1"] == pytest.approx(137.5e6)
    assert s["flash_ws"] == 3


def test_h723_real_cube_ioc_480m(tmp_path):
    """本机真实 CubeMX .ioc 快照：H723 480 MHz，P=1，AHB 240，Flash 3 WS。"""
    p = tmp_path / "h723.ioc"
    p.write_text(
        "Mcu.Name=STM32H723VGTx\n"
        "RCC.SYSCLKFreq_VALUE=480000000\n"
        "RCC.HCLKFreq_Value=240000000\n"
        "RCC.APB1Freq_Value=120000000\n"
        "RCC.APB2Freq_Value=120000000\n"
        "RCC.APB3Freq_Value=120000000\n"
        "RCC.APB4Freq_Value=120000000\n"
        "RCC.VCOInput1Freq_Value=16000000\n"
        "RCC.VCO1OutputFreq_Value=480000000\n"
        "RCC.DIVM1=4\nRCC.DIVN1=30\nRCC.DIVP1=1\nRCC.DIVQ1=2\nRCC.DIVR1=2\n"
        "RCC.HPRE=RCC_HCLK_DIV2\nRCC.D1PPRE=RCC_APB3_DIV2\n"
        "RCC.D2PPRE1=RCC_APB1_DIV2\nRCC.D2PPRE2=RCC_APB2_DIV2\n"
        "RCC.D3PPRE=RCC_APB4_DIV2\nRCC.SYSCLKSource=RCC_SYSCLKSOURCE_PLLCLK\n",
        encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    s = data["solution"]
    assert s["sysclk"] == pytest.approx(480e6)
    assert s["p"] == 1
    assert s["hclk"] == pytest.approx(240e6)
    assert s["flash_ws"] == 3


def test_h7_codegen_roundtrip_480_550():
    """生成代码常量反算必须回到目标频率。"""
    cases = [
        ("STM32H743", 25_000_000, 480_000_000, 2, 960_000_000, 4),
        ("STM32H723", 25_000_000, 550_000_000, 1, 550_000_000, 3),
    ]
    for chip, xtal, target, p, vco, ws in cases:
        r = clock_solver.solve(chip, xtal, target)
        s = r["solutions"][0]
        code = clock_solver.generate_rcc(chip, s)
        assert s["sysclk"] == pytest.approx(target), chip
        assert s["vco"] == pytest.approx(vco), chip
        assert s["p"] == p, chip
        assert "PLLP = %d" % p in code, (chip, code[:400])
        assert "FLASH_LATENCY_%d" % ws in code, (chip, code[:400])


def test_h743_real_cube_ioc_480m(tmp_path):
    """公开 CubeMX .ioc 快照：H743 480 MHz，VCO 960 / P2，AHB 240，Flash 4 WS。"""
    p = tmp_path / "h743.ioc"
    p.write_text(
        "Mcu.Name=STM32H743ZITx\n"
        "RCC.SYSCLKFreq_VALUE=480000000\n"
        "RCC.HCLKFreq_Value=240000000\n"
        "RCC.APB1Freq_Value=120000000\n"
        "RCC.APB2Freq_Value=120000000\n"
        "RCC.APB3Freq_Value=120000000\n"
        "RCC.APB4Freq_Value=120000000\n"
        "RCC.VCOInput1Freq_Value=16000000\n"
        "RCC.VCO1OutputFreq_Value=960000000\n"
        "RCC.DIVM1=4\nRCC.DIVN1=60\nRCC.DIVP1=2\nRCC.DIVQ1=2\nRCC.DIVR1=2\n"
        "RCC.HPRE=RCC_HCLK_DIV2\nRCC.D1PPRE=RCC_APB3_DIV2\n"
        "RCC.D2PPRE1=RCC_APB1_DIV2\nRCC.D2PPRE2=RCC_APB2_DIV2\n"
        "RCC.D3PPRE=RCC_APB4_DIV2\nRCC.SYSCLKSource=RCC_SYSCLKSOURCE_PLLCLK\n",
        encoding="utf-8")
    ioc = clock_solver.parse_ioc(str(p))
    chip = clock_solver.load_chip(ioc["Mcu.Name"])
    cfg = clock_solver.config_from_ioc(ioc)
    ok, lines, data = clock_solver.validate_config(chip, cfg)
    assert ok, data["errors"]
    s = data["solution"]
    assert s["sysclk"] == pytest.approx(480e6)
    assert s["vco"] == pytest.approx(960e6)
    assert s["p"] == 2
    assert s["hclk"] == pytest.approx(240e6)
    assert s["flash_ws"] == 4
