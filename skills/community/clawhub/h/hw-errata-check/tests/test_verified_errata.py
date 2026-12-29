# -*- coding: utf-8 -*-
"""官方核验勘误库合并查询 + PDF/文本候选抽取（A13 预检与 A1 回读）测试。"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import errata_check as E  # noqa: E402


def test_verified_db_schema_provenance_and_counts():
    vdb = E.load_verified_db()
    assert E.validate_db(vdb) == []
    assert len(vdb["entries"]) >= 25
    for e in vdb["entries"]:
        assert e["source_tag"] == "official_pdf_verified"
        assert len(e["pdfSha256"]) == 64
        int(e["pdfSha256"], 16)
        assert e["sourcePage"] >= 1 and e["sourceUrl"].startswith("https://")
        assert e.get("provenanceNote")


def test_load_db_default_legacy_semantics_preserved_and_combined_clean():
    legacy = E.load_db()
    assert len(legacy["entries"]) == 7
    assert all(x["source_tag"] == "seed_from_outline_unverified_pdf" for x in legacy["entries"])
    comb = E.load_combined_db()
    assert comb["legacySeedCount"] == 7 and comb["verifiedCount"] >= 25
    ids = [e["id"] for e in comb["entries"]]
    assert len(ids) == len(set(ids))
    vo = E.load_combined_db(verified_only=True)
    assert all(x["source_tag"] == "official_pdf_verified" for x in vo["entries"])


def test_real_official_revision_discrimination_stm32f405_revA_only_entry():
    # 官方 ES0182 §2.2.1 摘要表实测：Rev.A 列为 N，其余 Rev 列为 '-'（仅 A 受影响）
    vdb = E.load_verified_db()
    row = next(e for e in vdb["entries"] if e["id"] == "ST-ES0182-2.2.1")
    assert row["affected_revs"] == ["A"]
    chip = row["chips"][0]
    qa = E.query_db(vdb, chip, "A")
    assert "ST-ES0182-2.2.1" in {x["id"] for x in qa["matched"]}
    qz = E.query_db(vdb, chip, "Z")
    assert "ST-ES0182-2.2.1" not in {x["id"] for x in qz["matched"]}
    assert "ST-ES0182-2.2.1" in {x["id"] for x in qz["otherRevision"]}


def test_esp32s3_official_revs_and_default_combined_query():
    vdb = E.load_verified_db()
    q1 = E.query_db(vdb, "ESP32-S3", "v0.1")
    assert "ESP32S3-CACHE-126" in {x["id"] for x in q1["matched"]}
    q9 = E.query_db(vdb, "ESP32-S3", "9.9")
    assert "ESP32S3-CACHE-126" not in {x["id"] for x in q9["matched"]}
    # 默认 CLI query（不传 --db）合并库能命中 STM32F103 官方核验条目，--legacy-only 则不命中
    assert E.main(["query", "--chip", "STM32F103RE", "--rev", "Z", "--verified-only"]) == 0
    q_leg = E.query_db(E.load_combined_db(legacy_only=True), "STM32F103RE", "Z")
    assert len(q_leg["matched"]) == 0


def test_pdf_candidates_from_text_and_a1_write_back(tmp_path):
    txt = (
        "Some normal datasheet sentence without markers.\n"
        "Workaround\n"
        "Do not set RCC_AHBENR bit during sleep transition on revision 1.\n"
        "Also SPI1 timing must be checked.\n"
    )
    tp = tmp_path / "sample.txt"
    tp.write_text(txt, encoding="utf-8")
    outp = tmp_path / "cands.csv"
    rc = E.main(["pdf-candidates", "--text", str(tp), "--out", str(outp)])
    assert rc == 0
    csv_txt = io.open(outp, encoding="utf-8-sig").read()
    assert "UNREVIEWED_CANDIDATE" in csv_txt and "RCC_AHBENR" in csv_txt


def test_pdf_preflight_missing_tool_returns_notrun_and_exit2(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(E.shutil, "which", lambda _n: None)
    monkeypatch.setattr(E.importlib.util, "find_spec", lambda _m: None)
    method, detail, next_step = E.pdf_extractor_preflight()
    assert method is None and next_step
    pdf = tmp_path / "dummy.pdf"
    pdf.write_bytes(b"%PDF-1.4 dummy")  # 预检应在读取 PDF 前失败，证明不是靠损坏 PDF 报错冒充预检
    rc = E.main(["pdf-candidates", "--pdf", str(pdf)])
    assert rc == 2
    out = capsys.readouterr().out
    assert "NOTRUN_TOOL_MISSING" in out and "candidateCount" in out


def test_pdf_preflight_nextstep_text_and_both_flags_rejected(tmp_path, capsys):
    assert E.main(["pdf-candidates"]) == 2
    assert E.main(["pdf-candidates", "--pdf", "a.pdf", "--text", "b.txt"]) == 2
