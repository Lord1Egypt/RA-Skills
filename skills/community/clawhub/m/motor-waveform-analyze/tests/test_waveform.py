# -*- coding: utf-8 -*-
"""波形判读测试：期望值全部手算，不读工具输出当断言源。

合成样本 known_harmonics.csv：50Hz 基波 10A + 5次 3A + 7次 1.5A，fs=5000Hz。
手算 THD = sqrt(3²+1.5²)/10 × 100% = 33.541%。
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
CLI = os.path.join(ROOT, "scripts", "waveform.py")
SAMPLE = os.path.join(HERE, "samples", "known_harmonics.csv")

_spec = importlib.util.spec_from_file_location("wf", CLI)
wf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wf)


def run(args, expect=0):
    out = subprocess.run([sys.executable, CLI] + args, capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == expect, out.stdout + out.stderr
    return json.loads(out.stdout)


def test_dft_recovers_known_amplitudes():
    """手算：基波10A、5次3A、7次1.5A；DFT 必须还原。"""
    times, phases, _ = wf.read_csv(SAMPLE, 0, [1])
    dt = wf.uniform_dt(times)
    mags = wf.dft_magnitudes(phases[1], 13, 50, dt)
    assert mags[1] == pytest.approx(10.0, abs=1e-6)
    assert mags[5] == pytest.approx(3.0, abs=1e-6)
    assert mags[7] == pytest.approx(1.5, abs=1e-6)
    assert mags[2] == pytest.approx(0.0, abs=1e-6)


def test_thd_hand_calculated():
    """THD = sqrt(9+2.25)/10 = 33.541%。"""
    r = run(["--csv", SAMPLE, "--fundamental", "50"])["phases"][0]
    assert r["thd_percent"] == pytest.approx(math.sqrt(3 ** 2 + 1.5 ** 2) / 10 * 100, abs=0.01)
    assert r["dominant_harmonics"][0]["order"] == 5


def test_dc_offset_removed():
    """叠 2A 直流偏置，THD 与基波幅值不应改变（DFT 前减均值）。"""
    tmp = os.path.join(HERE, "samples", "with_dc.csv")
    with open(SAMPLE, encoding="utf-8") as f:
        lines = f.readlines()
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(lines[0])
        for ln in lines[1:]:
            t, v = ln.strip().split(",")
            f.write("%s,%s\n" % (t, float(v) + 2.0))
    r = run(["--csv", tmp, "--fundamental", "50"])["phases"][0]
    assert r["dc_offset"] == pytest.approx(2.0, abs=1e-6)
    assert r["fundamental_peak"] == pytest.approx(10.0, abs=1e-6)
    assert r["thd_percent"] == pytest.approx(33.541, abs=0.01)
    os.remove(tmp)


def test_low_sample_rate_fails_closed():
    """采样率不足最高谐波 Nyquist → UNVERIFIED，不假报 PASS。"""
    r = run(["--csv", SAMPLE, "--fundamental", "50", "--max-harmonic", "200"])["phases"][0]
    assert r["verdict"]["status"] == "UNVERIFIED"
    assert "采样率" in r["verdict"]["reason"]


def test_non_uniform_sampling_rejected():
    """非等间隔 CSV 必须拒绝，不能硬做 DFT。"""
    tmp = os.path.join(HERE, "samples", "nonuniform.csv")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write("time_s,ia_A\n")
        for i in range(40):
            t = i * 0.0002 + (0.001 if i > 20 else 0)  # 中段跳变
            f.write("%.9f,%.6f\n" % (t, math.sin(2 * math.pi * 50 * t)))
    d = run(["--csv", tmp, "--fundamental", "50"], expect=1)
    assert "等间隔" in d["error"]
    os.remove(tmp)


def test_boundary_notice_present():
    """必须声明 IEEE 519 阈值不适用于电机相电流——防误用。"""
    r = run(["--csv", SAMPLE, "--fundamental", "50"])
    assert "不套" in r["boundary_notice"]
    assert "PCC" in r["boundary_notice"]
