import struct, unittest
from _helpers import FakeResolver, listed_selftest, expected, NOW
import dns_check as dc


def good_domain(table, d="getbrandalpha.com"):
    table.update({
        (d, "MX"): (0, [("MX", (1, "smtp.google.com"))]),
        (d, "TXT"): (0, [("TXT", "v=spf1 include:_spf.google.com ~all")]),
        ("_spf.google.com", "TXT"): (0, [("TXT", "v=spf1 include:_netblocks.google.com ~all")]),
        ("_netblocks.google.com", "TXT"): (0, [("TXT", "v=spf1 ip4:35.190.247.0/24 ~all")]),
        ("_dmarc." + d, "TXT"): (0, [("TXT", "v=DMARC1; p=quarantine; rua=mailto:dmarc@" + d)]),
        ("google._domainkey." + d, "TXT"): (0, [("TXT", "v=DKIM1; k=rsa; p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQC")]),
    })
    return table


class WireFormat(unittest.TestCase):
    def test_query_encodes_name_and_type(self):
        q = dc.build_query("example.com", "TXT", qid=0x1234)
        self.assertEqual(q[:2], b"\x12\x34")
        self.assertIn(b"\x07example\x03com\x00", q)
        self.assertEqual(q[-4:], struct.pack(">HH", 16, 1))

    def test_parse_a_and_txt_with_compression(self):
        q = dc.build_query("x.test", "A", qid=7)
        header = struct.pack(">HHHHHH", 7, 0x8180, 1, 2, 0, 0)
        body = q[12:]
        a = b"\xc0\x0c" + struct.pack(">HHIH", 1, 1, 60, 4) + bytes([127, 0, 1, 2])
        txt = b"\xc0\x0c" + struct.pack(">HHIH", 16, 1, 60, 8) + b"\x03abc\x03def"
        qid, flags, rcode, answers = dc.parse_response(header + body + a + txt)
        self.assertEqual((qid, rcode), (7, 0))
        self.assertEqual(answers, [("A", "127.0.1.2"), ("TXT", "abcdef")])


class Blocklists(unittest.TestCase):
    def test_self_test_ok_when_test_entries_list(self):
        r = FakeResolver(listed_selftest())
        self.assertEqual(dc.self_test(r), {"DBL": None, "SURBL": None, "URIBL": None})

    def test_public_resolver_refusal_is_error_not_listing(self):
        table = {("dbltest.com.dbl.spamhaus.org", "A"): (0, [("A", "127.255.255.254")]),
                 ("test.surbl.org.multi.surbl.org", "A"): (0, [("A", "127.0.0.1")]),
                 ("test.uribl.com.multi.uribl.com", "A"): (0, [("A", "127.0.0.1")])}
        r = FakeResolver(good_domain(table))
        usable = dc.self_test(r)
        self.assertTrue(all(usable.values()))
        self.assertIn("192.0.2.53", usable["DBL"])
        row = dc.check_domain(r, "getbrandalpha.com", ["google"], usable, now=NOW)
        self.assertEqual(row["blocklists"], [])
        self.assertEqual(len([e for e in row["errors"] if "refused" in e or "blocked" in e]), 3)

    def test_refused_codes_per_list(self):
        for code in ("127.255.255.252", "127.255.255.254", "127.255.255.255"):
            state, _ = dc.classify_list_answer(dc.BLOCKLISTS[0], 0, [("A", code)])
            self.assertEqual(state, "refused", code)
        self.assertEqual(dc.classify_list_answer(dc.BLOCKLISTS[2], 0, [("A", "127.0.0.1")])[0], "refused")
        self.assertEqual(dc.classify_list_answer(dc.BLOCKLISTS[2], 0, [("A", "127.0.0.2")])[0], "listed")
        self.assertEqual(dc.classify_list_answer(dc.BLOCKLISTS[0], 3, [])[0], "clear")
        self.assertEqual(dc.classify_list_answer(dc.BLOCKLISTS[0], -1, [])[0], "error")

    def test_listed_domain(self):
        table = listed_selftest()
        table[("brandalphahq.com.dbl.spamhaus.org", "A")] = (0, [("A", "127.0.1.2")])
        table[("brandalphahq.com.multi.surbl.org", "A")] = (0, [("A", "127.0.0.8")])
        r = FakeResolver(good_domain(table, "brandalphahq.com"))
        row = dc.check_domain(r, "brandalphahq.com", ["google"], dc.self_test(r), now=NOW)
        self.assertEqual(row["blocklists"], ["DBL", "SURBL"])


