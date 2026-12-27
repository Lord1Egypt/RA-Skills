#!/usr/bin/env python3
"""Tests for smb-bookkeeper v0.2.0 (stdlib unittest, no dependencies).

Run:  python3 scripts/bookkeeper.py verify
  or: python3 -m unittest discover -s tests -v

Every test replays a real CLI run in a temp directory and asserts on the
exit code and the printed output — no mocks, no fixtures from the builder's
claims. The adversarial tests (gap_*) replay the exact inputs from the
v0.2.0 adversarial review (review-notes-v2.md): a money tool must survive
a hand-edited ledger, a wrong status string, a mixed-currency ledger,
and an absurdly large amount without losing money or crashing.
"""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import bookkeeper  # noqa: E402


def base_invoice(**over):
    inv = {
        "invoice_number": "T-001",
        "type": "invoice",
        "issue_date": "2026-11-02",
        "due_date": "2026-11-20",
        "status": "sent",
        "business": {"name": "Test Shop — SAMPLE",
                     "address": "1 Test Road", "email": "t@example.com",
                     "phone": "01XXX-XXXXXX"},
        "client": {"name": "Test Client", "address": "2 Client Road"},
        "currency": "BDT",
        "currency_symbol": "৳",
        "items": [{"description": "Ceiling fan fitting",
                   "qty": 3, "unit_price": 1500}],
    }
    inv.update(over)
    return inv


def base_expense(**over):
    row = {"date": "2026-11-03", "category": "Materials",
           "amount": 1200, "note": "test"}
    row.update(over)
    return row


class BookkeeperTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    # -- helpers ---------------------------------------------------------
    def write_json(self, name, data):
        path = self.dir / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def run_cli(self, argv):
        """Run the CLI; return (exit_code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = bookkeeper.main(argv)
        return code, out.getvalue(), err.getvalue()

    def overdue(self, invoices, as_of="2026-11-11", extra=None):
        path = self.write_json("inv.json", invoices)
        argv = ["overdue", "--invoices", str(path), "--as-of", as_of]
        if extra:
            argv += extra
        return self.run_cli(argv)

    def cashflow(self, invoices, expenses, month="2026-11", extra=None):
        inv = self.write_json("inv.json", invoices)
        exp = self.write_json("exp.json", expenses)
        argv = ["cashflow", "--invoices", str(inv), "--expenses", str(exp),
                "--month", month, "--as-of", "2026-11-11"]
        if extra:
            argv += extra
        return self.run_cli(argv)

    # -- gap 1: paid-ness comes from the balance, never the status ------
    def test_gap1_paid_status_with_balance_counts_owed(self):
        inv = base_invoice(amount_paid=1000, status="paid",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        code, out, err = self.overdue([inv])
        self.assertIn("owed to you (বাকি): ৳4,000", out)
        self.assertIn("open invoices: 1", out)
        self.assertIn("status says 'paid' but ৳4,000 is still owed", err)
        self.assertEqual(code, 2)

    def test_gap1_paid_in_full_is_excluded(self):
        inv = base_invoice(amount_paid=4500, status="paid",
                           paid_date="2026-11-04")
        code, out, err = self.overdue([inv])
        self.assertIn("open invoices: 0", out)
        self.assertIn("owed to you (বাকি): 0", out)
        self.assertEqual(code, 0)

    def test_gap1_partial_payment_reported_as_open(self):
        inv = base_invoice(amount_paid=1000, status="sent",
                           paid_date="2026-11-05",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        code, out, err = self.overdue([inv])
        self.assertIn("বাকি ৳4,000", out)
        self.assertEqual(code, 0)

    # -- gap 2: multi-currency ledgers never merge totals --------------
    def test_gap2_mixed_currency_overdue(self):
        a = base_invoice(invoice_number="A-1",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 5000}])
        b = base_invoice(invoice_number="B-1", currency="USD",
                         currency_symbol="$",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 100}])
        code, out, err = self.overdue([a, b])
        self.assertIn("৳5,000 + $100", out)
        self.assertNotIn("5,100", out)
        self.assertIn("per currency", out)
        code, out, err = self.overdue([a, b], extra=["--json"])
        data = json.loads(out)
        self.assertIsNone(data["open_total"])
        self.assertEqual(data["open_total_by_currency"], {"BDT": 5000.0,
                                                         "USD": 100.0})
        self.assertEqual(code, 0)

    def test_gap2_mixed_currency_cashflow(self):
        a = base_invoice(invoice_number="A-1", issue_date="2026-11-02",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 5000}])
        b = base_invoice(invoice_number="B-1", currency="USD",
                         currency_symbol="$", issue_date="2026-11-03",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 100}])
        code, out, err = self.cashflow([a, b], [])
        self.assertIn("৳5,000 + $100", out)
        self.assertIn("cannot be computed across currencies", out)
        self.assertEqual(code, 0)

    # -- gap 3: the three crash vectors ---------------------------------
    def test_gap3a_nondict_invoice_row(self):
        code, out, err = self.overdue(["oops", base_invoice()])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertIn("row 1 is not an object", err)
        self.assertIn("open invoices: 1", out)

    def test_gap3b_nondict_expense_row(self):
        path = self.write_json("exp.json", ["oops", base_expense()])
        code, out, err = self.run_cli(["expense", "list", "--ledger", str(path)])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertIn("row 1 is not an object", err)
        self.assertIn("total: 1,200", out)

    def test_gap3c_huge_amount_invoice(self):
        inv = base_invoice(items=[{"description": "Job", "qty": 1,
                                   "unit_price": 1e30}])
        path = self.write_json("inv.json", inv)
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(self.dir / "x.html")])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_gap3c_huge_amount_expense_list(self):
        path = self.write_json("exp.json", [base_expense(amount=1e30)])
        code, out, err = self.run_cli(["expense", "list", "--ledger", str(path)])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_gap3c_huge_amount_expense_add(self):
        path = self.write_json("exp.json", [base_expense(amount=1e30)])
        code, out, err = self.run_cli(["expense", "add", "--ledger", str(path),
                                   "--date", "2026-11-11", "--category",
                                   "Materials", "--amount", "50"])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    # -- gap 4: final-notice deadline never in the past -----------------
    def test_gap4_final_deadline_never_past(self):
        inv = base_invoice(invoice_number="OLD-1", issue_date="2026-09-28",
                           due_date="2026-10-01",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        code, out, err = self.overdue([inv], extra=["--json"])
        data = json.loads(out)
        body = data["invoices"][0]["reminder_body"]
        # 41 days overdue: due+37 = 2026-11-07 is in the past, so the
        # deadline must be as-of + 7 = 2026-11-18.
        self.assertIn("2026-11-18", body)
        self.assertNotIn("2026-11-07", body)
        self.assertEqual(data["invoices"][0]["stage"], "final")

    # -- gap 5: invalid rows never silently vanish ----------------------
    def test_gap5_invalid_row_skipped_loud_overdue(self):
        bad = base_invoice(invoice_number="BAD-1", due_date="not-a-date",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        good = base_invoice(invoice_number="OK-1",
                            items=[{"description": "Job", "qty": 1,
                                    "unit_price": 1000}])
        code, out, err = self.overdue([bad, good])
        self.assertIn("owed to you (বাকি): ৳1,000", out)
        self.assertIn("skipped 1 ledger row", err)
        self.assertIn("BAD-1", err)
        self.assertIn("1 ledger row(s) skipped", out)
        self.assertEqual(code, 2)

    def test_gap5_cashflow_warns_on_skipped_row(self):
        bad = base_invoice(invoice_number="BAD-1", due_date="not-a-date",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        code, out, err = self.cashflow([bad], [])
        self.assertIn("skipped 1 ledger row", err)
        self.assertEqual(code, 2)

    # -- gap 6: half-up rounding; quantities are not money --------------
    def test_gap6_half_up_rounding(self):
        inv = base_invoice(items=[{"description": "Job", "qty": 1,
                                   "unit_price": 2.345}])
        comp = bookkeeper.compute_invoice(inv)
        self.assertEqual(comp["total"], bookkeeper.Decimal("2.35"))
        self.assertEqual(bookkeeper.to_money(4500.005, "x"),
                         bookkeeper.Decimal("4500.01"))

    def test_gap6_quantity_not_rounded(self):
        inv = base_invoice(items=[{"description": "Bulk", "qty": 1.005,
                                   "unit_price": 100}])
        comp = bookkeeper.compute_invoice(inv)
        self.assertEqual(comp["lines"][0]["qty"],
                         bookkeeper.Decimal("1.005"))
        self.assertEqual(comp["total"], bookkeeper.Decimal("100.50"))

    # -- gap 7: tax is per line ------------------------------------------
    def test_gap7_per_line_tax(self):
        inv = base_invoice(items=[{"description": "Small part",
                                   "qty": 1, "unit_price": 0.35}] * 3,
                           tax={"name": "VAT", "rate_percent": 15})
        comp = bookkeeper.compute_invoice(inv)
        # 0.35 × 15% = 0.0525 → 0.05 per line; 3 lines = 0.15.
        # Aggregate tax on 1.05 would give 0.16 — that is the bug.
        self.assertEqual(comp["tax"], bookkeeper.Decimal("0.15"))
        self.assertEqual(comp["total"], bookkeeper.Decimal("1.20"))

    def test_gap7_per_line_discount_and_tax(self):
        inv = base_invoice(items=[{"description": "A", "qty": 1,
                                   "unit_price": 1000},
                                  {"description": "B", "qty": 1,
                                   "unit_price": 1000}],
                           discount_percent=10,
                           tax={"name": "VAT", "rate_percent": 15})
        comp = bookkeeper.compute_invoice(inv)
        self.assertEqual(comp["discount"], bookkeeper.Decimal("200"))
        self.assertEqual(comp["tax"], bookkeeper.Decimal("270"))
        self.assertEqual(comp["total"], bookkeeper.Decimal("2070"))

    # -- gap 8: demo receipt shows the money ----------------------------
    def test_gap8_demo_receipt_shows_amounts(self):
        outdir = self.dir / "demo"
        code, out, err = self.run_cli(["demo", "--outdir", str(outdir)])
        self.assertEqual(code, 0)
        receipt = (outdir / "receipt-en.html").read_text(encoding="utf-8")
        self.assertIn("Payment received: 2026-11-05", receipt)
        self.assertIn("৳4,500", receipt)
        self.assertIn("৳675", receipt)
        self.assertIn("Amount paid", receipt)
        self.assertIn("Balance due", receipt)

    def test_gap8_receipt_zero_refused(self):
        path = self.write_json("inv.json", base_invoice())
        code, out, err = self.run_cli(["receipt", "--input", str(path),
                                   "--out", str(self.dir / "r.html"),
                                   "--paid-date", "2026-11-05",
                                   "--amount-paid", "0"])
        self.assertEqual(code, 2)
        self.assertIn("greater than 0", err)

    # -- gap 9: drafts are not "invoiced" --------------------------------
    def test_gap9_draft_excluded_from_invoiced(self):
        sent = base_invoice(invoice_number="S-1", issue_date="2026-11-02",
                            items=[{"description": "Job", "qty": 1,
                                    "unit_price": 5400}])
        draft = base_invoice(invoice_number="D-1", status="draft",
                             issue_date="2026-11-08",
                             items=[{"description": "Job", "qty": 1,
                                     "unit_price": 7300}])
        code, out, err = self.cashflow([sent, draft], [])
        self.assertIn("invoiced this month:   ৳5,400", out)
        self.assertIn("drafts not yet sent:   ৳7,300", out)
        self.assertIn("owed to you (বাকি):    ৳5,400", out)
        self.assertEqual(code, 0)

    # -- gap 10: paid money with no paid_date is visible ------------------
    def test_gap10_paid_no_paid_date_warns(self):
        inv = base_invoice(amount_paid=5000, status="paid",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 5000}])
        code, out, err = self.cashflow([inv], [])
        self.assertIn("no paid_date", err)
        self.assertIn("money in (paid):       ৳0", out)
        self.assertEqual(code, 2)

    # -- gap 11: --month is a validated YYYY-MM ---------------------------
    def test_gap11_bad_month_rejected(self):
        exp = self.write_json("exp.json", [base_expense()])
        code, out, err = self.run_cli(["expense", "list", "--ledger", str(exp),
                                   "--month", "2026-1"])
        self.assertEqual(code, 2)
        self.assertIn("YYYY-MM", err)
        inv = self.write_json("inv.json", [base_invoice()])
        code, out, err = self.run_cli(["cashflow", "--invoices", str(inv),
                                   "--expenses", str(exp),
                                   "--month", "2026-1",
                                   "--as-of", "2026-11-11"])
        self.assertEqual(code, 2)

    # -- gap 12: drafts state the real day count --------------------------
    def test_gap12_real_day_counts(self):
        inv8 = base_invoice(invoice_number="D8", issue_date="2026-10-01",
                            due_date="2026-11-03",
                            items=[{"description": "Job", "qty": 1,
                                    "unit_price": 100}])
        inv16 = base_invoice(invoice_number="D16", issue_date="2026-10-01",
                             due_date="2026-10-26",
                             items=[{"description": "Job", "qty": 1,
                                     "unit_price": 100}])
        code, out, err = self.overdue([inv8, inv16])
        self.assertIn("Subject: Invoice #D8 for ৳100 — 8 days overdue", out)
        self.assertIn("Subject: Invoice #D16 for ৳100 — 16 days overdue",
                      out)
        # The wrong-count sentences must be gone (the "[Stage 4 — 7 days
        # overdue]" label is the stage name, not a day count, so it stays).
        self.assertNotIn("is now 7 days overdue", out)
        self.assertNotIn("is now 14 days overdue", out)
        code, out, err = self.overdue([inv8], extra=["--lang", "bn", "--json"])
        data = json.loads(out)
        self.assertIn("৮ দিন পেরিয়ে গেছে",
                      data["invoices"][0]["reminder_subject"])

    # -- gap 13: Bengali wording ------------------------------------------
    def test_gap13_bengali_subjects_mean_overdue(self):
        inv = base_invoice(invoice_number="B-1", due_date="2026-11-03",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 100}])
        code, out, err = self.overdue([inv], extra=["--lang", "bn", "--json"])
        data = json.loads(out)
        subject = data["invoices"][0]["reminder_subject"]
        body = data["invoices"][0]["reminder_body"]
        self.assertIn("দিন পেরিয়ে গেছে", subject)
        self.assertNotIn("দিন বাকি", subject)
        self.assertNotIn("দিন বাকি", body)

    def test_gap13_bengali_invoice_disclaimer_and_digits(self):
        path = self.write_json("inv.json", base_invoice())
        out_path = self.dir / "bn.html"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(out_path), "--lang", "bn"])
        self.assertEqual(code, 0)
        html = out_path.read_text(encoding="utf-8")
        # Disclaimer in Bengali, not English-only.
        self.assertIn("আইনি, কর বা আর্থিক পরামর্শ নয়", html)
        self.assertIn("উপমোট", html)
        self.assertNotIn("মোট (উপ-মোট)", html)
        # Dates in Bengali digits.
        self.assertIn("২০২৬-১১-০২", html)
        self.assertIn("২০২৬-১১-২০", html)

    # -- gap 14: quantities print without trailing zeros -------------------
    def test_gap14_quantity_prints_plainly(self):
        path = self.write_json("inv.json", base_invoice())
        out_path = self.dir / "inv.html"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(out_path)])
        html = out_path.read_text(encoding="utf-8")
        self.assertIn("<td class='num'>3</td>", html)
        self.assertNotIn("3.00", html)
        md_path = self.dir / "inv.md"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(md_path), "--format", "md"])
        md = md_path.read_text(encoding="utf-8")
        self.assertIn("| Ceiling fan fitting | 3 |", md)

    # -- gap 15: duplicate invoice numbers ---------------------------------
    def test_gap15_duplicate_numbers_warn_and_exit2(self):
        a = base_invoice(invoice_number="DUP-1",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 5000}])
        b = base_invoice(invoice_number="DUP-1", due_date="2026-11-25",
                         items=[{"description": "Job", "qty": 1,
                                 "unit_price": 7000}])
        code, out, err = self.overdue([a, b])
        self.assertIn("duplicate invoice number(s) DUP-1", err)
        self.assertEqual(code, 2)

    # -- gap 16: date sanity ------------------------------------------------
    def test_gap16_due_before_issue_rejected(self):
        inv = base_invoice(issue_date="2026-11-20", due_date="2026-11-01")
        path = self.write_json("inv.json", inv)
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(self.dir / "x.html")])
        self.assertEqual(code, 2)
        self.assertIn("due_date: must be on or after issue_date", err)

    def test_gap16_paid_before_issue_rejected(self):
        path = self.write_json("inv.json", base_invoice())
        code, out, err = self.run_cli(["receipt", "--input", str(path),
                                   "--out", str(self.dir / "r.html"),
                                   "--paid-date", "2026-01-01",
                                   "--amount-paid", "100"])
        self.assertEqual(code, 2)
        self.assertIn("on or after the invoice issue_date", err)

    def test_gap16_overpayment_warns_on_invoice(self):
        inv = base_invoice(amount_paid=5000,
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 4500}])
        path = self.write_json("inv.json", inv)
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(self.dir / "x.html")])
        self.assertEqual(code, 0)
        self.assertIn("exceeds the total by ৳500", err)

    # -- gap 17: config fields live; tax_id / po_number --------------------
    def test_gap17_config_terms_and_tax_id(self):
        inv = base_invoice(tax_id="0000000000000", po_number="PO-2026-118")
        path = self.write_json("inv.json", inv)
        config = self.write_json("cfg.json", {
            "currency": "BDT", "currency_symbol": "৳",
            "default_terms": "Net 30", "numbering_prefix": "INV",
            "payment_methods": ["bKash"], "tax_label": "VAT",
            "tax_rate_percent": None})
        out_path = self.dir / "inv.html"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(out_path),
                                   "--config", str(config)])
        self.assertEqual(code, 0)
        html = out_path.read_text(encoding="utf-8")
        self.assertIn("Tax ID (BIN): 0000000000000", html)
        self.assertIn("PO number: <strong>PO-2026-118</strong>", html)
        self.assertIn("<strong>Terms:</strong> Net 30", html)

    def test_gap17_numbering_prefix_warning(self):
        inv = base_invoice(invoice_number="QT-2026-1")
        path = self.write_json("inv.json", inv)
        config = self.write_json("cfg.json", {"numbering_prefix": "INV"})
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(self.dir / "x.html"),
                                   "--config", str(config)])
        self.assertEqual(code, 0)
        self.assertIn("does not start with the config numbering prefix",
                      err)

    # -- gap 19: quotes never show paid / balance ---------------------------
    def test_gap19_quote_hides_paid_balance(self):
        quote = base_invoice(type="quote", invoice_number="Q-2026-020",
                             valid_until="2026-11-30", due_date=None,
                             discount_percent=10,
                             items=[{"description": "Job", "qty": 1,
                                     "unit_price": 12000}])
        path = self.write_json("q.json", quote)
        html_path = self.dir / "q.html"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(html_path)])
        self.assertEqual(code, 0)
        html = html_path.read_text(encoding="utf-8")
        self.assertIn("<h1>Quotation</h1>", html)
        self.assertIn("Quote number: <strong>Q-2026-020</strong>", html)
        self.assertNotIn("Invoice number", html)
        self.assertNotIn("Amount paid", html)
        self.assertNotIn("Balance due", html)
        md_path = self.dir / "q.md"
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(md_path), "--format", "md"])
        md = md_path.read_text(encoding="utf-8")
        self.assertNotIn("Amount paid", md)
        self.assertNotIn("Balance due", md)

    # -- gap 20: minus sign, stale next touch, derived status ---------------
    def test_gap20_minus_before_symbol(self):
        self.assertEqual(bookkeeper.fmt_money(
            bookkeeper.Decimal("-4100"), "৳"), "−৳4,100")
        self.assertEqual(bookkeeper.fmt_money(
            bookkeeper.Decimal("-4100.50"), "৳"), "−৳4,100.50")
        self.assertEqual(bookkeeper.fmt_money(
            bookkeeper.Decimal("4100"), "৳"), "৳4,100")

    def test_gap20_stale_next_touch_label(self):
        inv = base_invoice(invoice_number="N-1", due_date="2026-11-13",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 100}])
        code, out, err = self.overdue([inv])
        self.assertIn("next touch: send now (was due 2026-11-10)", out)

    def test_gap20_derived_status_in_json(self):
        inv = base_invoice(issue_date="2026-10-01", due_date="2026-10-07",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 100}])
        code, out, err = self.overdue([inv], extra=["--json"])
        data = json.loads(out)
        self.assertEqual(data["invoices"][0]["status"], "overdue")
        self.assertEqual(data["invoices"][0]["next_touch_overdue"], False)

    def test_gap20_singular_day(self):
        inv = base_invoice(due_date="2026-11-10",
                           items=[{"description": "Job", "qty": 1,
                                   "unit_price": 100}])
        code, out, err = self.overdue([inv])
        self.assertIn("(1 day overdue)", out)
        self.assertNotIn("(1 days overdue)", out)

    # -- happy-path regressions ----------------------------------------------
    def test_happy_zero_item_invoice(self):
        inv = base_invoice(items=[])
        path = self.write_json("inv.json", inv)
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                       "--out", str(self.dir / "z.html")])
        self.assertEqual(code, 0)
        self.assertIn("total ৳0", out)
        self.assertIn("warning: no line items — total is 0", out)

    def test_happy_invoice_en_totals(self):
        path = self.write_json("inv.json", base_invoice(
            tax={"name": "VAT", "rate_percent": 15}))
        code, out, err = self.run_cli(["invoice", "--input", str(path),
                                   "--out", str(self.dir / "x.html")])
        self.assertEqual(code, 0)
        self.assertIn("subtotal ৳4,500", out)
        self.assertIn("VAT (15.00%): ৳675", out)
        self.assertIn("total ৳5,175", out)

    def test_happy_tax_inclusive(self):
        inv = base_invoice(items=[{"description": "Job", "qty": 1,
                                   "unit_price": 1150}],
                           tax={"name": "VAT", "rate_percent": 15,
                                "inclusive": True})
        comp = bookkeeper.compute_invoice(inv)
        self.assertEqual(comp["tax"], bookkeeper.Decimal("150"))
        self.assertEqual(comp["total"], bookkeeper.Decimal("1150"))

    def test_happy_quote_discount(self):
        quote = base_invoice(type="quote", invoice_number="Q-2026-020",
                             valid_until="2026-11-30", due_date=None,
                             discount_percent=10,
                             items=[{"description": "Job", "qty": 1,
                                     "unit_price": 12000}])
        comp = bookkeeper.compute_invoice(quote)
        self.assertEqual(comp["total"], bookkeeper.Decimal("10800"))

    def test_happy_empty_ledgers(self):
        code, out, err = self.overdue([])
        self.assertEqual(code, 0)
        self.assertIn("open invoices: 0", out)
        code, out, err = self.cashflow([], [])
        self.assertEqual(code, 0)
        # No invoices at all, so no currency is known: bare 0, not ৳0.
        self.assertIn("net cash this month:   0", out)

    def test_happy_overdue_boundaries(self):
        def one(due):
            return base_invoice(invoice_number=f"B-{due}",
                                issue_date="2026-10-01", due_date=due,
                                items=[{"description": "Job", "qty": 1,
                                        "unit_price": 100}])
        code, out, err = self.overdue(
            [one("2026-11-10"), one("2026-11-11"), one("2026-11-12"),
             one("2026-11-04"), one("2026-10-12")], extra=["--json"])
        data = json.loads(out)
        stages = {row["number"]: row["stage"] for row in data["invoices"]}
        self.assertEqual(stages["B-2026-11-10"], "nudge")
        self.assertEqual(stages["B-2026-11-11"], "due-today")
        self.assertEqual(stages["B-2026-11-12"], "pre-due")
        self.assertEqual(stages["B-2026-11-04"], "7-day")
        self.assertEqual(stages["B-2026-10-12"], "final")
        self.assertEqual(code, 0)

    def test_happy_expense_list_and_export(self):
        path = self.write_json("exp.json", [base_expense(),
                                            base_expense(date="2026-10-02",
                                                         amount=800)])
        code, out, err = self.run_cli(["expense", "list", "--ledger", str(path)])
        self.assertEqual(code, 0)
        self.assertIn("total: 2,000", out)
        csv_path = self.dir / "exp.csv"
        code, out, err = self.run_cli(["expense", "export", "--ledger", str(path),
                                   "--out", str(csv_path)])
        self.assertEqual(code, 0)
        self.assertEqual(len(csv_path.read_text().strip().splitlines()), 3)

    def test_happy_no_network_no_credentials(self):
        import re
        src = (Path(__file__).resolve().parent.parent
               / "scripts" / "bookkeeper.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(
            r"urllib|requests|socket|http\.client|subprocess|os\.system"
            r"|eval\(|exec\(", src))
        self.assertIsNone(re.search(
            r"api[_-]?key|password|secret|token|credential", src, re.I))
        # No hard-coded tax rate literal in the script.
        self.assertNotIn(": 15", src)


if __name__ == "__main__":
    unittest.main()
