# -*- coding: utf-8 -*-
"""hw-dfm-release 离线回归测试（pytest 或直接 python tests/test_dfm.py 均可）。"""
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import dfm_check as D  # noqa: E402


def _make_gerber_dir(td, name="g", shift=(0.0, 0.0), drill_scale=1.0, add_gko=True, copper_count=2):
    d = os.path.join(td, name)
    os.makedirs(d, exist_ok=True)
    pts = [(10.0 + (i % 4) * 5.0, 10.0 + (i // 4) * 5.0) for i in range(12)]

    def mm(v):
        return str(int(round(v * 10000)))

    gtl = "%FSLAX24Y24*%MOMM*%\nADD10C,1.0*%\nD10*\n" + "".join(f"X{mm(x)}Y{mm(y)}D03*\n" for x, y in pts) + "M02*\n"
    gbl = "%FSLAX24Y24*%MOMM*%\nADD10C,1.0*%\nD10*\n" + "".join(f"X{mm(x)}Y{mm(y)}D03*\n" for x, y in reversed(pts)) + "M02*\n"
    open(os.path.join(d, "board-F_Cu.gtl"), "w").write(gtl)
    if copper_count >= 2:
        open(os.path.join(d, "board-B_Cu.gbl"), "w").write(gbl)
    if copper_count >= 4:
        open(os.path.join(d, "board-GND.g1"), "w").write(gtl)
        open(os.path.join(d, "board-PWR.g2"), "w").write(gtl)
    open(os.path.join(d, "board-F_Mask.gts"), "w").write(gtl)
    open(os.path.join(d, "board-F_Silkscreen.gto"), "w").write(gtl)
    edge = "%FSLAX24Y24*%MOMM*%\nG01*\nX0Y0D02*\nX300000Y0D01*\nX300000Y300000D01*\nX0Y300000D01*\nX0Y0D01*\nM02*\n"
    open(os.path.join(d, "board-Edge_Cuts.gko"), "w").write(edge)
    if not add_gko:
        os.remove(os.path.join(d, "board-Edge_Cuts.gko"))
    drl = "M48\nMETRIC,TZ,00.000\nT1C0.300\n%\nT1\n" + "".join(
        f"X{(x+shift[0])*drill_scale:.3f}Y{(y+shift[1])*drill_scale:.3f}\n" for x, y in pts) + "M30\n"
    open(os.path.join(d, "board-PTH.drl"), "w").write(drl)
    return d


def test_selftest_and_clean_gerber():
    assert D.run_offline_selftest() == 0
    with tempfile.TemporaryDirectory() as td:
        d = _make_gerber_dir(td)
        r = D.check_gerber_dir(d, order_layers=2)
        assert r["summary"]["errors"] == 0, r
        assert not any(x["id"] == "D-ORIGIN-SHIFT" for x in r["findings"])
        # zip 输入同样可读
        zp = os.path.join(td, "pack.zip")
        with zipfile.ZipFile(zp, "w") as z:
            for fn in os.listdir(d):
                z.write(os.path.join(d, fn), fn)
        rz = D.check_gerber_dir(zp)
        assert rz["summary"]["errors"] == 0


def test_origin_shift_and_scale_and_order_layers():
    with tempfile.TemporaryDirectory() as td:
        r1 = D.check_gerber_dir(_make_gerber_dir(td, "shift", shift=(7.5, -3.2)))
        sh = [x for x in r1["findings"] if x["id"] == "D-ORIGIN-SHIFT"]
        assert len(sh) == 1, r1
        assert "7.500" in sh[0]["detail"] and "-3.200" in sh[0]["detail"]

        # 坐标缩小 10 倍（2:4 vs 2:5 格式错位）
        r2 = D.check_gerber_dir(_make_gerber_dir(td, "scale", drill_scale=0.1))
        assert any(x["id"] == "D-SCALE-FMT" for x in r2["findings"]), r2

        # 缺钻孔与下单层数不符与 GM13+GKO 并存
        d = _make_gerber_dir(td, "multi", copper_count=4)
        os.remove(os.path.join(d, "board-PTH.drl"))
        open(os.path.join(d, "mech.gm1"), "w").write("%FSLAX24Y24*%MOMM*%\nX0Y0D02*\nM02*\n")
        r3 = D.check_gerber_dir(d, order_layers=2)
        ids = {x["id"] for x in r3["findings"]}
        assert {"D-DRILL-MISSING", "D-LAYER-MISMATCH", "D-GM13-GKO", "D-IPC-MISSING"} <= ids, ids

        d4 = _make_gerber_dir(td, "no_outline", add_gko=False)
        assert any(x["id"] == "D-OUTLINE-MISSING" for x in D.check_gerber_dir(d4)["findings"])


def test_bom_cpl_real_traps():
    with tempfile.TemporaryDirectory() as td:
        bp = os.path.join(td, "bom.csv")
        cp = os.path.join(td, "cpl.csv")
        # BOM：R1 大小写不一致（r1 vs R1）与重复 R2、单行 >200、封装空
        refs = ",".join(f"Q{i}" for i in range(201))
        open(bp, "w", encoding="utf-8").write(
            f'Designator,Footprint\nr1,0603\nR2,0603\nR2,0603\n"{refs}",0603\nC3,\n')
        # CPL：R1（大小写与 BOM 不一致但 upper 匹配）、缺 R2（漏贴）、多 R9（错贴）、非法 Layer 与非数值 Rotation
        open(cp, "w", encoding="utf-8").write(
            "Designator,PosX,PosY,Layer,Rotation\nR1,1.0,2.0,Top,abc\nR9,3,4,SideX,90\n")
        r = D.check_bom_cpl(bp, cp)
        ids = {x["id"] for x in r["findings"]}
        assert {"B-REF-DUP", "B-REF-CASE", "B-REF-OVER200", "B-PKG-EMPTY",
                "C-LAYER-VALUE", "C-ROT-NAN", "C-BOM-NOT-IN-CPL", "C-CPL-NOT-IN-BOM"} <= ids, ids

        # 缺 Layer/Rotation 列与 mil 单位表头
        open(cp, "w", encoding="utf-8").write("Designator,X (mil),Y (mil)\nR1,100,200\nR2,300,400\n")
        r2 = D.check_bom_cpl(bp, cp)
        assert any(x["id"] == "C-MISSING-LAYER-ROT" for x in r2["findings"])
        assert any(x["id"] == "C-UNIT-NOT-MM" for x in r2["findings"])

        # GBK 编码中文 BOM 可读
        gbkp = os.path.join(td, "bom_gb.csv")
        open(gbkp, "wb").write("位号,封装\nR1,电阻0603\nR2,电阻0603\n".encode("gbk"))
        open(cp, "w", encoding="utf-8").write("Designator,X,Y,Layer,Rotation\nR1,1,1,Top,0\nR2,2,2,Bottom,0\n")
        r3 = D.check_bom_cpl(gbkp, cp)
        assert r3["summary"]["errors"] == 0, r3


def test_stencil_numbers_match_reference():
    # 总纲案例：铜盘 3.8->4.2，开口 7.6176 不变：52.75% -> 43.18%，恢复需约 9.3025 mm²
    r = D.check_stencil("coverage", copper_w=3.8, copper_h=3.8, aperture_area=7.6176,
                        new_copper_w=4.2, new_copper_h=4.2)
    assert abs(r["coveragePct"] - 52.75) < 0.01
    assert abs(r["newCoveragePct"] - 43.19) < 0.02
    assert r["summary"]["errors"] == 1
    need_area = r["restoredApertureAreaMm2"]
    assert abs(need_area - (7.6176 / 14.44) * 4.2 * 4.2) < 1e-3

    # 面积比 <0.66（例如 0.4×0.4 mm 焊盘配 0.15 mm 钢网：0.16/(2*0.8*0.15)=0.667 刚过线；0.35 则 0.409 不过）
    r_ok = D.check_stencil("area-ratio", pad_l=0.4, pad_w=0.4, stencil_t=0.12)
    assert r_ok["areaRatio"] >= 0.66 and r_ok["summary"]["errors"] == 0
    r_bad = D.check_stencil("area-ratio", pad_l=0.3, pad_w=0.3, stencil_t=0.15)
    assert r_bad["areaRatio"] < 0.66 and any(x["id"] == "S-AREA-RATIO-LOW" for x in r_bad["findings"])
    # 阻焊层做开口来源报错
    r_mask = D.check_stencil("area-ratio", pad_l=1, pad_w=1, stencil_t=0.15, stencil_source="mask")
    assert any(x["id"] == "S-FROM-MASK" for x in r_mask["findings"])


def test_panel_rules_and_exit_codes():
    r = D.check_panel({"railWidthMm": 3.0, "vcutEdgeDistMm": 0.2, "cncEdgeDistMm": 0.1,
                       "innerSlotTraceDistMm": 0.1, "minGrooveMm": 0.5, "panelGapMm": 0.5,
                       "boardLengthMm": 480, "railWidthOfMachineMm": 460, "railPosition": "short_ends"})
    ids = {x["id"] for x in r["findings"]}
    assert {"P-RAIL-WIDTH", "P-VCUT-EDGE", "P-CNC-EDGE", "P-SLOT-TRACE", "P-GROOVE-CUTTER",
            "P-PANEL-GAP", "P-LONG-BOARD-TRACK-DROP"} <= ids
    assert r["summary"]["errors"] >= 4

    # CLI main 退出码契约：--selftest=0，干净 gerber=0，问题 bom=1，坏用法=2
    assert D.main(["--selftest"]) == 0
    with tempfile.TemporaryDirectory() as td:
        bp = os.path.join(td, "b.csv")
        open(bp, "w").write("Designator\nR1\nR1\n")
        assert D.main(["bom-cpl", bp]) == 1
    assert D.main(["nonexistent-cmd"]) == 2


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
