"""MAD Bounty Hunter tests. Stdlib unittest; no network, no key, no chain writes.

Run:  python3 -m unittest discover -s tests -v      (from skill/mad-bounty-hunter)
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
for p in (SCRIPTS, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import hunter  # noqa: E402
import pipeline  # noqa: E402
from fake_chain import FakeReader, load_feed  # noqa: E402

NOW_OPEN = 1797065400          # 2026-12-12 08:50 UTC, 24s after the open-state block
FEED_TS = 1797065400


def cfg(**kw) -> pipeline.HunterConfig:
    base = dict(skills=["AI SEO", "benchmark"], max_deposit_usdc=0.5, min_net_usdc=1.0, time_budget_hours=24,
                trusted_rubric_hosts=["madbounty.org"], allowed_assets=["USDC"], gas_budget_usdc=0.5,
                trusted_verifiers=["0xAB132ED224dea155959a9b057Fae88d658f02493"], worker="0x"+"22"*20)
    base.update(kw)
    return pipeline.HunterConfig(**base)


def safety_ok(bid: int) -> dict:
    return {"id": str(bid), "safe": True, "coreVersion": 2, "warnings": [], "bounty": {"id": str(bid), "state": "Open"}, "verifierKind": "adapter"}


class FakeRubric:
    def __init__(self, payload=None, exc=None):
        self.payload, self.exc = payload, exc
        self.calls = []

    def __call__(self, url, spec, spec_hash):
        self.calls.append(url)
        if self.exc:
            raise self.exc
        return self.payload or {"url": url, "acceptance_criteria": [{"id": "A1"}], "required_fields": "x", "pilot_id": "P13"}


def entry43() -> dict:
    return load_feed("open_id43.json")["bounties"][0]


def run(feed=None, reader=None, config=None, **kw):
    return pipeline.run_once(config or cfg(), feed=feed if feed is not None else load_feed("open_id43.json"),
                             reader=reader or FakeReader(), now=kw.pop("now", FEED_TS), safety=kw.pop("safety", safety_ok),
                             rubric_fetcher=kw.pop("rubric_fetcher", FakeRubric()), **kw)


class FeedValidation(unittest.TestCase):
    def test_real_empty_feed_is_suppressed_not_work(self):
        feed = load_feed("open_empty.json")
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=1797590340)
        self.assertEqual(cm.exception.code, "FEED_EMPTY")
        r = pipeline.run_once(cfg(), feed=feed, reader=FakeReader(), now=1797590340, safety=safety_ok)
        self.assertEqual(r["status"], "suppressed")
        self.assertEqual(r["code"], "FEED_EMPTY")
        self.assertNotIn("drafts", r)

    def test_stale(self):
        feed = load_feed("open_id43.json")
        feed["generatedAt"] = "2026-12-12 08:00 UTC"
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=1797065400 + 31 * 60)
        self.assertEqual(cm.exception.code, "FEED_STALE")

    def test_future(self):
        feed = load_feed("open_id43.json")
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=FEED_TS - 3600)
        self.assertEqual(cm.exception.code, "FEED_FUTURE")

    def test_wrong_chain(self):
        feed = load_feed("open_id43.json")
        feed["chainId"] = 84532
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=FEED_TS)
        self.assertEqual(cm.exception.code, "FEED_WRONG_CHAIN")

    def test_count_mismatch(self):
        feed = load_feed("open_id43.json")
        feed["count"] = 2
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=FEED_TS)
        self.assertEqual(cm.exception.code, "FEED_COUNT_MISMATCH")

    def test_bad_generated_at(self):
        feed = load_feed("open_id43.json")
        feed["generatedAt"] = "yesterday"
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed(feed, now=FEED_TS)
        self.assertEqual(cm.exception.code, "FEED_GENERATED_AT_INVALID")

    def test_not_json(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_feed([], now=FEED_TS)
        self.assertEqual(cm.exception.code, "FEED_MALFORMED")

    def test_unavailable_feed(self):
        # an unroutable port is unavailable, not empty
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.fetch_feed("http://127.0.0.1:9/open.json", now=FEED_TS, timeout=1)
        self.assertEqual(cm.exception.code, "FEED_UNAVAILABLE")


class SpecAndRubric(unittest.TestCase):
    def test_real_spec_hash_matches_canonical_json(self):
        e = entry43()
        self.assertTrue(hunter.spec_matches(e["spec"], e["specHash"]))
        self.assertTrue(hunter.spec_matches(json.dumps(e["spec"]), e["specHash"]))

    def test_hash_mismatch_suppresses(self):
        e = entry43(); e["spec"] = dict(e["spec"], title="tampered")
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "SPEC_HASH_MISMATCH")

    def test_missing_spec_suppresses(self):
        e = entry43(); e["spec"] = None
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "SPEC_MISSING")

    def test_missing_spec_hash_suppresses(self):
        e = entry43(); e["specHash"] = None
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "SPEC_HASH_MISSING")

    def test_evidence_incomplete(self):
        spec = {"title": "x", "deliverable": "short"}
        ok, why = hunter.evidence_instructions_complete(spec)
        self.assertFalse(ok, why)

    def test_untrusted_rubric_host(self):
        e = entry43(); e["rubricUrl"] = "https://evil.example/rubrics/P13.json"
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "RUBRIC_UNTRUSTED")

    def test_real_rubric_fixture_is_valid(self):
        e = entry43()
        r = load_feed("rubric_P13.json")
        out = hunter.validate_rubric(r, "https://madbounty.org/rubrics/P13.json", e["specHash"])
        self.assertEqual(r["v2_core"].lower(), hunter.CORE_V2_LC)
        self.assertGreater(len(out["acceptance_criteria"]), 0)
        self.assertEqual(r["bounty_id"], 43)
        self.assertEqual(r["chain"], 8453)

    def test_rubric_wrong_core_suppresses(self):
        e = entry43()
        r = dict(load_feed("rubric_P13.json"), v2_core="0x" + "ab" * 20)
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_rubric(r, "https://madbounty.org/rubrics/P13.json", e["specHash"])
        self.assertEqual(cm.exception.code, "RUBRIC_WRONG_CORE")

    def test_rubric_no_criteria_suppresses(self):
        e = entry43()
        r = dict(load_feed("rubric_P13.json"), acceptance_criteria=[])
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_rubric(r, "https://madbounty.org/rubrics/P13.json", e["specHash"])
        self.assertEqual(cm.exception.code, "RUBRIC_NO_CRITERIA")

    def test_rubric_spec_mismatch_suppresses(self):
        e = entry43()
        r = dict(load_feed("rubric_P13.json"), specHash="0x" + "cd" * 32)
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.validate_rubric(r, "https://madbounty.org/rubrics/P13.json", e["specHash"])
        self.assertEqual(cm.exception.code, "RUBRIC_SPEC_MISMATCH")

    def test_rubric_unavailable_raises(self):
        # a refused local connection is unavailable, not "no rubric"
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.http_get("http://127.0.0.1:9/rubrics/P13.json", timeout=1)
        self.assertEqual(cm.exception.code, "FEED_UNAVAILABLE")
        # and fetch_rubric maps a non-200 to RUBRIC_UNAVAILABLE
        orig = hunter.http_get
        hunter.http_get = lambda url, timeout=20.0, headers=None: (404, b"", {})
        try:
            with self.assertRaises(hunter.Suppressed) as cm2:
                hunter.fetch_rubric("https://madbounty.org/rubrics/P13.json", entry43()["spec"], entry43()["specHash"])
            self.assertEqual(cm2.exception.code, "RUBRIC_UNAVAILABLE")
        finally:
            hunter.http_get = orig

    def test_v1_entry_refused(self):
        e = entry43(); e["coreVersion"] = 1
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "NOT_V2")

    def test_mad_asset_refused(self):
        e = entry43(); e["asset"] = "MAD"
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_record(e, cfg(), FakeReader(), rubric_fetcher=FakeRubric())
        self.assertEqual(cm.exception.code, "ASSET_UNSUPPORTED")


class ChainChecks(unittest.TestCase):
    def test_terms_changed(self):
        e = entry43(); e["reward"] = "9999999"
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(e, cfg(), FakeReader())
        self.assertEqual(cm.exception.code, "TERMS_CHANGED")

    def test_zero_vault(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(), FakeReader(vault_balance=0))
        self.assertEqual(cm.exception.code, "UNDERFUNDED")

    def test_expired(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(), FakeReader(head_ts=1797496366))
        self.assertEqual(cm.exception.code, "EXPIRED")

    def test_not_open(self):
        hx = open(os.path.join(HERE, "fixtures", "getbounty43_open.hex")).read().strip()
        # set state word (index 13) to Claimed (2)
        words = [hx[2 + i * 64:2 + (i + 1) * 64] for i in range(len(hx[2:]) // 64)]
        words[13] = "2".rjust(64, "0")
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(), FakeReader(state_hex="0x" + "".join(words)))
        self.assertEqual(cm.exception.code, "NOT_OPEN")

    def test_wrong_chain(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(), FakeReader(chain_id=84532))
        self.assertEqual(cm.exception.code, "CHAIN_WRONG")

    def test_untrusted_verifier_kind(self):
        for kind in ("inert", "foreignAdapter"):
            with self.assertRaises(hunter.Suppressed) as cm:
                pipeline.check_chain(entry43(), cfg(), FakeReader(verifier_kind=kind, verifier_configured=False))
            self.assertEqual(cm.exception.code, "VERIFIER_UNTRUSTED")

    def test_verifier_not_configured(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(), FakeReader(verifier_configured=False))
        self.assertEqual(cm.exception.code, "VERIFIER_UNCONFIGURED")

    def test_verifier_not_in_operator_list(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(trusted_verifiers=["0x" + "11" * 20]), FakeReader())
        self.assertEqual(cm.exception.code, "VERIFIER_UNTRUSTED")

    def test_panel_configured_from_real_fixture(self):
        vc = FakeReader().verifier_config("0xAB132ED224dea155959a9b057Fae88d658f02493", 43)
        self.assertEqual(vc["kind"], "adapter")
        self.assertTrue(vc["configured"])
        self.assertEqual(vc["threshold"], 1)
        self.assertEqual(len(vc["signers"]), 1)

    def test_deposit_over_limit(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(max_deposit_usdc=0.1), FakeReader())
        self.assertEqual(cm.exception.code, "DEPOSIT_OVER_LIMIT")

    def test_worker_ineligible_zero_balance(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(worker="0x" + "22" * 20), FakeReader(worker_balance=0))
        self.assertEqual(cm.exception.code, "WORKER_INELIGIBLE")

    def test_worker_self_deal(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_chain(entry43(), cfg(worker="0x899E3B368a77a03c914ad65398Fe290769eeB268"), FakeReader())
        self.assertEqual(cm.exception.code, "WORKER_SELF_DEAL")

    def test_posted_hash_mismatch(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            pipeline.check_posted_hash(entry43(), FakeReader(posted_hash="0x" + "ab" * 32))
        self.assertEqual(cm.exception.code, "POSTED_HASH_MISMATCH")

    def test_posted_log_real_fixture_decodes(self):
        p = FakeReader().posted_log(43, 66068528, 69375006)
        self.assertEqual(p["id"], 43)
        self.assertEqual(p["specHash"], entry43()["specHash"])
        self.assertEqual(p["reward"], 2_500_000)
        self.assertEqual(p["vault"], "0xaf54d6c67e3a7cba78e1b3b706ecee23c3f8bdb8")

    def test_time_budget_too_short(self):
        ok, why, _ = pipeline.time_budget_ok(cfg(time_budget_hours=1000), FakeReader(), 43, 1797065376)
        self.assertFalse(ok)


class Economics(unittest.TestCase):
    def test_fee_and_net(self):
        m = hunter.compute_economics(reward=2_500_000, deposit=250_000, fee_bps=500, gas_units=90_000,
                                     gas_price_wei=6_000_000, eth_usd=1459.3485)
        self.assertEqual(m["fee_units"], 125_000)            # 5% of 2.50
        self.assertEqual(m["net_after_fee_units"], 2_375_000)
        self.assertGreater(m["gas_estimate_usdc_units"], 0)
        self.assertEqual(m["net_usdc_units"], 2_375_000 - m["gas_estimate_usdc_units"])
        # deposit is at risk, returned on accept, never part of net
        self.assertEqual(m["deposit_at_risk_units"], 250_000)
        self.assertTrue(m["deposit_returned_on_accept"])
        self.assertNotIn(m["deposit_at_risk_units"], (m["net_usdc_units"],))

    def test_gas_unknown_suppresses(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.compute_economics(reward=2_500_000, deposit=250_000, fee_bps=500, gas_units=0, gas_price_wei=1, eth_usd=1)
        self.assertEqual(cm.exception.code, "GAS_UNKNOWN")

    def test_fee_unknown_suppresses(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.compute_economics(reward=2_500_000, deposit=250_000, fee_bps=600, gas_units=1, gas_price_wei=1, eth_usd=1)
        self.assertEqual(cm.exception.code, "FEE_UNKNOWN")

    def test_zero_reward(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.compute_economics(reward=0, deposit=0, fee_bps=500, gas_units=1, gas_price_wei=1, eth_usd=1)
        self.assertEqual(cm.exception.code, "REWARD_ZERO")


class SafetyMcp(unittest.TestCase):
    def _run_fake(self, mode: str):
        payload = safety_ok(44 if mode == 'wrong_id' else 43)
        if mode == 'unsafe': payload['safe'] = False
        if mode == 'v1': payload['coreVersion'] = 1
        if mode == 'error': payload = None
        return hunter.safety_result({'43': {'checkedAt': 101, 'result': payload}},43,102)

    def test_stale_refused(self):
        with self.assertRaises(hunter.Suppressed):
            hunter.safety_result({'43': {'checkedAt': 101,'result':safety_ok(43)}},43,500)

    def test_ok(self):
        s = self._run_fake("ok")
        self.assertEqual(s["coreVersion"], 2)
        self.assertTrue(s["safe"])

    def test_v1_server_refused(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            self._run_fake("v1")
        self.assertEqual(cm.exception.code, "SAFETY_MCP_WRONG_CORE")

    def test_error_refused(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            self._run_fake("error")
        self.assertEqual(cm.exception.code, "SAFETY_MCP_ERROR")

    def test_unavailable_server_refused(self):
        with self.assertRaises(hunter.Suppressed) as cm:
            hunter.safety_result({},43,100)
        self.assertEqual(cm.exception.code, "SAFETY_MCP_UNAVAILABLE")

    def test_unsafe_and_wrong_id_suppress_in_pipeline(self):
        for mode, code in (("unsafe", "SAFETY_UNSAFE"), ("wrong_id", "SAFETY_MCP_ERROR"), ("v1", "SAFETY_MCP_WRONG_CORE")):
            r = pipeline.evaluate_entry(entry43(), cfg(), FakeReader(), now=FEED_TS,
                                        safety=lambda bid, m=mode: self._run_fake(m), rubric_fetcher=FakeRubric())
            self.assertEqual(r["status"], "suppressed", mode)
            self.assertEqual(r["code"], code, mode)

    def test_no_safety_is_suppressed(self):
        r = pipeline.evaluate_entry(entry43(), cfg(), FakeReader(), now=FEED_TS, safety=None, rubric_fetcher=FakeRubric())
        self.assertEqual(r["code"], "SAFETY_UNCHECKED")


class EndToEnd(unittest.TestCase):
    def test_valid_funded_record_returns_draft_never_transaction(self):
        r = run()
        self.assertEqual(r["status"], "ok")
        self.assertEqual(len(r["drafts"]), 1)
        d = r["drafts"][0]
        self.assertEqual(d["status"], "draft")
        self.assertEqual(d["id"], 43)
        self.assertEqual(d["economics"]["fee_units"], 125_000)
        text = pipeline.render_draft(d)
        self.assertIn("DRAFT ALERT", text)
        self.assertIn("not a transaction", text)
        self.assertIn("net accepted", text)
        self.assertIn("deposit risk", text)
        # no transaction-shaped field anywhere in the result
        blob = json.dumps(r, default=str).lower()
        for word in ("txhash", "tx_hash", "signedtx", "rawtransaction", "sendrawtransaction", "eth_sendtransaction"):
            self.assertNotIn(word, blob)
        self.assertEqual(d["safety"]["coreVersion"], 2)

    def test_feed_generated_at_used(self):
        r = run()
        self.assertEqual(r["generated_at_iso"], "2026-12-12 08:45 UTC")

    def test_dedupe(self):
        feed = load_feed("open_id43.json")
        feed["bounties"] = [feed["bounties"][0], dict(feed["bounties"][0])]
        feed["count"] = 2
        r = run(feed=feed)
        self.assertEqual(len(r["drafts"]), 1)
        self.assertEqual([s["code"] for s in r["suppressed"]], ["DUPLICATE"])

    def test_skill_no_match(self):
        r = run(config=cfg(skills=["solidity auditing"]))
        self.assertEqual(r["drafts"], [])
        self.assertEqual(r["suppressed"][0]["code"], "SKILL_NO_MATCH")

    def test_net_below_floor(self):
        r = run(config=cfg(min_net_usdc=2.40))
        self.assertEqual(r["suppressed"][0]["code"], "NET_BELOW_FLOOR")

    def test_gas_over_budget(self):
        r = run(config=cfg(gas_budget_usdc=0.000001))
        self.assertEqual(r["suppressed"][0]["code"], "GAS_OVER_BUDGET")

    def test_missing_limits_denied(self):
        for bad in (dict(skills=[]), dict(max_deposit_usdc=None), dict(min_net_usdc=None), dict(time_budget_hours=None),
                    dict(trusted_rubric_hosts=[]), dict(allowed_assets=[]), dict(gas_budget_usdc=None)):
            with self.assertRaises(hunter.Suppressed) as cm:
                cfg(**bad).validate()
            self.assertEqual(cm.exception.code, "CONFIG_INCOMPLETE", bad)
        with self.assertRaises(hunter.Suppressed) as cm:
            cfg(allowed_assets=["MAD"]).validate()
        self.assertEqual(cm.exception.code, "ASSET_UNSUPPORTED")

    def test_config_refuses_private_key(self):
        import tempfile
        import hunt
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"skills": ["x"], "max_deposit_usdc": 1, "min_net_usdc": 1, "time_budget_hours": 1,
                       "trusted_rubric_hosts": ["madbounty.org"], "allowed_assets": ["USDC"], "gas_budget_usdc": 0.1,
                       "private_key": "0x" + "11" * 32}, f)
            p = f.name
        try:
            with self.assertRaises(hunter.Suppressed) as cm:
                hunt.load_config(p)
            self.assertIn(cm.exception.code, ("CONFIG_FORBIDDEN", "CONFIG_INVALID"))
        finally:
            os.unlink(p)

    def test_no_signing_surface_in_scripts(self):
        banned = re.compile(r"eth_sendRawTransaction|eth_sendTransaction|eth_sign|personal_sign|eth_accounts|"
                            r"signTypedData|privateKeyToAccount|MADB_PRIVATE_KEY|\.approve\(")
        for name in ("hunter.py", "pipeline.py", "hunt.py"):
            src = open(os.path.join(SCRIPTS, name)).read()
            self.assertIsNone(banned.search(src), name)


class Cli(unittest.TestCase):
    def test_cli_real_empty_feed_exits_3(self):
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"skills": ["AI SEO"], "max_deposit_usdc": 0.5, "min_net_usdc": 1, "time_budget_hours": 24,
                       "trusted_rubric_hosts": ["madbounty.org"], "allowed_assets": ["USDC"], "gas_budget_usdc": 0.5}, f)
            cp = f.name
        try:
            out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "hunt.py"), "--config", cp,
                                  "--feed", os.path.join(HERE, "fixtures", "open_empty.json"),
                                  "--now", "1797590340", "--json"], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 3, out.stderr)
            self.assertIn("FEED_EMPTY", out.stdout)
        finally:
            os.unlink(cp)


if __name__ == "__main__":
    unittest.main()