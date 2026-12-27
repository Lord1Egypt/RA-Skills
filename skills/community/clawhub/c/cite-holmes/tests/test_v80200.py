#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.2.0 多源交叉投票锁（F92）——OpenAlex 第二通路复核+三字段一致性+证据强度注记。

证据源语义锁：OpenAlex is_retracted 与 Crossref/Retraction Watch **同源**（RW DB），
故语义=「同证据源的第二网络通路复核」（任一通路报撤稿即从严/查有从严），不是
独立多数投票——此语义若被改成「少数服从多数」即为判死语义破坏。三字段分歧
（题名/年份/载体）一律注记级：分歧绝不改判定（铁律锁）。multiplicity=纯注记。
Mock 形态沿用 test_verify_refs 的 urlopen Dispatch 序列。"""
import json
import os
import sys
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


class Dispatch:
    def __init__(self, bodies):
        self.i = 0
        self.bodies = bodies

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        b = self.bodies[min(self.i, len(self.bodies) - 1)]
        self.i += 1
        return b


class F92_CrossFetch(unittest.TestCase):
    def test_ok_shape_parse(self):
        rec = {"display_name": "Some Registered Title", "publication_year": 2020,
               "is_retracted": True,
               "primary_location": {"source": {"display_name": "Journal of X"}}}
        with unittest.mock.patch.object(
                vr, "_openalex_fetch", return_value=rec):
            out = vr.openalex_doi_crosscheck("10.1000/x", 5)
        self.assertTrue(out["ok"])
        self.assertTrue(out["is_retracted"])
        self.assertEqual(out["year"], 2020)
        self.assertEqual(out["venue"], "Journal of X")

    def test_bad_doi_shape_rejected(self):
        out = vr.openalex_doi_crosscheck("not-a-doi", 5)
        self.assertFalse(out["ok"])

    def test_fetch_error_honest(self):
        def boom(url, timeout, ua):
            raise OSError("net down")
        with unittest.mock.patch.object(vr, "_openalex_fetch", side_effect=boom):
            out = vr.openalex_doi_crosscheck("10.1000/x", 5)
        self.assertFalse(out["ok"])
        self.assertIn("不可达", out["note"])

    def test_error_payload_honest(self):
        with unittest.mock.patch.object(
                vr, "_openalex_fetch", return_value={"error": "Not Found"}):
            out = vr.openalex_doi_crosscheck("10.1000/x", 5)
        self.assertFalse(out["ok"])


class F92_Divergence(unittest.TestCase):
    def test_equal_normalized_title_no_divergence(self):
        oa = {"title": "A  Landmark Study: about X!", "year": 2023,
              "venue": "Journal of X"}
        self.assertEqual(vr.crosscheck_divergences(
            "A landmark study about X", 2023, "journal of x", oa), [])

    def test_title_year_venue_each_detected(self):
        oa = {"title": "Completely Different Paper", "year": 2021,
              "venue": "Other Venue"}
        divs = vr.crosscheck_divergences("A Study About X", 2023, "Journal of X", oa)
        self.assertIn("题名", divs)
        self.assertIn("年份", divs)
        self.assertIn("载体", divs)

    def test_venue_containment_either_direction(self):
        oa = {"title": "T", "year": 2023,
              "venue": "Journal of the American College of Cardiology"}
        self.assertEqual(vr.crosscheck_divergences(
            "T", 2023, "J Am Coll Cardiol", oa), [])

    def test_empty_claimed_fields_skipped(self):
        oa = {"title": "", "year": None, "venue": ""}
        self.assertEqual(vr.crosscheck_divergences("Some Title", 2023, "S", oa), [])

    def test_venue_norm_strips_the_and_punct(self):
        self.assertEqual(vr._venue_norm("The Journal of X."),
                         vr._venue_norm("journal  of x"))


class F92_VerifyWiring(unittest.TestCase):
    def _run(self, bodies, ref, offline=False):
        seq = Dispatch(bodies)
        with unittest.mock.patch.object(
                vr.urllib.request, "urlopen",
                side_effect=lambda req, timeout=None: seq),                 unittest.mock.patch.object(
                vr, "check_url", return_value=(True, 200, "GET 200")):
            return vr.verify_one(ref, 1, offline, 5.0)

    def test_oa_retracted_signal_downgrades_and_flags(self):
        # OA 报撤稿+Crossref 未见（索引滞后形态）→ 从严：partial+转人工+第二通路注记
        csl = json.dumps({"title": ["A Paper About X"],
                          "issued": {"date-parts": [[2020]]}}).encode()
        cr = json.dumps({"message": {}}).encode()
        oa = json.dumps({"display_name": "A Paper About X",
                         "publication_year": 2020, "is_retracted": True,
                         "primary_location": {"source": {"display_name": "J"}}}).encode()
        r = self._run([csl, cr, oa],
                      {"title": "A Paper About X", "doi": "10.1000/oar",
                       "source": "J", "year": 2020})
        self.assertEqual(r["verdict"], "partial")
        self.assertTrue(r["needs_human_check"])
        self.assertIn("第二通路复核", r["note"])
        self.assertTrue(r["checks"]["openalex_cross"]["is_retracted"])

    def test_divergence_advisory_never_changes_verdict(self):
        # 铁律锁：三字段分歧只注记+转人工，绝不改判定
        csl = json.dumps({"title": ["A Paper About Y"],
                          "issued": {"date-parts": [[2020]]}}).encode()
        cr = json.dumps({"message": {}}).encode()
        oa = json.dumps({"display_name": "Totally Other Title",
                         "publication_year": 1999,
                         "is_retracted": False,
                         "primary_location": {"source": {"display_name": "Elsewhere"}}}).encode()
        ref = {"title": "A Paper About Y", "doi": "10.1000/div",
               "source": "Home Journal", "year": 2020}
        ref["tier"] = "journal"  # trusted 层+字段全 → verified 基线
        r = self._run([csl, cr, oa], ref)
        self.assertEqual(r["verdict"], "verified", "分歧必须绝不改判定")
        self.assertTrue(r["needs_human_check"])
        self.assertIn("OpenAlex 交叉分歧", r["note"])
        self.assertEqual(r["checks"]["openalex_cross"]["divergence"],
                         ["题名", "年份", "载体"])

    def test_oa_only_retraction_flags_partial_tier(self):
        # 审计必修①回归锁：OA 报撤稿+判定本就 partial（blog 层）→ 旗必须真挂
        csl = json.dumps({"title": ["A Paper About W"],
                          "issued": {"date-parts": [[2020]]}}).encode()
        cr = json.dumps({"message": {}}).encode()
        oa = json.dumps({"display_name": "A Paper About W",
                         "publication_year": 2020, "is_retracted": True,
                         "primary_location": {"source": {"display_name": "J"}}}).encode()
        ref = {"title": "A Paper About W", "doi": "10.1000/w",
               "source": "some blog", "year": 2020}
        r = self._run([csl, cr, oa], ref)
        self.assertEqual(r["verdict"], "partial")
        self.assertTrue(r["needs_human_check"], "OA-only 撤稿必须挂转人工旗")
        self.assertIn("转人工", r["note"])

    def test_retracted_prefix_no_false_title_divergence(self):
        # 审计必修③回归锁：OpenAlex 撤稿题名系统性带 RETRACTED: 前缀——
        # 剥离后不得误报「题名」分歧（真撤稿文献正是本功能目标人群）
        csl = json.dumps({"title": ["A Paper About V"],
                          "issued": {"date-parts": [[2020]]}}).encode()
        cr = json.dumps({"message": {}}).encode()
        oa = json.dumps({"display_name": "RETRACTED: A Paper About V",
                         "publication_year": 2020, "is_retracted": True,
                         "primary_location": {"source": {"display_name": "J"}}}).encode()
        ref = {"title": "A Paper About V", "doi": "10.1000/v",
               "source": "J", "year": 2020}
        r = self._run([csl, cr, oa], ref)
        divs = r["checks"]["openalex_cross"]["divergence"]
        self.assertNotIn("题名", divs, "RETRACTED: 前缀必须被剥离")
        self.assertNotIn("OpenAlex 交叉分歧", r["note"])

    def test_dual_channel_retraction_consensus_note(self):
        # Crossref 已撤稿+OA 同报撤稿 → 双通路一致注记（判定同既有撤稿闸）
        csl = json.dumps({"title": ["A Retracted Paper About X"],
                          "issued": {"date-parts": [[2020]]}}).encode()
        cr = json.dumps({"message": {"updated-by": [
            {"DOI": "10.1000/ret2", "type": "retraction"}]}}).encode()
        oa = json.dumps({"display_name": "A Retracted Paper About X",
                         "publication_year": 2020, "is_retracted": True,
                         "primary_location": {"source": {"display_name": "J"}}}).encode()
        r = self._run([csl, cr, oa],
                      {"title": "A Retracted Paper About X", "doi": "10.1000/ret2",
                       "source": "J", "year": 2020})
        self.assertEqual(r["verdict"], "partial")
        self.assertIn("双通路一致", r["note"])

    def test_offline_skips_crosscheck(self):
        r = vr.verify_one({"title": "A Paper About Z", "doi": "10.1000/off",
                           "source": "J", "year": 2020}, 1, True, 5.0)
        self.assertNotIn("openalex_cross", r.get("checks") or {})

    def test_unreachable_openalex_recorded_as_ran_false(self):
        # 通路不可达=诚实记录（ran False），不冒充「已复核无撤稿」
        csl = json.dumps({"title": ["A Paper About Q"],
                          "issued": {"date-parts": [[2020]]}}).encode()

        class CslThenBoom:
            def __init__(self):
                self.i = 0

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                self.i += 1
                if self.i == 1:
                    return csl
                raise OSError("net down")

        seq = CslThenBoom()
        with unittest.mock.patch.object(
                vr.urllib.request, "urlopen",
                side_effect=lambda req, timeout=None: seq),                 unittest.mock.patch.object(
                vr, "check_url", return_value=(True, 200, "GET 200")):
            r = vr.verify_one({"title": "A Paper About Q", "doi": "10.1000/q",
                               "source": "J", "year": 2020}, 1, False, 5.0)
        ox = r["checks"].get("openalex_cross") or {}
        self.assertFalse(ox.get("ran", True))


class F92_Multiplicity(unittest.TestCase):
    def test_count_positive_sources(self):
        results = [
            {"checks": {"doi_metadata": {"matched": True},
                        "s2": {"matched": True}}},
            {"checks": {"doi_metadata": {"matched": True}}},
            {"checks": {}},
            {"checks": {"openalex": {"confirmed": True},
                        "pubmed_reverse": {"matched": True}}},
            "junk",
        ]
        n_multi = vr.annotate_evidence_multiplicity(results)
        self.assertEqual(n_multi, 2)
        self.assertEqual(results[0]["evidence_multiplicity"], 2)
        self.assertEqual(results[1]["evidence_multiplicity"], 1)
        self.assertEqual(results[2]["evidence_multiplicity"], 0)


    def test_summary_distribution(self):
        results = [{"evidence_multiplicity": 2},
                   {"evidence_multiplicity": 1},
                   {"evidence_multiplicity": 0},
                   {"checks": {"doi_metadata": {"matched": True}}}]
        d = vr.evidence_multiplicity_summary(results)
        self.assertEqual(d, {"2+": 1, "1": 2, "0": 1, "total": 4})

    def test_annotation_is_pure_note(self):
        # 注记级锁：multiplicity 注解不得改判定/checks
        r = {"verdict": "verified",
             "checks": {"doi_metadata": {"matched": True}}}
        before = json.dumps(r["checks"], sort_keys=True)
        vr.annotate_evidence_multiplicity([r])
        self.assertEqual(r["verdict"], "verified")
        self.assertEqual(json.dumps(r["checks"], sort_keys=True), before)


class F92_Integration(unittest.TestCase):
    def test_cli_wiring_and_json_key(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "T", "doi": "10.1/x"}],
                      open(refs, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            vr.main_with_args(["--refs", refs, "--offline", "--out", out,
                               "--json-out", os.path.join(d, "r.json")])
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("results", j)
            self.assertEqual(j["results"][0].get("evidence_multiplicity"), 0)

    def test_dual_copy_identical(self):
        import hashlib
        for f in ("ch_registry.py", "ch_verify.py", "ch_cli.py"):
            a = hashlib.sha256(open(os.path.join(SK, "scripts", f), "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(SK, "mcp", f), "rb").read()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_mcp_parity_annotation_called(self):
        src = open(os.path.join(SK, "mcp", "server.py"), encoding="utf-8").read()
        self.assertIn("annotate_evidence_multiplicity", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
