#!/usr/bin/env python3
"""Tests for quote_miner.py. Run: python3 -m unittest scripts/test_quote_miner.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quote_miner as qm  # noqa: E402


SOURCES = [
    {"id": "call-01", "customer_id": "cust-a", "source_type": "sales_call", "url": "https://example.com/calls/1",
     "text": "Rep: What slowed you down?\nBuyer: Setup took our team three weeks, and nobody warned us.\n"
             "Buyer: Honestly, setup took our team three weeks every single time we added a region."},
    {"id": "call-02", "customer_id": "cust-b", "source_type": "sales call", "url": "https://example.com/calls/2",
     "text": "We lost a whole month because the import kept failing on special characters."},
    {"id": "ticket-07", "customer_id": "cust-c", "source_type": "support_ticket", "url": "https://example.com/t/7",
     "text": "The dashboard is fine but I can't tell which report my boss actually reads."},
    {"id": "review-12", "customer_id": "cust-d", "source_type": "competitor_review", "url": "https://example.com/r/12",
     "text": "Switched away because pricing jumped after the first year. Support was great though."},
    {"id": "forum-03", "customer_id": "cust-e", "source_type": "forum", "url": "https://example.com/f/3",
     "text": "I wish someone would just tell me the total cost before I book a demo."},
]

QUOTES = [
    {"quote_id": "q1", "source_id": "call-01", "text": "Setup took our team three weeks"},
    {"quote_id": "q2", "source_id": "call-01", "text": "setup took our team three weeks every single time"},
    {"quote_id": "q3", "source_id": "call-02", "text": "We lost a whole month because the import kept failing"},
    {"quote_id": "q4", "source_id": "ticket-07", "text": "I can't tell which report my boss actually reads"},
    {"quote_id": "q5", "source_id": "review-12", "text": "pricing jumped after the first year"},
    {"quote_id": "q6", "source_id": "forum-03", "text": "tell me the total cost before I book a demo"},
]

ANGLES = [
    {"angle_id": "a1", "angle": "Go live in days, not weeks", "quote_ids": ["q1", "q2", "q3"],
     "proof": [{"text": "Median onboarding is 4 days across 38 accounts", "source": "onboarding export"}],
     "offer": "Live in 4 days, or we finish setup for you.", "provability": 3, "distinctiveness": 2},
    {"angle_id": "a2", "angle": "Know the price before the demo", "quote_ids": ["q5", "q6"],
     "proof": ["Public pricing page with renewal rates"],
     "offer": "See the full price, including year two, before any demo.", "provability": 3, "distinctiveness": 3},
    {"angle_id": "a3", "angle": "Reports your boss reads", "quote_ids": ["q4"],
     "proof": [], "offer": "One report your boss opens.", "provability": 2, "distinctiveness": 2},
]


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def jsonl(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.sources = os.path.join(self.d, "sources.jsonl")
        self.quotes = os.path.join(self.d, "quotes.jsonl")
        self.angles = os.path.join(self.d, "angles.jsonl")
        write(self.sources, jsonl(SOURCES))
        write(self.quotes, jsonl(QUOTES))
        write(self.angles, jsonl(ANGLES))

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = qm.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def load(self):
        return qm.load_sources(self.sources), qm.load_quotes(self.quotes), qm.load_angles(self.angles)


class TestIngest(Base):
    def test_jsonl_normalizes_fields_and_types(self):
        recs, warnings = qm.normalize_sources(qm.load_sources_any(self.sources))
        self.assertEqual(len(recs), 5)
        self.assertEqual(recs[1]["source_type"], "sales_call")
        self.assertEqual(recs[0]["customer_id"], "cust-a")
        self.assertEqual(warnings, [])

    def test_csv_ingest(self):
        p = os.path.join(self.d, "src.csv")
        write(p, "id,customer,type,url,transcript\n"
                 "c1,ann,ticket,https://example.com/1,\"It crashes, every Monday\"\n"
                 "c2,bob,reddit,,The export is slow\n")
        code, out, err = self.run_cli("ingest", p)
        self.assertEqual(code, 0)
        rows = [json.loads(x) for x in out.splitlines()]
        self.assertEqual(rows[0]["text"], "It crashes, every Monday")
        self.assertEqual(rows[0]["customer_id"], "ann")
        self.assertEqual(rows[0]["source_type"], "support_ticket")
        self.assertEqual(rows[1]["source_type"], "reddit")

    def test_markdown_ingest(self):
        p = os.path.join(self.d, "calls.md")
        write(p, "# Notes\n\n## source: call-09\ncustomer_id: cust-z\ntype: sales_call\n"
                 "url: https://example.com/9\n\nWe needed it to work offline.\n\n"
                 "### call-10\n- speaker: cust-y\n\nOffline mode saved our field team.\n")
        recs, _ = qm.normalize_sources(qm.load_sources_any(p))
        self.assertEqual([r["id"] for r in recs], ["call-09", "call-10"])
        self.assertEqual(recs[0]["customer_id"], "cust-z")
        self.assertEqual(recs[0]["url"], "https://example.com/9")
        self.assertEqual(recs[0]["text"], "We needed it to work offline.")
        self.assertEqual(recs[1]["customer_id"], "cust-y")
        self.assertEqual(recs[1]["text"], "Offline mode saved our field team.")

    def test_directory_ingest_and_missing_customer_warning(self):
        sub = os.path.join(self.d, "raw")
        os.mkdir(sub)
        write(os.path.join(sub, "a.txt"), "Plain thread text with no header.")
        write(os.path.join(sub, "b.json"), json.dumps([{"id": "j1", "text": "hello"}]))
        outp = os.path.join(self.d, "norm.jsonl")
        code, out, err = self.run_cli("ingest", sub, "-o", outp)
        self.assertEqual(code, 0)
        with open(outp) as fh:
            rows = [json.loads(x) for x in fh]
        self.assertEqual(len(rows), 2)
        self.assertIn("no customer_id", err)

    def test_duplicate_source_ids_dropped(self):
        recs, warnings = qm.normalize_sources([{"id": "x", "text": "a"}, {"id": "x", "text": "b"}])
        self.assertEqual(len(recs), 1)
        self.assertTrue(any("duplicate" in w for w in warnings))

    def test_bad_json_reports_error(self):
        p = os.path.join(self.d, "bad.jsonl")
        write(p, '{"id": "a"}\nnot json\n')
        code, out, err = self.run_cli("ingest", p)
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)


class TestVerify(Base):
    def test_exact_quotes_pass(self):
        sources, quotes, _ = self.load()
        res = qm.verify_quotes(sources, quotes)
        self.assertTrue(all(r["status"] == "PASS" and r["match"] == "exact" for r in res))
        code, out, _ = self.run_cli("verify", "--sources", self.sources, "--quotes", self.quotes)
        self.assertEqual(code, 0)
        self.assertIn("Verified 6/6", out)

    def test_paraphrase_and_invention_fail(self):
        write(self.quotes, jsonl([
            {"quote_id": "p1", "source_id": "call-01", "text": "Setup took our team three weeks!"},
            {"quote_id": "p2", "source_id": "call-01", "text": "Onboarding took our team three weeks"},
            {"quote_id": "p3", "source_id": "call-02", "text": "we lost a whole month"},
            {"quote_id": "p4", "source_id": "nope", "text": "anything"},
            {"quote_id": "p5", "source_id": "", "text": "Setup took"},
        ]))
        sources, quotes, _ = self.load()
        res = {r["quote_id"]: r for r in qm.verify_quotes(sources, quotes)}
        self.assertEqual(res["p1"]["status"], "FAIL")  # added punctuation
        self.assertEqual(res["p2"]["status"], "FAIL")  # synonym swap
        self.assertEqual(res["p3"]["status"], "FAIL")  # case change
        self.assertIn("not found", res["p4"]["reason"])
        self.assertEqual(res["p5"]["reason"], "no source_id cited")
        code, out, _ = self.run_cli("verify", "--sources", self.sources, "--quotes", self.quotes, "--format", "json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["failed"], 5)

    def test_whitespace_and_typography_tolerance(self):
        write(self.quotes, jsonl([
            {"quote_id": "w1", "source_id": "call-01", "text": "Buyer: Setup took our team three weeks,\nand nobody warned us."},
            {"quote_id": "w2", "source_id": "ticket-07", "text": "I can\u2019t tell which report"},
            {"quote_id": "w3", "source_id": "call-02", "text": "\"We lost a whole month\""},
        ]))
        sources, quotes, _ = self.load()
        res = {r["quote_id"]: r for r in qm.verify_quotes(sources, quotes)}
        self.assertEqual(res["w1"]["match"], "whitespace")
        self.assertEqual(res["w2"]["match"], "typography")
        self.assertTrue(res["w3"]["match"].endswith("outer_quotes_ignored"))
        strict = {r["quote_id"]: r for r in qm.verify_quotes(sources, quotes, strict=True)}
        self.assertEqual(strict["w1"]["status"], "FAIL")
        self.assertEqual(strict["w2"]["status"], "FAIL")

    def test_customer_mismatch_noted_and_source_wins(self):
        write(self.quotes, jsonl([{"quote_id": "m1", "source_id": "call-02", "customer_id": "cust-a",
                                   "text": "the import kept failing"}]))
        sources, quotes, _ = self.load()
        r = qm.verify_quotes(sources, quotes)[0]
        self.assertEqual(r["customer_id"], "cust-b")
        self.assertIn("source wins", r["note"])

    def test_csv_quotes(self):
        p = os.path.join(self.d, "q.csv")
        write(p, "quote_id,source_id,text,angle_ids\nq1,call-02,the import kept failing,a1;a2\n")
        qs = qm.load_quotes(p)
        self.assertEqual(qs[0]["angle_ids"], ["a1", "a2"])


class TestScoring(Base):
    def test_chatty_customer_counts_once(self):
        sources, quotes, angles = self.load()
        rows, _, _ = qm.score_angles(sources, quotes, angles)
        a1 = next(r for r in rows if r["angle_id"] == "a1")
        self.assertEqual(a1["verified_quotes"], 3)
        self.assertEqual(a1["unique_buyers"], 2)  # q1 and q2 are both cust-a
        self.assertEqual(a1["buyers"], ["cust-a", "cust-b"])

    def test_score_formula_and_ranking(self):
        sources, quotes, angles = self.load()
        rows, _, _ = qm.score_angles(sources, quotes, angles)
        by = {r["angle_id"]: r for r in rows}
        # a1: freq 2/2=1, prov 3, dist 2 -> 40 + 30 + 20 = 90
        self.assertAlmostEqual(by["a1"]["score"], 90.0)
        # a2: freq 2/2=1, prov 3, dist 3 -> 100
        self.assertAlmostEqual(by["a2"]["score"], 100.0)
        self.assertEqual(rows[0]["angle_id"], "a2")
        self.assertEqual([r["rank"] for r in rows], [1, 2, 3])

    def test_unverified_quotes_do_not_count(self):
        write(self.quotes, jsonl(QUOTES + [{"quote_id": "q9", "source_id": "forum-03",
                                            "text": "I want a refund for the demo"}]))
        write(self.angles, jsonl(ANGLES + [{"angle_id": "a4", "angle": "Refunds", "quote_ids": ["q9"],
                                            "proof": ["refund policy"], "provability": 3, "distinctiveness": 3}]))
        sources, quotes, angles = self.load()
        rows, _, failed = qm.score_angles(sources, quotes, angles)
        a4 = next(r for r in rows if r["angle_id"] == "a4")
        self.assertEqual(a4["unique_buyers"], 0)
        self.assertEqual(a4["gate"], "BLOCKED")
        self.assertIn("no verified quote", a4["gate_reasons"])
        self.assertEqual(len(failed), 1)

    def test_defaults_for_missing_ratings(self):
        write(self.angles, jsonl([{"angle_id": "d1", "angle": "x", "quote_ids": ["q4"], "proof": ["p"]},
                                  {"angle_id": "d2", "angle": "y", "quote_ids": ["q5"]}]))
        sources, quotes, angles = self.load()
        by = {r["angle_id"]: r for r in qm.score_angles(sources, quotes, angles)[0]}
        self.assertEqual(by["d1"]["provability"], 2)
        self.assertEqual(by["d1"]["distinctiveness"], 1)
        self.assertTrue(by["d1"]["distinctiveness_defaulted"])
        self.assertEqual(by["d2"]["provability"], 0)

    def test_quote_angle_links_from_quote_records(self):
        write(self.quotes, jsonl([dict(q, angle_ids=["a5"]) for q in QUOTES[:2]] + QUOTES[2:]))
        write(self.angles, jsonl([{"angle_id": "a5", "angle": "linked", "proof": ["p"]}]))
        sources, quotes, angles = self.load()
        a5 = qm.score_angles(sources, quotes, angles)[0][0]
        self.assertEqual(a5["verified_quotes"], 2)
        self.assertEqual(a5["unique_buyers"], 1)

    def test_missing_customer_falls_back_to_source(self):
        write(self.sources, jsonl([{"id": "s1", "text": "alpha beta"}, {"id": "s2", "text": "alpha beta"}]))
        write(self.quotes, jsonl([{"quote_id": "q1", "source_id": "s1", "text": "alpha"},
                                  {"quote_id": "q2", "source_id": "s2", "text": "beta"}]))
        write(self.angles, jsonl([{"angle_id": "a1", "angle": "z", "quote_ids": ["q1", "q2"], "proof": ["p"]}]))
        sources, quotes, angles = self.load()
        self.assertEqual(qm.score_angles(sources, quotes, angles)[0][0]["unique_buyers"], 2)


class TestCalibration(Base):
    def corrections(self, data):
        p = os.path.join(self.d, "corrections.json")
        write(p, json.dumps(data))
        return p

    def test_alias_merges_same_buyer(self):
        sources, quotes, angles = self.load()
        rows, _, _ = qm.score_angles(sources, quotes, angles, {"customer_aliases": {"cust-b": "cust-a"}})
        a1 = next(r for r in rows if r["angle_id"] == "a1")
        self.assertEqual(a1["unique_buyers"], 1)

    def test_quote_customer_override_and_exclude_quote(self):
        sources, quotes, angles = self.load()
        rows, _, _ = qm.score_angles(sources, quotes, angles, {"quote_customer": {"q2": "cust-q"}})
        self.assertEqual(next(r for r in rows if r["angle_id"] == "a1")["unique_buyers"], 3)
        rows, _, _ = qm.score_angles(sources, quotes, angles, {"exclude_quotes": ["q3"]})
        a1 = next(r for r in rows if r["angle_id"] == "a1")
        self.assertEqual(a1["unique_buyers"], 1)
        self.assertEqual(a1["dropped_quotes"][0]["reason"], "excluded by corrections")

    def test_angle_corrections_change_scores_and_gate(self):
        sources, quotes, angles = self.load()
        corr = {"angles": {"a2": {"distinctiveness": 0, "note": "competitors say the same"},
                           "a3": {"proof": [{"text": "Usage log: 61% open the weekly report", "source": "analytics"}]},
                           "a1": {"exclude": True}}}
        by = {r["angle_id"]: r for r in qm.score_angles(sources, quotes, angles, corr)[0]}
        self.assertEqual(by["a2"]["distinctiveness"], 0)
        self.assertAlmostEqual(by["a2"]["score"], 70.0)
        self.assertEqual(by["a3"]["gate"], "PASS")
        self.assertEqual(by["a1"]["gate"], "BLOCKED")
        self.assertIn("excluded by corrections", by["a1"]["gate_reasons"])

    def test_corrections_loaded_from_cli(self):
        p = self.corrections({"angles": {"a2": {"provability": 9}}})
        code, out, _ = self.run_cli("score", "--sources", self.sources, "--quotes", self.quotes,
                                    "--angles", self.angles, "--corrections", p, "--format", "json")
        self.assertEqual(code, 0)
        a2 = next(a for a in json.loads(out)["angles"] if a["angle_id"] == "a2")
        self.assertEqual(a2["provability"], 3)  # clamped to 0..3


class TestProofGate(Base):
    def test_no_proof_blocks_angle(self):
        sources, quotes, angles = self.load()
        rows, _, _ = qm.score_angles(sources, quotes, angles)
        a3 = next(r for r in rows if r["angle_id"] == "a3")
        self.assertEqual(a3["gate"], "BLOCKED")
        self.assertIn("no proof", a3["gate_reasons"])
        kept = [r["angle_id"] for r in qm.kept_angles(rows, 5)]
        self.assertNotIn("a3", kept)

    def test_placeholder_proof_counts_as_no_proof(self):
        write(self.angles, jsonl([{"angle_id": "a1", "angle": "x", "quote_ids": ["q1"], "proof": ["TBD"]}]))
        sources, quotes, angles = self.load()
        self.assertEqual(qm.score_angles(sources, quotes, angles)[0][0]["gate"], "BLOCKED")

    def test_provability_zero_blocks(self):
        write(self.angles, jsonl([{"angle_id": "a1", "angle": "x", "quote_ids": ["q1"], "proof": ["some proof"],
                                   "provability": 0}]))
        sources, quotes, angles = self.load()
        r = qm.score_angles(sources, quotes, angles)[0][0]
        self.assertEqual(r["gate"], "BLOCKED")
        self.assertIn("provability 0", r["gate_reasons"])

    def test_export_exit_code_when_nothing_passes(self):
        write(self.angles, jsonl([{"angle_id": "a3", "angle": "x", "quote_ids": ["q4"], "proof": []}]))
        code, out, _ = self.run_cli("export", "--sources", self.sources, "--quotes", self.quotes, "--angles", self.angles)
        self.assertEqual(code, 1)
        self.assertIn("No angle passed the proof gate", out)


class TestExport(Base):
    def test_markdown_export_has_quotes_links_and_blocked(self):
        code, out, _ = self.run_cli("export", "--sources", self.sources, "--quotes", self.quotes, "--angles", self.angles)
        self.assertEqual(code, 0)
        self.assertIn("See the full price, including year two, before any demo.", out)
        self.assertIn('"pricing jumped after the first year"', out)
        self.assertIn("https://example.com/r/12", out)
        self.assertIn("## Blocked by the proof gate", out)
        self.assertIn("a3", out)
        self.assertNotIn("One report your boss opens.", out)

    def test_json_export_and_top_limit(self):
        code, out, _ = self.run_cli("export", "--sources", self.sources, "--quotes", self.quotes,
                                    "--angles", self.angles, "--format", "json", "--top", "1")
        data = json.loads(out)
        self.assertEqual(len(data["kept"]), 1)
        self.assertEqual(data["kept"][0]["angle_id"], "a2")
        self.assertEqual(data["kept"][0]["quotes"][0]["url"], "https://example.com/r/12")
        self.assertEqual(data["blocked"][0]["angle_id"], "a3")

    def test_score_markdown_table(self):
        code, out, _ = self.run_cli("score", "--sources", self.sources, "--quotes", self.quotes, "--angles", self.angles)
        self.assertEqual(code, 0)
        self.assertIn("| # | angle | unique buyers |", out)
        self.assertIn("BLOCKED: no proof", out)

    def test_weekend_summary(self):
        code, out, _ = self.run_cli("weekend", "--sources", self.sources, "--quotes", self.quotes, "--angles", self.angles)
        self.assertEqual(code, 0)
        self.assertIn("Quotes checked: 6, verified: 6, failed: 0", out)
        self.assertIn("Kept: 2", out)

    def test_weekend_flags_failed_quotes_and_exits_1(self):
        write(self.quotes, jsonl(QUOTES + [{"quote_id": "q8", "source_id": "call-02", "text": "invented sentence"}]))
        code, out, _ = self.run_cli("weekend", "--sources", self.sources, "--quotes", self.quotes,
                                    "--angles", self.angles, "--format", "json")
        self.assertEqual(code, 1)
        data = json.loads(out)
        self.assertEqual(data["quotes_failed"], 1)
        self.assertEqual(data["failed"][0]["quote_id"], "q8")

    def test_output_file_and_ascii(self):
        outp = os.path.join(self.d, "report.md")
        code, out, _ = self.run_cli("weekend", "--sources", self.sources, "--quotes", self.quotes,
                                    "--angles", self.angles, "-o", outp)
        self.assertEqual(code, 0)
        self.assertEqual(out, "")
        with open(outp, "rb") as fh:
            data = fh.read()
        data.decode("ascii")

    def test_no_command_shows_help(self):
        code, out, err = self.run_cli()
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
