import csv, os, unittest
from _helpers import SKILL

PURPOSES = {"cold_outbound", "warmup_only", "newsletter", "brand_redirect"}
STATUSES = {"active", "resting", "set_aside", "retired"}


class SampleData(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(SKILL, "sample-data", "domains.csv"), newline="") as fh:
            self.rows = list(csv.DictReader(fh))
        with open(os.path.join(SKILL, "sample-data", "brands.csv"), newline="") as fh:
            self.brands = {r["brand"] for r in csv.DictReader(fh)}

    def test_counts_and_values(self):
        self.assertEqual(len(self.rows), 20)
        self.assertEqual(len({r["domain"] for r in self.rows}), 20)
        for r in self.rows:
            self.assertIn(r["purpose"], PURPOSES, r["domain"])
            self.assertIn(r["status"], STATUSES, r["domain"])
            self.assertIn(r["brand"], self.brands, r["domain"])
            self.assertEqual(r["client"], "")

    def test_resting_rows_have_an_end_date(self):
        for r in self.rows:
            if r["status"] == "resting":
                self.assertTrue(r["rest_until"], r["domain"])

    def test_dns_check_reads_the_csv(self):
        import dns_check
        doms = dns_check.domains_from_csv(os.path.join(SKILL, "sample-data", "domains.csv"))
        self.assertEqual(len(doms), 20)
        self.assertEqual(doms[0], "getbrandalpha.com")


if __name__ == "__main__":
    unittest.main()