class Records(unittest.TestCase):
    def test_full_row_matches_expected(self):
        r = FakeResolver(good_domain(listed_selftest()))
        row = dc.check_domain(r, "GetBrandAlpha.com.", ["google", "s1"], dc.self_test(r), now=NOW)
        self.assertEqual(row, expected("dns_check_good_domain.json"))

    def test_spf_lookup_count_and_multiple_records(self):
        table = {("a.test", "TXT"): (0, [("TXT", "v=spf1 include:b.test mx a ~all")]),
                 ("b.test", "TXT"): (0, [("TXT", "v=spf1 include:c.test ~all")]),
                 ("c.test", "TXT"): (0, [("TXT", "v=spf1 ip4:1.2.3.4 -all")]),
                 ("two.test", "TXT"): (0, [("TXT", "v=spf1 -all"), ("TXT", "v=spf1 ~all")])}
        r = FakeResolver(table)
        spf = dc.check_spf(r, "a.test")
        self.assertTrue(spf["ok"])
        self.assertEqual(spf["lookups"], 4)
        two = dc.check_spf(r, "two.test")
        self.assertFalse(two["ok"])
        self.assertIn("2 SPF records", two["error"])

    def test_spf_over_ten_lookups(self):
        incs = " ".join("include:i%d.test" % i for i in range(11))
        table = {("big.test", "TXT"): (0, [("TXT", "v=spf1 %s ~all" % incs)])}
        for i in range(11):
            table[("i%d.test" % i, "TXT")] = (0, [("TXT", "v=spf1 ip4:10.0.0.%d ~all" % i)])
        spf = dc.check_spf(FakeResolver(table), "big.test")
        self.assertFalse(spf["ok"])
        self.assertEqual(spf["lookups"], 11)

    def test_dmarc_parsing(self):
        tags = dc.parse_dmarc("v=DMARC1; p=none; rua=mailto:r@x.test; pct=50")
        self.assertEqual((tags["p"], tags["rua"], tags["pct"]), ("none", "mailto:r@x.test", "50"))
        r = FakeResolver({("_dmarc.x.test", "TXT"): (0, [("TXT", "v=DMARC1; p=none")])})
        d = dc.check_dmarc(r, "x.test")
        self.assertTrue(d["ok"])
        self.assertIn("No rua", d["hint"])
        self.assertFalse(dc.check_dmarc(FakeResolver({}), "y.test")["ok"])

    def test_missing_everything_reports_errors_not_clean(self):
        r = FakeResolver(listed_selftest())
        row = dc.check_domain(r, "nothing.test", ["google"], dc.self_test(r), now=NOW)
        self.assertEqual(row["blocklists"], [])
        self.assertEqual(len(row["errors"]), 4)
        self.assertFalse(any(row["dns"][k]["ok"] for k in ("mx", "spf", "dkim", "dmarc")))

    def test_empty_dkim_key_is_revoked(self):
        r = FakeResolver({("s1._domainkey.x.test", "TXT"): (0, [("TXT", "v=DKIM1; p=")])})
        out = dc.check_dkim(r, "x.test", ["s1"])
        self.assertFalse(out["ok"])
        self.assertIn("revoked", out["warnings"][0])


class Parallel(unittest.TestCase):
    def test_parallel_rows_keep_input_order(self):
        import random, time

        class SlowResolver(FakeResolver):
            def query(self, name, qtype):
                time.sleep(random.uniform(0, 0.01))
                return FakeResolver.query(self, name, qtype)

        names = ["d%02d.test" % i for i in range(12)]
        table = listed_selftest()
        for n in names:
            good_domain(table, n)
        r = SlowResolver(table)
        usable = dc.self_test(r)
        serial = dc.check_all(r, names, ["google"], usable, workers=1)
        parallel = dc.check_all(r, names, ["google"], usable, workers=6)
        self.assertEqual([row["domain"] for row in parallel], names)
        strip = lambda rows: [{k: v for k, v in row.items() if k != "checked_at"} for row in rows]
        self.assertEqual(strip(parallel), strip(serial))

    def test_workers_below_one_is_usage_error(self):
        with self.assertRaises(SystemExit) as cm:
            dc.main(["--workers", "0", "x.test"])
        self.assertEqual(cm.exception.code, 2)


class Cli(unittest.TestCase):
    def test_no_domains_is_usage_error(self):
        with self.assertRaises(SystemExit) as cm:
            dc.main([])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
