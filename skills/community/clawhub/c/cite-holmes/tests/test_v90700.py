#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.7.0 预印本跨源扩展锁（F107）——medRxiv/bioRxiv/SSRN + Crossref relation
+ Europe PMC。

锁面：预印本源识别；relation 解析/查询（is-preprint-of/has-preprint）；
Europe PMC 解析/查询（PPR/MED/commentCorrection）；annotate 升级提示与同批
正式版配对（注记级不改判定、失败静默）；CLI 接线；SKILL/预算/双副本/版本 pin。"""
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

    def read(self, n=-1):
        return self._b if n is None or n < 0 else self._b[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class F107_Source(unittest.TestCase):
    def test_medrxiv_biorxiv_ssrn(self):
        self.assertEqual(vr.preprint_source_of(
            {"doi": "10.1101/2023.01.01.1", "url": "https://www.medrxiv.org/x"}),
            "medrxiv")
        self.assertEqual(vr.preprint_source_of(
            {"doi": "10.1101/2023.01.01.1", "source": "bioRxiv"}),
            "biorxiv")
        self.assertEqual(vr.preprint_source_of({"doi": "10.1101/2023.01.01.1"}),
                         "medrxiv/biorxiv")
        self.assertEqual(vr.preprint_source_of({"doi": "10.2139/ssrn.123456"}),
                         "ssrn")
        self.assertEqual(vr.preprint_source_of(
            {"url": "https://www.medrxiv.org/content/10.1101/2023.01.01.1v1"}),
            "medrxiv")
        self.assertEqual(vr.preprint_source_of(
            {"url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1"}),
            "ssrn")
        self.assertEqual(vr.preprint_source_of({"doi": "10.1000/x"}), "")
        self.assertEqual(vr.preprint_source_of({}), "")
        self.assertEqual(vr.preprint_source_of(None), "")


class F107_Relations(unittest.TestCase):
    def test_parse_relations(self):
        msg = {"relation": {
            "is-preprint-of": [{"id": "10.1000/pub1", "type": "journal-article"}],
            "has-preprint": [{"id": "10.1101/2023.01.01.1", "type": "posted-content"}]}}
        r = vr._f107_parse_relations(msg)
        self.assertEqual(r["is_preprint_of"][0]["doi"], "10.1000/pub1")
        self.assertEqual(r["has_preprint"][0]["doi"], "10.1101/2023.01.01.1")
        for bad in (None, {}, {"relation": "x"}, {"relation": {"is-preprint-of": "x"}},
                    {"relation": {"is-preprint-of": ["x", {"id": ""}]}}):
            rr = vr._f107_parse_relations(bad)
            self.assertEqual(rr, {"is_preprint_of": [], "has_preprint": []})

    def test_lookup_ok_and_errors(self):
        doc = {"message": {"relation": {
            "is-preprint-of": [{"id": "10.1000/pub1", "type": "journal-article"}]}}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.crossref_relation_lookup("10.1101/2023.01.01.1", 5.0)
        self.assertTrue(r["ok"])
        self.assertEqual(r["is_preprint_of"][0]["doi"], "10.1000/pub1")
        err404 = urllib.error.HTTPError("https://x", 404, "nf", {}, None)
        with mk.patch.object(urllib.request, "urlopen", side_effect=err404), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r2 = vr.crossref_relation_lookup("10.1101/x", 5.0)
        self.assertFalse(r2["ok"])
        self.assertTrue(r2["not_found"])
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp({"nope": 1})), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r3 = vr.crossref_relation_lookup("10.1101/x", 5.0)
        self.assertEqual(r3["error"], "malformed response")
        with mk.patch.object(urllib.request, "urlopen",
                             side_effect=TimeoutError("t")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r4 = vr.crossref_relation_lookup("10.1101/x", 5.0)
        self.assertEqual(r4["error"], "TimeoutError")
        with mk.patch.object(vr, "_cb_open", return_value=True):
            r5 = vr.crossref_relation_lookup("10.1101/x", 5.0)
        self.assertEqual(r5["error"], "circuit_open")
        self.assertEqual(vr.crossref_relation_lookup("", 5.0)["error"], "empty doi")


class F107_Epmc(unittest.TestCase):
    def test_lookup_found_with_published(self):
        doc = {"resultList": {"result": [
            {"source": "PPR", "id": "PPR123", "doi": "10.1101/2023.01.01.1",
             "title": "Preprint Title",
             "commentCorrectionList": {"commentCorrection": [
                 {"type": "Preprint of", "source": "MED", "id": "45678901",
                  "reference": "Nature Medicine 2020"}]}},
            {"source": "MED", "id": "45678901", "pmid": "45678901",
             "doi": "10.1000/pub1", "title": "Published Title"}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.europepmc_preprint_lookup("10.1101/2023.01.01.1", 5.0)
        self.assertTrue(r["ok"])
        self.assertTrue(r["found"])
        self.assertEqual(r["preprint_id"], "PPR123")
        self.assertEqual(r["published_pmid"], "45678901")
        self.assertIn("Nature Medicine", r["published_reference"])
        self.assertEqual(r["published_doi"], "")  # MED 直连不冒充发表版

    def test_lookup_comment_correction_and_empty(self):
        doc = {"resultList": {"result": [
            {"source": "PPR", "id": "PPR9", "doi": "10.1101/x",
             "commentCorrectionList": {"commentCorrection": [
                 {"type": "Published", "id": "10.1000/pub9", "pmid": "999"}]}}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.europepmc_preprint_lookup("10.1101/x", 5.0)
        self.assertEqual(r["published_doi"], "10.1000/pub9")
        self.assertEqual(r["published_pmid"], "999")
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp({"resultList": {"result": []}})), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r2 = vr.europepmc_preprint_lookup("10.1101/x", 5.0)
        self.assertTrue(r2["ok"])
        self.assertFalse(r2["found"])
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp({})), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r3 = vr.europepmc_preprint_lookup("10.1101/x", 5.0)
        self.assertEqual(r3["error"], "malformed response")


class F107_Annotate(unittest.TestCase):
    def test_is_preprint_of_note_and_verdict_untouched(self):
        r = {"doi": "10.1101/2023.01.01.1", "url": "https://medrxiv.org/x",
             "title": "Preprint Title", "verdict": "verified", "note": "",
             "needs_human_check": False, "checks": {}}
        rel = {"ok": True, "is_preprint_of": [{"doi": "10.1000/pub1"}],
               "has_preprint": []}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 1)
        self.assertIn("preprint→published 升级提示", r["note"])
        self.assertEqual(r["verdict"], "verified")
        self.assertEqual(r["checks"]["preprint_cross"]["published_doi"], "10.1000/pub1")
        self.assertEqual(r["checks"]["preprint_cross"]["via"], "crossref_relation")

    def test_europepmc_fallback(self):
        r = {"doi": "10.1101/2023.01.01.1", "source": "medRxiv",
             "title": "Preprint Title", "verdict": "verified", "note": "",
             "checks": {}}
        rel = {"ok": True, "is_preprint_of": [], "has_preprint": []}
        ep = {"ok": True, "found": True, "published_doi": "10.1000/pub2",
              "source": "PPR", "preprint_id": "PPR1", "pmid": "123"}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel), \
                mk.patch.object(vr, "europepmc_preprint_lookup", return_value=ep):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 1)
        self.assertIn("Europe PMC", r["note"])
        self.assertEqual(r["checks"]["preprint_cross"]["via"], "europepmc")
        # PPR 收录但无发表版：只记 checks 不加注记
        r2 = {"doi": "10.1101/2023.01.01.2", "title": "T2", "verdict": "verified",
              "note": "", "checks": {}}
        ep2 = {"ok": True, "found": True, "published_doi": "", "source": "PPR",
               "preprint_id": "PPR2", "pmid": ""}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel), \
                mk.patch.object(vr, "europepmc_preprint_lookup", return_value=ep2):
            n2 = vr.annotate_preprint_cross([r2], 5.0)
        self.assertEqual(n2, 0)
        self.assertIn("europepmc", r2["checks"]["preprint_cross"])
        # SSRN 不走 Europe PMC
        r3 = {"doi": "10.2139/ssrn.1", "title": "SSRN Paper", "verdict": "verified",
              "note": "", "checks": {}}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel), \
                mk.patch.object(vr, "europepmc_preprint_lookup",
                                side_effect=AssertionError("no epmc for ssrn")):
            n3 = vr.annotate_preprint_cross([r3], 5.0)
        self.assertEqual(n3, 0)

    def test_same_batch_published_pairing(self):
        pre = {"doi": "10.1101/2023.01.01.1", "title": "Work", "verdict": "verified",
               "note": "", "checks": {}}
        pub = {"doi": "10.1000/pub1", "title": "Work", "verdict": "verified",
               "note": "", "checks": {}}
        rel_pre = {"ok": True, "is_preprint_of": [{"doi": "10.1000/pub1"}],
                   "has_preprint": []}
        rel_pub = {"ok": True, "is_preprint_of": [],
                   "has_preprint": [{"doi": "10.1101/2023.01.01.1"}]}

        def fake_rel(doi, timeout):
            return rel_pre if doi.startswith("10.1101/") else rel_pub
        with mk.patch.object(vr, "crossref_relation_lookup", side_effect=fake_rel):
            n = vr.annotate_preprint_cross([pre, pub], 5.0)
        self.assertEqual(n, 2)
        pc = pub["checks"]["preprint_cross"]
        self.assertEqual(pc["paired_preprint_doi"], "10.1101/2023.01.01.1")
        self.assertEqual(pc["via"], "crossref_has-preprint")
        self.assertEqual(pc["has_preprint"], ["10.1101/2023.01.01.1"])
        self.assertIn("预印本配对提示", pub["note"])
        self.assertEqual(pre["verdict"], "verified")
        self.assertEqual(pub["verdict"], "verified")

    def test_errors_silent_and_plain_doi_untouched(self):
        r = {"doi": "10.1101/x", "title": "T", "verdict": "verified", "note": "",
             "checks": {}}
        with mk.patch.object(vr, "crossref_relation_lookup",
                             side_effect=RuntimeError("boom")), \
                mk.patch.object(vr, "europepmc_preprint_lookup",
                                side_effect=RuntimeError("boom")):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 0)
        self.assertEqual(r["note"], "")
        plain = {"doi": "10.1000/plain", "title": "Plain", "verdict": "verified",
                 "note": "", "checks": {}}
        with mk.patch.object(vr, "crossref_relation_lookup",
                             side_effect=AssertionError("no call for plain doi")):
            self.assertEqual(vr.annotate_preprint_cross([plain], 5.0), 0)
        self.assertNotIn("preprint_cross", plain["checks"])
        self.assertEqual(vr.annotate_preprint_cross([], 5.0), 0)
        self.assertEqual(vr.annotate_preprint_cross([None, "x"], 5.0), 0)


class F107_AuditFixes(unittest.TestCase):
    """v9.7.0 审计必修回归锁：复用 _f106_get_json（畸形 JSON 不熔断/read 上限）/
    DOI 归一/EPMC 严格过滤/自指与覆盖守卫/notes-checks 类型健壮/关系形状。"""

    def test_malformed_json_no_circuit_for_both_lookups(self):
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp(b"{not json")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record") as rec:
            r = vr.crossref_relation_lookup("10.1101/2023.01.01.1", 5.0)
        self.assertEqual(r["error"], "malformed json")
        self.assertTrue(rec.call_args_list)
        self.assertTrue(all(c.args[1] is False for c in rec.call_args_list))
        with mk.patch.object(urllib.request, "urlopen",
                             return_value=_Resp(b"{bad")), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record") as rec2:
            r2 = vr.europepmc_preprint_lookup("10.1101/2023.01.01.1", 5.0)
        self.assertEqual(r2["error"], "malformed json")
        self.assertIn("not_found", r2)
        self.assertTrue(all(c.args[1] is False for c in rec2.call_args_list))

    def test_url_prefixed_doi_and_source_precision(self):
        r = {"doi": "https://doi.org/10.1101/2023.01.01.1", "title": "P",
             "verdict": "verified", "note": "", "checks": {}}
        self.assertEqual(vr.preprint_source_of(r), "medrxiv/biorxiv")
        r2 = {"doi": "doi:10.2139/ssrn.5"}
        self.assertEqual(vr.preprint_source_of(r2), "ssrn")
        # note/title 不做源判据（否定表述不误判）
        r3 = {"doi": "10.1101/2023.01.01.2", "source": "bioRxiv",
              "url": "https://www.biorxiv.org/content/x",
              "note": "not medRxiv", "title": "medRxiv preprint"}
        self.assertEqual(vr.preprint_source_of(r3), "biorxiv")
        # evil 域名不误判
        for u in ("https://evil-medrxiv.org/x", "https://medrxiv.org.evil.com/x",
                  "https://medrxiv.org@evil.com/x"):
            self.assertEqual(vr.preprint_source_of({"url": u}), "", u)

    def test_annotate_normalizes_doi_for_lookup(self):
        r = {"doi": "https://doi.org/10.1101/2023.01.01.1", "title": "P",
             "verdict": "verified", "note": "", "checks": {}}
        seen = {}

        def fake_rel(doi, timeout):
            seen["doi"] = doi
            return {"ok": True, "is_preprint_of": [{"doi": "10.1000/pub1"}],
                    "has_preprint": []}
        with mk.patch.object(vr, "crossref_relation_lookup", side_effect=fake_rel):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 1)
        self.assertEqual(seen["doi"], "10.1101/2023.01.01.1")
        self.assertEqual(r["checks"]["preprint_cross"]["published_doi"], "10.1000/pub1")

    def test_epmc_strict_filtering(self):
        # PPR 记录 DOI 与查询不符 → 不算 found
        doc = {"resultList": {"result": [
            {"source": "PPR", "id": "PPR1", "doi": "10.1101/other",
             "title": "Other"}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r = vr.europepmc_preprint_lookup("10.1101/target", 5.0)
        self.assertTrue(r["ok"])
        self.assertFalse(r["found"])
        # MED-only（无 PPR）不产生发表指向
        doc2 = {"resultList": {"result": [
            {"source": "MED", "id": "123", "pmid": "123",
             "doi": "10.1000/pub1", "title": "Published"}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc2)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r2 = vr.europepmc_preprint_lookup("10.1101/target", 5.0)
        self.assertFalse(r2["found"])
        self.assertEqual(r2["published_doi"], "")
        self.assertEqual(r2["published_pmid"], "")
        # commentCorrection: id=PMID 且 doi 字段带 DOI → 两者都拿到
        doc3 = {"resultList": {"result": [
            {"source": "PPR", "id": "PPR9", "doi": "10.1101/target",
             "commentCorrectionList": {"commentCorrection": [
                 {"type": "Preprint of", "source": "MED", "id": "555666",
                  "doi": "10.1000/pub9", "reference": "J Test 2024"}]}}]}}
        with mk.patch.object(urllib.request, "urlopen", return_value=_Resp(doc3)), \
                mk.patch.object(vr, "_cb_open", return_value=False), \
                mk.patch.object(vr, "_cb_record"):
            r3 = vr.europepmc_preprint_lookup("10.1101/target", 5.0)
        self.assertTrue(r3["found"])
        self.assertEqual(r3["published_doi"], "10.1000/pub9")
        self.assertEqual(r3["published_pmid"], "555666")

    def test_self_reference_and_overwrite_guards(self):
        # 自指（is-preprint-of 指向自身）→ 不注记、不入 found_pub
        r = {"doi": "10.1101/self", "title": "Self", "verdict": "verified",
             "note": "", "checks": {}}
        rel = {"ok": True, "is_preprint_of": [{"doi": "10.1101/self"}],
               "has_preprint": []}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 0)
        self.assertNotIn("preprint→published", r["note"])
        # 同一记录 pass1 已写 checks.preprint_cross → pass2 不覆盖
        pre = {"doi": "10.1101/2023.01.01.1", "title": "W", "verdict": "verified",
               "note": "", "checks": {}}
        pub = {"doi": "10.1000/pub1", "title": "W", "verdict": "verified",
               "note": "", "checks": {"preprint_cross": {"keep": 1}}}
        rel_pre = {"ok": True, "is_preprint_of": [{"doi": "10.1000/pub1"}],
                   "has_preprint": []}
        rel_pub = {"ok": True, "is_preprint_of": [], "has_preprint": []}

        def fake(doi, timeout):
            return rel_pre if doi.startswith("10.1101/") else rel_pub
        with mk.patch.object(vr, "crossref_relation_lookup", side_effect=fake):
            vr.annotate_preprint_cross([pre, pub], 5.0)
        self.assertEqual(pub["checks"]["preprint_cross"], {"keep": 1})
        self.assertNotIn("预印本配对提示", pub["note"])

    def test_annotate_type_robust_and_relation_shapes(self):
        r = {"doi": "10.1101/2023.01.01.1", "title": "P", "verdict": "verified",
             "note": None, "checks": None}
        rel = {"ok": True, "is_preprint_of": [{"doi": "10.1000/pub1"}],
               "has_preprint": []}
        with mk.patch.object(vr, "crossref_relation_lookup", return_value=rel):
            n = vr.annotate_preprint_cross([r], 5.0)
        self.assertEqual(n, 1)
        self.assertIn("preprint→published", r["note"])
        self.assertIsInstance(r["checks"], dict)
        # relation 单 dict / 非 DOI id 形状
        pr = vr._f107_parse_relations({"relation": {
            "has-preprint": {"id": "10.1101/x"}}})
        self.assertEqual(pr["has_preprint"][0]["doi"], "10.1101/x")
        pr2 = vr._f107_parse_relations({"relation": {
            "is-preprint-of": [{"id": "not-a-doi"}, {"id": "doi", "id-type": "doi"}]}})
        self.assertEqual(pr2["is_preprint_of"], [])

    def test_skill_zh_budget_and_rows(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if not os.path.exists(zh_p):
            return
        zh = open(zh_p, encoding="utf-8").read()
        self.assertIn("has-preprint", zh)
        sys.path.insert(0, HERE)
        try:
            import skill_budget
        except ImportError:
            return
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])


class F107_Integration(unittest.TestCase):
    def test_cli_wired_and_skill(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn("_ROOT.annotate_preprint_cross(results, args.timeout)", src)
        self.assertIn("[preprint-cross]", src)
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("medRxiv", en)
        self.assertIn("Europe PMC", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            zh = open(zh_p, encoding="utf-8").read()
            self.assertIn("medRxiv", zh)
            self.assertIn("Europe PMC", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        import hashlib
        from pathlib import Path
        for f in ("ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
