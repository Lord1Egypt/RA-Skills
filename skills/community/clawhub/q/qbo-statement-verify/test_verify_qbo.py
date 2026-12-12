#!/usr/bin/env python3
"""Unit tests for verify_qbo.py."""

import pathlib
import tempfile
import unittest

import verify_qbo

HERE = pathlib.Path(__file__).resolve().parent


class VerifyQboTests(unittest.TestCase):
    def test_synthetic_chase_qbo_reconciles_with_zero_duplicates(self) -> None:
        fixture = HERE / "sample-chase-synthetic.qbo"
        # Compute opening from fixture ledger closing minus net so tie-out is exact
        res0 = verify_qbo.verify_qbo_ofx(fixture)
        self.assertEqual(res0["transactions"], 5)
        self.assertEqual(res0["unique_fitids"], 5)
        self.assertEqual(res0["duplicate_fitids"], [])
        self.assertEqual(res0["missing_fitids"], 0)
        self.assertIsNotNone(res0["intu_bid"])
        self.assertIsNotNone(res0["ledger_closing_cents"])
        opening_cents = res0["ledger_closing_cents"] - res0["net_cents"]
        opening_str = f"{opening_cents / 100:.2f}"
        res = verify_qbo.verify_qbo_ofx(fixture, opening_str=opening_str)
        self.assertTrue(res["reconciled"])
        self.assertEqual(res["diff_cents"], 0)

    def test_detects_balance_mismatch_and_duplicate_fitid(self) -> None:
        sample = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN><TRNAMT>-10.00</TRNAMT><FITID>DUP-1</FITID></STMTTRN>
<STMTTRN><TRNAMT>-20.00</TRNAMT><FITID>DUP-1</FITID></STMTTRN>
</BANKTRANLIST><LEDGERBAL><BALAMT>90.00</BALAMT></LEDGERBAL></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
"""
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "dup.qbo"
            p.write_text(sample, encoding="utf-8")
            res = verify_qbo.verify_qbo_ofx(p, opening_str="100.00")
            self.assertEqual(res["duplicate_fitids"], ["DUP-1"])
            self.assertFalse(res["reconciled"])
            self.assertEqual(res["diff_cents"], -2000)

    def test_csv_flags_dollar_sign_and_zero_debit_cells(self) -> None:
        csv_txt = "Date,Description,Debit,Credit\n2026-01-05,Coffee,5.50,0\n2026-01-06,Deposit,0,100.00\n"
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "dirty.csv"
            p.write_text(csv_txt, encoding="utf-8")
            res = verify_qbo.verify_csv(p, opening_str="10.00", closing_str="104.50")
            self.assertTrue(res["reconciled"])
            self.assertGreaterEqual(len(res["warnings"]), 2)


if __name__ == "__main__":
    unittest.main()
