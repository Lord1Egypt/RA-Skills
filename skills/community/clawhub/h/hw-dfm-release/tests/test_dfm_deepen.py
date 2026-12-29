# -*- coding: utf-8 -*-
"""hw-dfm-release 深化脚本测试：IPC-D-356A 比对 + 阻抗四件套 Readme。"""
import io
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ipc356_check as IPC  # noqa: E402
import impedance_readme as IMP  # noqa: E402


def test_ipc_parse_and_nets_clean_and_gerber_clean():
    ipcp = os.path.join(ROOT, "examples", "ipc_sample_clean.d356")
    pins = os.path.join(ROOT, "examples", "ipc_pins_clean.json")
    pr = IPC.parse_ipc_d356(ipcp, default_units="MM", dec_places=4, explicit_units=True)
    assert pr["pointCount"] == 4
    assert pr["unitScaleStatus"] == "EXPLICIT_CLI_UNITS"
    r1 = next(p for p in pr["points"] if p["refdes"] == "R1" and p["pin"] == "1")
    assert abs(r1["xMm"] - 10.0) < 1e-9 and r1["net"] == "NET_A"
    exp = json.load(io.open(pins, encoding="utf-8"))
    out_n = IPC.check_nets(pr, exp)
    assert out_n["summary"]["errors"] == 0 and out_n["summary"]["warnings"] == 0, out_n
    gdir = os.path.join(ROOT, "examples", "ipc_gerber_clean")
    out_g = IPC.check_gerber(pr, gdir)
    assert out_g["summary"]["errors"] == 0 and out_g["summary"]["warnings"] == 0, out_g
    assert out_g["ipcPointsWithinTolerance"] == 4


def test_ipc_nets_mismatch_caught_and_gerber_shift_warns():
    ipcp = os.path.join(ROOT, "examples", "ipc_sample_clean.d356")
    pr = IPC.parse_ipc_d356(ipcp, default_units="MM", dec_places=4, explicit_units=True)
    bad_exp = {"pins": {"R1.1": "SHORTED_NET"}}
    out_n = IPC.check_nets(pr, bad_exp)
    assert any(f["id"] == "IPC-PIN-NET-MISMATCH" and f["severity"] == "ERROR" for f in out_n["findings"])
    # 未显式给 units 时 unitScaleStatus 必须提示确认，不冒充已声明
    pr_def = IPC.parse_ipc_d356(ipcp, default_units="INCH", dec_places=4, explicit_units=False)
    assert pr_def["unitScaleStatus"] == "ASSUMED_DEFAULT_CONFIRM_REQUIRED"


def test_ipc_gerber_off_flash_warns_via_cli_strict(tmp_path):
    gdir = tmp_path / "g"
    gdir.mkdir()
    io.open(gdir / "board-F_Cu.gtl", "w", encoding="utf-8").write(
        "%FSLAX44Y44*%\n%MOMM*%\n%ADD10C,0.8*%\nD10*\n"
        "X150000Y150000D03*\nX250000Y150000D03*\nX150000Y250000D03*\nX250000Y250000D03*\nM02*\n")
    ipcp = os.path.join(ROOT, "examples", "ipc_sample_clean.d356")
    out = IPC.main(["gerber", "--ipc", ipcp, "--gerber", str(gdir), "--units", "MM", "--dec-places", "4"])
    assert out == 0  # 默认 WARN 不阻断
    out_strict = IPC.main(["gerber", "--ipc", ipcp, "--gerber", str(gdir), "--units", "MM", "--dec-places", "4", "--strict"])
    assert out_strict == 1


def test_impedance_clean_pp_lower_bound_and_cli_out(tmp_path):
    spec_p = os.path.join(ROOT, "examples", "impedance_clean.json")
    spec = json.load(io.open(spec_p, encoding="utf-8"))
    r = IMP.build_impedance_readme(spec)
    assert r["passedParameterCheck"] and abs(r["ppLowerBoundMm"] - 0.19) < 1e-9
    assert len(r["impedanceLines"]) == 4
    out_f = tmp_path / "read.md"
    assert IMP.main(["--spec", spec_p, "--out", str(out_f)]) == 0
    assert len(out_f.read_text(encoding="utf-8").splitlines()) == 4


def test_impedance_four_piece_gaps_rejected():
    base = json.load(io.open(os.path.join(ROOT, "examples", "impedance_clean.json"), encoding="utf-8"))
    b1 = json.loads(json.dumps(base)); b1["material"]["tdsNumber"] = ""
    assert not IMP.build_impedance_readme(b1)["passedParameterCheck"]
    b2 = json.loads(json.dumps(base)); b2["prepreg"]["toleranceMm"] = None
    assert not IMP.build_impedance_readme(b2)["passedParameterCheck"]
    b3 = json.loads(json.dumps(base)); b3["couponDistanceMm"] = 12.0
    r3 = IMP.build_impedance_readme(b3)
    assert not r3["passedParameterCheck"]
    assert any(f["id"] == "IMP-COUPON-DISTANCE" for f in r3["findings"])
    b4 = json.loads(json.dumps(base)); b4["copper"]["etchedTargetMm"] = True  # bool 拒冒充数值
    assert not IMP.build_impedance_readme(b4)["passedParameterCheck"]
