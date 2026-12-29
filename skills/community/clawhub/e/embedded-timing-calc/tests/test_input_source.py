# -*- coding: utf-8 -*-
"""A7 {value, unit, source} 输入契约测试（严格模式 opt-in，默认裸数字行为不变）。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "timing.py")
EX = os.path.join(ROOT, "examples")


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=30)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def test_default_bare_number_still_works():
    rc, out = run("uart", "--pclk", "72000000", "--baud", "115200")
    assert rc == 0 and "BRR" in out, out


def test_strict_rejects_bare_cli_number():
    spec = os.path.join(EX, "timing_inputs_uart.json")
    rc, out = run("--strict-input", "--input-spec", spec, "uart", "--baud", "9600")
    assert rc == 2 and "裸数字" in out, out


def test_strict_with_triplets_succeeds_and_echoes_source(tmp_path):
    spec = os.path.join(EX, "timing_inputs_uart.json")
    rc, out = run("--format", "json", "--strict-input", "--input-spec", spec, "uart")
    assert rc == 0, out
    d = json.loads(out)
    assert d["pass"] is True
    assert d["inputsWithSource"]["pclk"]["unit"] == "Hz"
    assert "datasheet" in d["inputsWithSource"]["pclk"]["source"]


def test_missing_unit_or_source_rejected(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"pclk": {"value": 72000000, "unit": "Hz"}}), encoding="utf-8")
    rc, out = run("--input-spec", str(bad), "uart", "--baud", "115200")
    assert rc == 2 and "source" in out, out


def test_risk_label_opt_in_only():
    rc, out = run("--format", "json", "--strict-input", "--input-spec", os.path.join(EX, "timing_inputs_uart.json"), "uart")
    assert rc == 0 and "riskLabel" not in json.loads(out), out
    rc2, out2 = run("--format", "json", "--risk-label", "--strict-input", "--input-spec", os.path.join(EX, "timing_inputs_uart.json"), "uart")
    assert rc2 == 0 and json.loads(out2)["riskLabel"] == "Read-Only / Headless", out2
