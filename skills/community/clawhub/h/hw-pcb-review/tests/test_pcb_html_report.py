# -*- coding: utf-8 -*-
"""PCB 离线 HTML 证据报告测试：规则编号+证据定位+依据，全转义不编造位置。"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import pcb_html_report as PHR  # noqa: E402


def test_selftest_and_empty_state_not_faked():
    assert PHR.main(["--selftest"]) == 0
    d = PHR.build_rows("不存在的测试板XYZ", store=None)
    assert d["counts"]["unchecked"] == d["counts"]["total"] > 80
    assert all(r["evidenceLocation"] == "待补充证据定位" for r in d["rows"])
    assert "不给出整板通过" in d["conclusionDiscipline"]


def test_html_escapes_script_payload_and_shows_missing_evidence(tmp_path):
    board = "demo_html"
    store = tmp_path / "store"
    store.mkdir()
    (store / f"{board}.json").write_text(json.dumps({"K1": {"result": "fail", "note": "<script>alert(1)</script>"}}),
                                        encoding="utf-8")
    ev = tmp_path / "ev.json"
    ev.write_text(json.dumps({"K1": {"location": "<img src=x onerror=alert(2)>"}}, ensure_ascii=False), encoding="utf-8")
    out_html = tmp_path / "out.html"
    rc = PHR.main(["--board", board, "--store", str(store), "--evidence", str(ev), "--out", str(out_html)])
    assert rc == 0
    txt = io.open(out_html, encoding="utf-8").read()
    assert "<script>alert(1)</script>" not in txt
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in txt
    assert "<img src=x" not in txt and "&lt;img" in txt
    # 其它未查项证据位置不编造
    d = PHR.build_rows(board, store=str(store), evidence=json.loads(ev.read_text(encoding="utf-8")))
    assert any(r["ruleId"] != "K1" and r["evidenceLocation"] == "待补充证据定位" for r in d["rows"])
    # K1 fail 未给 measured -> 列入 evidenceMissing
    k1 = next(r for r in d["rows"] if r["ruleId"] == "K1")
    assert "实测/比对数值" in k1["evidenceMissing"]


def test_readonly_mode_creates_no_store_dir_and_board_path_traversal_rejected(tmp_path, capsys):
    store = tmp_path / "nonexistent_store"
    rc = PHR.main(["--board", "b1", "--store", str(store)])
    assert rc == 0
    assert not store.exists(), "只读模式不得自动创建 store 目录"
    out = capsys.readouterr().out
    assert '"riskLabel": "Read-Only / Headless"' in out
    assert PHR.main(["--board", "../escape", "--store", str(store)]) == 2
