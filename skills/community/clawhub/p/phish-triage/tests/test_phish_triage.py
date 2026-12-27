#!/usr/bin/env python3
"""Tests for phish_triage.py — stdlib unittest, no network, no fixtures
outside this repo.

Run from the skill root:
    python3 -m unittest tests.test_phish_triage -v
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import phish_triage as pt

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "phish_triage.py"
BRANDS = ROOT / "config" / "known-brands.json"


def make_record(from_line="a@b.com", subject="Hello", body="Hello.",
                reply_to="", return_path="", auth="", html=""):
    return {
        "from": from_line,
        "reply_to": reply_to,
        "return_path": return_path,
        "subject": subject,
        "auth_results": auth,
        "received_count": 2,
        "body_text": body,
        "body_html": html,
        "attachments": [],
    }


def triage_record(record, config=None):
    cfg = config or pt.load_brands(BRANDS)
    return pt.triage(record, cfg)


class TestQrLure(unittest.TestCase):
    def test_qr_code_lure_flagged(self):
        record = make_record(
            body="Scan the QR code in the attached invitation to RSVP.")
        record["attachments"] = [
            {"filename": "invitation.pdf",
             "content_type": "application/pdf"}]
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("qr_code_lure"), 2)
        self.assertTrue(any("QR code destination" in c
                            for c in result["could_not_check"]))

    def test_vhdx_attachment_is_dangerous(self):
        record = make_record(body="Open the greeting card.")
        record["attachments"] = [
            {"filename": "Season_Greetings-Card.vhdx",
             "content_type": "application/octet-stream"}]
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("dangerous_attachment"), 3)


class TestVerdictThresholds(unittest.TestCase):
    def test_empty_mail_is_safe(self):
        result = triage_record(make_record())
        self.assertEqual(result["verdict"], "SAFE")
        self.assertEqual(result["score"], 0)

    def test_safe_meaning_says_not_proof(self):
        result = triage_record(make_record())
        self.assertIn("not proof", result["meaning"])

    def test_phishing_threshold(self):
        record = make_record(
            from_line='"PayPal Support" <security@paypa1-support.com>',
            subject="Verify your account",
            body="Dear customer, verify your account now.",
            html='<a href="http://paypa1-support.com/login">'
                 "https://www.paypal.com/signin</a>",
        )
        result = triage_record(record)
        self.assertEqual(result["verdict"], "PHISHING")
        self.assertGreaterEqual(result["score"], 6)

    def test_single_medium_signal_is_suspicious_not_phishing(self):
        record = make_record(
            from_line="Vendor <billing@vendor.com>",
            reply_to="other@vendor-pay.com",
            body="Please update bank details for the invoice.",
        )
        result = triage_record(record)
        self.assertEqual(result["verdict"], "SUSPICIOUS")


class TestHeaderChecks(unittest.TestCase):
    def test_auth_fail_is_strong(self):
        record = make_record(
            auth="mx.example.com; spf=fail; dkim=fail; dmarc=fail")
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("auth_fail"), 3)

    def test_auth_pass_scores_zero(self):
        record = make_record(
            auth="mx.example.com; spf=pass; dkim=pass; dmarc=pass")
        result = triage_record(record)
        self.assertEqual(result["score"], 0)
        self.assertTrue(any(s["check"] == "auth_pass"
                            for s in result["signals"]))

    def test_missing_auth_is_could_not_check(self):
        result = triage_record(make_record())
        self.assertTrue(any("Authentication-Results" in item
                            for item in result["could_not_check"]))

    def test_reply_to_mismatch(self):
        record = make_record(
            from_line="Shop <orders@shop.com>",
            reply_to="help@shop-support.net",
        )
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("reply_to_mismatch", checks)

    def test_matching_reply_to_is_quiet(self):
        record = make_record(
            from_line="Shop <orders@shop.com>",
            reply_to="help@shop.com",
        )
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("reply_to_mismatch", checks)

    def test_return_path_mismatch(self):
        record = make_record(
            from_line="Shop <orders@shop.com>",
            return_path="<bounce@other-domain.com>",
        )
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("return_path_mismatch", checks)


class TestSenderIdentity(unittest.TestCase):
    def test_display_name_spoof(self):
        record = make_record(
            from_line='"Microsoft Support" <help@micros0ft-help.com>')
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("display_name_spoof"), 3)

    def test_real_brand_domain_is_quiet(self):
        record = make_record(
            from_line='"PayPal" <service@paypal.com>')
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("display_name_spoof", checks)
        self.assertNotIn("lookalike_domain", checks)

    def test_real_brand_subdomain_is_quiet(self):
        record = make_record(
            from_line='"PayPal" <service@mail.paypal.com>')
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("lookalike_domain", checks)

    def test_lookalike_one_letter_off(self):
        record = make_record(from_line="X <noreply@paypa1.com>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("lookalike_domain", checks)

    def test_lookalike_hyphenated_one_letter_off(self):
        record = make_record(
            from_line="X <noreply@paypa1-support.com>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("lookalike_domain", checks)

    def test_lookalike_brand_in_longer_domain(self):
        record = make_record(from_line="X <noreply@paypal-secure-login.com>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("lookalike_domain", checks)

    def test_lookalike_brand_as_subdomain(self):
        record = make_record(from_line="X <noreply@paypal.com.evil.example>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("lookalike_domain", checks)

    def test_unrelated_domain_is_not_lookalike(self):
        record = make_record(from_line="X <noreply@random-shop.example>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("lookalike_domain", checks)

    def test_free_mailbox_claiming_brand(self):
        record = make_record(
            from_line='"Apple Support" <helpdesk2026@gmail.com>')
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("free_mail_brand_claim", checks)

    def test_allowlisted_domain_is_not_flagged(self):
        config = pt.load_brands(BRANDS)
        config["allowlist_domains"] = ["paypa1-support.com"]
        record = make_record(
            from_line='"PayPal Support" <security@paypa1-support.com>')
        result = triage_record(record, config)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("lookalike_domain", checks)


class TestLinkChecks(unittest.TestCase):
    def test_link_text_mismatch(self):
        record = make_record(
            html='<a href="http://evil.example/login">'
                 "https://www.amazon.com/signin</a>")
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("link_text_mismatch"), 3)

    def test_matching_link_is_quiet(self):
        record = make_record(
            html='<a href="https://acmestore.com/orders/1">'
                 "https://acmestore.com/orders/1</a>")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("link_text_mismatch", checks)

    def test_ip_literal_link(self):
        record = make_record(body="See http://192.168.0.99/login now.")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("ip_literal_url", checks)

    def test_credentials_in_url(self):
        record = make_record(body="Go to http://user:pass@evil.example/x")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("credentials_in_url", checks)

    def test_url_shortener_is_weak_only(self):
        record = make_record(body="Track it: https://bit.ly/abc123")
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("url_shortener"), 1)
        self.assertEqual(result["verdict"], "SAFE")

    def test_punycode_domain(self):
        record = make_record(body="Visit https://xn--pple-43d.example/")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("punycode_domain", checks)

    def test_no_links_is_could_not_check(self):
        result = triage_record(make_record(body="No links here."))
        self.assertTrue(any("links" in item
                            for item in result["could_not_check"]))


class TestAttachments(unittest.TestCase):
    def test_exe_attachment_is_strong(self):
        record = make_record(body="See attached.")
        record["attachments"] = [{"filename": "invoice.exe",
                                  "content_type": "application/octet-stream"}]
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("dangerous_attachment"), 3)

    def test_pdf_attachment_is_quiet(self):
        record = make_record(body="Receipt attached.")
        record["attachments"] = [{"filename": "receipt.pdf",
                                  "content_type": "application/pdf"}]
        result = triage_record(record)
        self.assertEqual(result["score"], 0)

    def test_zip_attachment_is_weak_only(self):
        record = make_record(body="Files attached.")
        record["attachments"] = [{"filename": "files.zip",
                                  "content_type": "application/zip"}]
        result = triage_record(record)
        checks = {s["check"]: s["weight"] for s in result["signals"]}
        self.assertEqual(checks.get("archive_attachment"), 1)
        self.assertEqual(result["verdict"], "SAFE")


class TestLanguageChecks(unittest.TestCase):
    def test_credential_harvest_needs_a_link(self):
        with_link = make_record(
            body="Verify your account here: https://evil.example/login")
        without_link = make_record(body="Verify your account soon.")
        self.assertIn("credential_harvest",
                      {s["check"] for s in triage_record(with_link)["signals"]})
        self.assertNotIn(
            "credential_harvest",
            {s["check"] for s in triage_record(without_link)["signals"]})

    def test_payment_redirect_bec_shape(self):
        record = make_record(
            body="Please update bank details before Friday.")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertIn("payment_redirect", checks)

    def test_urgency_alone_stays_safe(self):
        record = make_record(body="This is urgent, please read it soon.")
        result = triage_record(record)
        self.assertEqual(result["verdict"], "SAFE")

    def test_generic_greeting_needs_brand_claim(self):
        record = make_record(body="Dear customer, your order shipped.")
        result = triage_record(record)
        checks = {s["check"] for s in result["signals"]}
        self.assertNotIn("generic_greeting", checks)


class TestFixtures(unittest.TestCase):
    def test_fixture_verdicts(self):
        fixtures = json.loads(
            (ROOT / "config" / "fixtures.json").read_text())
        for fixture in fixtures["fixtures"]:
            path = ROOT / fixture["file"]
            record = pt.parse_email_file(path)
            result = pt.triage(record, pt.load_brands(BRANDS))
            with self.subTest(fixture=fixture["file"]):
                self.assertEqual(result["verdict"],
                                 fixture["expected"])

    def test_fixture_files_exist(self):
        fixtures = json.loads(
            (ROOT / "config" / "fixtures.json").read_text())
        for fixture in fixtures["fixtures"]:
            self.assertTrue((ROOT / fixture["file"]).is_file(),
                            fixture["file"])


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True, text=True, cwd=ROOT)

    def test_cli_human_output(self):
        result = self.run_cli(
            str(ROOT / "samples" / "phishing-credential-harvest.eml"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Verdict: PHISHING", result.stdout)
        self.assertIn("Evidence:", result.stdout)

    def test_cli_json_output(self):
        result = self.run_cli(
            "--json",
            str(ROOT / "samples" / "legitimate-order-confirmation.eml"))
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["verdict"], "SAFE")
        self.assertEqual(data["score"], 0)
        self.assertIn("could_not_check", data)

    def test_cli_missing_file_exits_one(self):
        result = self.run_cli("no-such-file.eml")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no such file", result.stderr)

    def test_cli_writes_nothing_to_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = ROOT / "samples" / "suspicious-lookalike-invoice.eml"
            copy = Path(tmp) / "copy.eml"
            copy.write_bytes(src.read_bytes())
            before = {p.name for p in Path(tmp).iterdir()}
            result = self.run_cli(str(copy))
            after = {p.name for p in Path(tmp).iterdir()}
            self.assertEqual(result.returncode, 0)
            self.assertIn("Verdict: SUSPICIOUS", result.stdout)
            self.assertEqual(before, after)


class TestNoNetworkCode(unittest.TestCase):
    def test_script_contains_no_network_imports(self):
        source = SCRIPT.read_text(encoding="utf-8")
        for banned in ("import urllib", "import socket", "import requests",
                       "import http.client", "from urllib", "urlopen"):
            self.assertNotIn(banned, source,
                             f"network code found: {banned}")

    def test_levenshtein_basics(self):
        self.assertEqual(pt.levenshtein("paypal", "paypa1"), 1)
        self.assertEqual(pt.levenshtein("abc", "abc"), 0)
        self.assertEqual(pt.levenshtein("", "abc"), 3)


if __name__ == "__main__":
    unittest.main()
