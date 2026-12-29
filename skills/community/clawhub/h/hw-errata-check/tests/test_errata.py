# -*- coding: utf-8 -*-
"""hw-errata-check 离线回归测试（pytest 或直接 python tests/test_errata.py）。"""
import io
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import errata_check as E  # noqa: E402


def test_selftest_and_seed_provenance():
    assert E.run_offline_selftest() == 0
    db = E.load_db()
    assert "未逐条回原厂最新" in db["provenance"]
    assert all(e["source_tag"] == "seed_from_outline_unverified_pdf" for e in db["entries"])
    assert E.main(["--selftest"]) == 0


def test_revision_semantics_never_claim_safe_without_rev():
    db = E.load_db()
    q_norev = E.query_db(db, "ESP32-P4", None)
    ids = {x["id"] for x in q_norev["matched"]}
    assert {"ECC-893", "ECDSA_DS-836"} <= ids
    assert q_norev["revisionRequired"] is True
    assert all(x["revStatus"] == "REVISION_REQUIRED" for x in q_norev["matched"])

    # 限定 revision 后只命中对应 revision
    db2 = json.loads(json.dumps(db))
    for e in db2["entries"]:
        if e["id"] == "ECC-893":
            e["affected_revs"] = ["0", "1"]
    q_rev1 = E.query_db(db2, "ESP32-P4", "v1")
    assert "ECC-893" in {x["id"] for x in q_rev1["matched"]}
    q_rev2 = E.query_db(db2, "ESP32-P4", "rev 2")
    assert "ECC-893" not in {x["id"] for x in q_rev2["matched"]}
    assert "ECC-893" in {x["id"] for x in q_rev2["otherRevision"]}
    # broadScope 不混入确定型号命中
    assert all("*" not in x["chips"] for x in q_rev2["matched"])


def test_scan_code_chip_filter_and_false_positive_guard():
    with tempfile.TemporaryDirectory() as td:
        c = os.path.join(td, "fw.c")
        io.open(c, "w", encoding="utf-8").write(
            "// normal comment\n#include <stdio.h>\n"
            "int f(void) { uint32_t x = LP_SRAM_BASE; ecdsa_ds_init(); return 0; }\n")
        # 指定 C6 只命中 C6 的 CPU-206 与 broad CLK（CLK 无关键词不命中）；ECDSA 是 P4 不应串型号
        s1 = E.scan_code(E.load_db(), c, chip="ESP32-C6", rev="1")
        ids1 = {h["errataId"] for h in s1["hits"]}
        assert "CPU-206" in ids1 and "ECDSA_DS-836" not in ids1, s1
        # 指定 P4 命中 ECDSA_DS-836，不命中 C6 的 CPU-206
        s2 = E.scan_code(E.load_db(), c, chip="ESP32-P4", rev="1")
        ids2 = {h["errataId"] for h in s2["hits"]}
        assert "ECDSA_DS-836" in ids2 and "CPU-206" not in ids2, s2
        # 不指定芯片时不乱套具体型号专有勘误
        s3 = E.scan_code(E.load_db(), c, chip=None, rev="1")
        assert s3["hitCount"] == 0


def test_validate_and_csv_import_and_bad_inputs():
    with tempfile.TemporaryDirectory() as td:
        bad = os.path.join(td, "bad.json")
        io.open(bad, "w", encoding="utf-8").write(json.dumps({"entries": [{"id": "X", "code_patterns": ["("]}]}))
        assert E.main(["validate", "--db", bad]) == 1

        dup = {"entries": [
            {"id": "D", "chips": ["A"], "title": "t", "severity": "low", "workaround": "w"},
            {"id": "D", "chips": ["A"], "title": "t2", "severity": "low", "workaround": "w"},
        ]}
        assert any("id 重复" in p for p in E.validate_db(dup))

        cp = os.path.join(td, "vendor.csv")
        io.open(cp, "w", encoding="utf-8-sig").write(
            "id,chips,title,severity,affected_revs,code_patterns,workaround\n"
            "AN-9,VendorX,串口标志位偶发不置位,medium,A0;B0,USART_FLAG_RXNE,查询前加软件延时\n")
        outp = os.path.join(td, "vendor.json")
        assert E.main(["from-csv", "--csv", cp, "--out", outp]) == 0
        assert E.main(["query", "--chip", "VendorX", "--rev", "B0", "--db", outp]) == 0
        assert E.main(["query", "--db", os.path.join(td, "missing.json")]) == 2


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("[PASS]", name)
    print("all tests passed")
