#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.6.0 扩展标识符锁（F106）——ISBN-10/13 校验 + DataCite DOI 通路。

锁面：ISBN-10/13 校验位/10↔13 归一/979 前缀/前缀与大小写归一/纯函数；
is_datacite_doi 前缀识别；datacite_doi_lookup 解析/404/畸形/传输失败；
isbn_metadata_lookup 书目解析/无效 ISBN 零网络；DataCite/ISBN enrich 注记级
不改判定；verify_one 仅 ISBN 图书不再误判 invalid（offline partial、无效 ISBN
注记）；SKILL/预算/双副本/版本 pin。"""
import json
import os
import sys
import tempfile
import unittest
import unittest.mock as mk
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class _Resp:
    def __init__(self, payload):
        self._b = (payload if isinstance(payload, bytes)
                   else json.dumps(payload).encode("utf-8"))
        self.status = 200

    def read(self, n=-1):
        return self._b if n is None or n < 0 else self._b[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class F106_Isbn(unittest.TestCase):
    def test_valid_isbn13_and_10_conversion(self):
        a = vr.isbn_check("978-0-306-40615-7")
        self.assertTrue(a["valid"])
        self.assertEqual(a["kind"], "isbn13")
        self.assertEqual(a["isbn10"], "0306406152")
        self.assertEqual(a["isbn13"], "9780306406157")
        b = vr.isbn_check("0-306-40615-2")
        self.assertTrue(b["valid"])
        self.assertEqual(b["kind"], "isbn10")
        self.assertEqual(b["isbn13"], "9780306406157")
        c = vr.isbn_check("0-8044-2957-X")
        self.assertTrue(c["valid"])
        self.assertTrue(c["isbn10"].endswith("X"))

    def test_979_prefix_only_13(self):
        a = vr.isbn_check("979-10-90636-07-1")
        self.assertTrue(a["valid"])
        self.assertEqual(a["kind"], "isbn13")
        self.assertEqual(a["isbn10"], "")

    def test_invalid_checksums_and_shapes(self):
        self.assertFalse(vr.isbn_check("978-0-306-40615-8")["valid"])
        self.assertFalse(vr.isbn_check("0-306-40615-3")["valid"])
        self.assertFalse(vr.isbn_check("12345")["valid"])
        self.assertFalse(vr.isbn_check("")["valid"])
        self.assertFalse(vr.isbn_check("977-0-306-40615-7")["valid"])  # 非 978/979
        self.assertFalse(vr.isbn_check("0-306-4061X-2")["valid"])  # X 不在末位

    def test_normalize_prefix_and_purity(self):
        self.assertEqual(vr.isbn_normalize("ISBN 978-0-306-40615-7"), "9780306406157")
        self.assertEqual(vr.isbn_normalize("isbn-13: 9780306406157"), "9780306406157")
        self.assertEqual(vr.isbn_normalize("ISBN-10: 0-8044-2957-x"), "080442957X")
        before = "ISBN 978-0-306-40615-7"
        a = vr.isbn_check(before)
        b = vr.isbn_check(before)
        self.assertEqual(a, b)


class F106_Datacite(unittest.TestCase):
    def test_prefix_detection(self):
        for d in ("10.5281/zenodo.12345", "10.5061/dryad.abc",
                  "10.6084/m9.figshare.42", "10.17632/x.1",
                  "https://doi.org/10.5281/ZENODO.1"):
            self.assertTrue(vr.is_datacite_doi(d), d)
        for d in ("10.1000/abc", "10.1038/s41586-023-1", "", None):
            self.assertFalse(vr.is_datacite_doi(d), d)

    def test_lookup_ok_shape(self):
        doc = {"data": {"attributes": {
            "titles": [{"title": "Data Set About Things"}],
            "publicationYear": 2023,
            "creators": [{"name": "Doe, J"}, {"familyName": "Roe", "givenName": "A"}],
            "publisher": "Zenodo",
            "types": {"resourceTypeGeneral": "Dataset"},
            "state": "findable", "url": "https://zenodo.org/records/1",
            "version": "1.0"}}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.datacite_doi_lookup("10.5281/zenodo.1", 5.0)
        self.assertTrue(r["ok"])
        self.assertEqual(r["title"], "Data Set About Things")
        self.assertEqual(r["year"], 2023)
        self.assertEqual(len(r["authors"]), 2)
        self.assertEqual(r["resource_type"], "Dataset")
        self.assertEqual(r["state"], "findable")

    def test_lookup_404_malformed_transport(self):
        err = urllib.error.HTTPError("https://x", 404, "nf", {}, None)
        with mk.patch.object(urllib.request, "urlopen", side_effect=err), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.datacite_doi_lookup("10.5281/zenodo.404", 5.0)
        self.assertFalse(r["ok"])
        self.assertTrue(r["not_found"])
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp({"data": {}})), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.datacite_doi_lookup("10.5281/zenodo.1", 5.0)
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "malformed response")
        with mk.patch.object(urllib.request, "urlopen",
                             side_effect=TimeoutError("t")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record") as rec:
            r = vr.datacite_doi_lookup("10.5281/zenodo.1", 5.0)
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "TimeoutError")
        self.assertTrue(any(c.args and c.args[1] is True for c in rec.call_args_list))
        with mk.patch.object(vr, "_cb_open", return_value=True):
            r = vr.datacite_doi_lookup("10.5281/zenodo.1", 5.0)
        self.assertEqual(r["error"], "circuit_open")


class F106_IsbnLookup(unittest.TestCase):
    def test_lookup_ok(self):
        doc = {"ISBN:9780306406157": {
            "title": "A Book About Many Things", "publish_date": "March 2020",
            "authors": [{"name": "Smith, John"}],
            "publishers": [{"name": "Plenum Press"}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.isbn_metadata_lookup("978-0-306-40615-7", 5.0)
        self.assertTrue(r["ok"])
        self.assertEqual(r["title"], "A Book About Many Things")
        self.assertEqual(r["year"], 2020)
        self.assertEqual(r["authors"], ["Smith, John"])
        self.assertEqual(r["publishers"], ["Plenum Press"])

    def test_invalid_isbn_no_network(self):
        with mk.patch.object(urllib.request, "urlopen",
                             side_effect=AssertionError("no network")):
            r = vr.isbn_metadata_lookup("978-0-306-40615-8", 5.0)
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "invalid isbn")

    def test_lookup_not_found(self):
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp({})), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.isbn_metadata_lookup("978-0-306-40615-7", 5.0)
        self.assertFalse(r["ok"])
        self.assertTrue(r["not_found"])


class F106_Wiring(unittest.TestCase):
    def test_verify_one_isbn_only_book_offline_partial(self):
        r = vr.verify_one({"title": "A Book Title About Things", "authors": "Smith A",
                           "isbn": "978-0-306-40615-7", "year": 2020,
                           "publisher": "Plenum"}, 1, True, 5.0)
        self.assertEqual(r["verdict"], "partial")  # 不再误判 invalid
        self.assertTrue(r["checks"]["isbn"]["valid"])
        self.assertIn("ISBN", r.get("note") or "")
        self.assertEqual(r["field_audit"]["kind"], "book")

    def test_verify_one_invalid_isbn_note_only(self):
        r = vr.verify_one({"title": "A Book Title About Things", "authors": "Smith A",
                           "isbn": "978-0-306-40615-8", "year": 2020}, 1, True, 5.0)
        self.assertIn("ISBN 校验位不通过", r.get("note") or "")
        self.assertFalse(r["checks"]["isbn"]["valid"])
        self.assertEqual(r["verdict"], "invalid")  # 无其他标识符时原路径不变

    def test_verify_one_isbn_with_doi_attaches_check(self):
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc",
                           "isbn": "978-0-306-40615-7", "year": 2023}, 1, True, 5.0)
        self.assertTrue(r["checks"]["isbn"]["valid"])
        self.assertEqual(r["verdict"], "partial")

    def test_datacite_enrich_advisory_only(self):
        out = {"doi": "10.5281/zenodo.1", "title": "Data Set About Things",
               "verdict": "verified", "note": "", "needs_human_check": False,
               "checks": {}}
        ref = {"title": "Data Set About Things"}
        dc = {"ok": True, "title": "Data Set About Things", "year": 2023,
              "state": "findable", "resource_type": "Dataset"}
        with mk.patch.object(vr, "datacite_doi_lookup", return_value=dict(dc)):
            vr.datacite_enrich(out, ref, 5.0)
        self.assertEqual(out["verdict"], "verified")
        self.assertTrue(out["checks"]["datacite"]["ok"])
        self.assertEqual(out["note"], "")
        # 题名不符 → 注记 + 转人工（判定不变）
        out2 = {"doi": "10.5281/zenodo.1", "title": "Totally Different Paper",
                "verdict": "verified", "note": "", "needs_human_check": False,
                "checks": {}}
        with mk.patch.object(vr, "datacite_doi_lookup", return_value=dict(dc)):
            vr.datacite_enrich(out2, {"title": "Totally Different Paper"}, 5.0)
        self.assertIn("DataCite 登记题名与声称不符", out2["note"])
        self.assertTrue(out2["needs_human_check"])
        self.assertEqual(out2["verdict"], "verified")
        # 非 findable 状态注记
        out3 = {"doi": "10.5281/zenodo.1", "title": "Data Set About Things",
                "verdict": "verified", "note": "", "needs_human_check": False,
                "checks": {}}
        with mk.patch.object(vr, "datacite_doi_lookup",
                             return_value=dict(dc, state="registered")):
            vr.datacite_enrich(out3, ref, 5.0)
        self.assertIn("非 findable", out3["note"])
        # 非 DataCite DOI 不调用
        out4 = {"doi": "10.1000/x", "title": "T", "verdict": "verified",
                "note": "", "checks": {}}
        with mk.patch.object(vr, "datacite_doi_lookup",
                             side_effect=AssertionError("no call")):
            vr.datacite_enrich(out4, {"title": "T"}, 5.0)
        self.assertNotIn("datacite", out4["checks"])

    def test_isbn_book_enrich_branches(self):
        ol = {"ok": True, "title": "A Book Title About Things", "year": 2020,
              "authors": ["Smith A"], "publishers": ["Plenum"]}
        out = {"verdict": "unverified", "note": "", "needs_human_check": False,
               "checks": {}}
        with mk.patch.object(vr, "isbn_metadata_lookup", return_value=dict(ol)):
            done = vr.isbn_book_enrich(out, {"title": "A Book Title About Things",
                                             "isbn": "978-0-306-40615-7"}, 5.0)
        self.assertTrue(done)
        self.assertEqual(out["verdict"], "partial")
        self.assertTrue(out["needs_human_check"])
        out2 = {"verdict": "unverified", "note": "", "needs_human_check": False,
                "checks": {}}
        with mk.patch.object(vr, "isbn_metadata_lookup",
                             return_value=dict(ol, title="Completely Different")):
            done2 = vr.isbn_book_enrich(out2, {"title": "A Book Title About Things",
                                               "isbn": "978-0-306-40615-7"}, 5.0)
        self.assertTrue(done2)  # 审计必修2：题名不符=结论性冲突，终止不回退
        self.assertIn("题名不一致", out2["note"])
        self.assertEqual(out2["verdict"], "partial")
        self.assertTrue(out2["needs_human_check"])
        out3 = {"verdict": "unverified", "note": "", "needs_human_check": False,
                "checks": {}}
        with mk.patch.object(vr, "isbn_metadata_lookup",
                             return_value={"ok": False, "not_found": True}):
            done3 = vr.isbn_book_enrich(out3, {"title": "T", "isbn": "978-0-306-40615-8"}, 5.0)
        self.assertFalse(done3)
        self.assertFalse(out3["checks"]["isbn"]["valid"])

    def test_hooks_wired_in_source(self):
        src = open(os.path.join(SK, "scripts", "ch_verify.py"),
                   encoding="utf-8").read()
        self.assertIn("datacite_enrich(out, ref, timeout)", src)
        self.assertIn("isbn_book_enrich(out, ref, max(timeout, 15.0))", src)
        self.assertIn("isbn_check(ref.get(\"isbn\"))", src)


class F106_AuditFixes(unittest.TestCase):
    """v9.6.0 审计必修回归锁：空题名不误判 invalid/题名不符终止不回退/跨文字族
    守卫/大小写与 NFKC 相似度/畸形 JSON 不熔断/ISBN 严格归一/无效 ISBN 字段
    审计/None 作者名/预算双语。"""

    def test_online_empty_title_isbn_never_invalid(self):
        with mk.patch.object(vr, "isbn_metadata_lookup",
                             return_value={"ok": True, "title": "Some Book",
                                           "year": 2020, "authors": [],
                                           "publishers": []}), \
                mk.patch.object(vr, "_open_access_enrich"):
            r = vr.verify_one({"isbn": "978-0-306-40615-7"}, 1, False, 5.0)
        self.assertEqual(r["verdict"], "partial")
        self.assertTrue(r["needs_human_check"])
        self.assertIn("未提供题名", r["note"])
        with mk.patch.object(vr, "isbn_metadata_lookup",
                             return_value={"ok": False, "not_found": True}), \
                mk.patch.object(vr, "_open_access_enrich"):
            r2 = vr.verify_one({"isbn": "978-0-306-40615-7"}, 1, False, 5.0)
        self.assertEqual(r2["verdict"], "partial")
        self.assertNotIn("缺少 url 且无可解析", r2["note"])

    def test_isbn_mismatch_terminal_no_upgrade(self):
        with mk.patch.object(vr, "isbn_metadata_lookup",
                             return_value={"ok": True,
                                           "title": "The Real Book Title",
                                           "year": 2020, "authors": [],
                                           "publishers": []}), \
                mk.patch.object(vr, "pubmed_title_reverse_lookup",
                                side_effect=AssertionError("must not fall back")), \
                mk.patch.object(vr, "_open_access_enrich"):
            r = vr.verify_one({"isbn": "978-0-306-40615-7",
                               "title": "Wrong Title Entirely", "year": 2020},
                              1, False, 5.0)
        self.assertEqual(r["verdict"], "partial")
        self.assertTrue(r["needs_human_check"])
        self.assertIn("题名不一致", r["note"])

    def test_cross_script_guard(self):
        out = {"doi": "10.5281/zenodo.1", "title": "机器学习导论",
               "verdict": "verified", "note": "", "needs_human_check": False,
               "checks": {}}
        dc = {"ok": True, "title": "Introduction to Machine Learning",
              "state": "findable"}
        with mk.patch.object(vr, "datacite_doi_lookup", return_value=dict(dc)):
            vr.datacite_enrich(out, {"title": "机器学习导论"}, 5.0)
        self.assertIsNone(out["checks"]["datacite"]["title_sim"])
        self.assertTrue(out["checks"]["datacite"]["cross_lingual"])
        self.assertIn("跨文字系统", out["note"])
        self.assertTrue(out["needs_human_check"])
        self.assertEqual(out["verdict"], "verified")
        ob = {"verdict": "unverified", "note": "", "needs_human_check": False,
              "checks": {}}
        ol = {"ok": True, "title": "Introduction to Machine Learning", "year": 2020}
        with mk.patch.object(vr, "isbn_metadata_lookup", return_value=dict(ol)):
            done = vr.isbn_book_enrich(ob, {"title": "机器学习导论",
                                            "isbn": "978-0-306-40615-7"}, 5.0)
        self.assertTrue(done)
        self.assertEqual(ob["verdict"], "partial")
        self.assertTrue(ob["needs_human_check"])
        self.assertIn("跨文字系统", ob["note"])

    def test_case_and_nfkc_similarity(self):
        out = {"doi": "10.5281/zenodo.1", "title": "SCIENCE",
               "verdict": "verified", "note": "", "needs_human_check": False,
               "checks": {}}
        dc = {"ok": True, "title": "Science", "state": "findable"}
        with mk.patch.object(vr, "datacite_doi_lookup", return_value=dict(dc)):
            vr.datacite_enrich(out, {"title": "SCIENCE"}, 5.0)
        self.assertEqual(out["checks"]["datacite"]["title_sim"], 1.0)
        self.assertEqual(out["note"], "")
        out2 = {"doi": "10.5281/zenodo.1", "title": "ＣＥＬＬ",
                "verdict": "verified", "note": "", "needs_human_check": False,
                "checks": {}}
        with mk.patch.object(vr, "datacite_doi_lookup",
                             return_value={"ok": True, "title": "Cell",
                                           "state": "findable"}):
            vr.datacite_enrich(out2, {"title": "ＣＥＬＬ"}, 5.0)
        self.assertAlmostEqual(out2["checks"]["datacite"]["title_sim"], 1.0, places=3)
        self.assertEqual(out2["note"], "")

    def test_malformed_json_does_not_trip_circuit(self):
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp(b"{not json")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record") as rec:
            r = vr.datacite_doi_lookup("10.5281/zenodo.1", 5.0)
        self.assertEqual(r["error"], "malformed json")
        self.assertTrue(rec.call_args_list)
        self.assertTrue(all(c.args[1] is False for c in rec.call_args_list))
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp(b"{not json")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record") as rec2:
            r2 = vr.isbn_metadata_lookup("978-0-306-40615-7", 5.0)
        self.assertEqual(r2["error"], "malformed json")
        self.assertTrue(all(c.args[1] is False for c in rec2.call_args_list))

    def test_isbn_normalize_strict(self):
        self.assertFalse(vr.isbn_check("978A0306406157")["valid"])
        self.assertFalse(vr.isbn_check("foo 9780306406157 bar")["valid"])
        self.assertFalse(vr.isbn_check(["9780306406157"])["valid"])
        self.assertFalse(vr.isbn_check("978-0-306-40615-7 (2nd ed.)")["valid"])
        self.assertTrue(vr.isbn_check("ISBN13: 9780306406157")["valid"])
        self.assertTrue(vr.isbn_check("ISBN 13: 9780306406157")["valid"])
        self.assertTrue(vr.isbn_check(9780306406157)["valid"])
        self.assertTrue(vr.isbn_check("９７８０３０６４０６１５７")["valid"])

    def test_invalid_isbn_field_audit(self):
        bad = vr.build_field_audit(
            {"title": "A Book Title Here", "year": 2020,
             "isbn": "978-0-306-40615-8"}, {"title": "A Book Title Here",
                                           "year": 2020, "tier": ""})
        self.assertEqual(bad["kind"], "book")
        self.assertTrue(any("ISBN" in x for x in bad["missing_required"]))
        ok = vr.build_field_audit(
            {"title": "A Book Title Here", "year": 2020,
             "isbn": "978-0-306-40615-7"}, {"title": "A Book Title Here",
                                           "year": 2020, "tier": ""})
        self.assertEqual(ok["missing_required"], [])

    def test_openlibrary_names_none_filtered(self):
        doc = {"ISBN:9780306406157": {"title": "T", "authors": [{"key": 1}],
                                      "publishers": [{"key": 2}],
                                      "publish_date": "2020"}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.isbn_metadata_lookup("978-0-306-40615-7", 5.0)
        self.assertEqual(r["authors"], [])
        self.assertEqual(r["publishers"], [])


class F106_Integration(unittest.TestCase):
    def test_skill_rows_budget_and_dual_copy(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("ISBN", en)
        self.assertIn("DataCite", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            zh = open(zh_p, encoding="utf-8").read()
            self.assertIn("ISBN", zh)
            self.assertIn("DataCite", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            if os.path.exists(zh_p):
                self.assertLessEqual(len(open(zh_p, encoding="utf-8").read().splitlines()),
                                     skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
