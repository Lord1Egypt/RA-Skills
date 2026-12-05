import json, os, unittest
from _helpers import SKILL, NOW, expected
import _base, instantly, smartlead, apollo, lemlist

TOOLS = {"instantly": instantly, "smartlead": smartlead, "apollo": apollo, "lemlist": lemlist}
with open(os.path.join(SKILL, "connectors", "schema.json")) as fh:
    SCHEMA = json.load(fh)


def check_schema(tc, row):
    props = SCHEMA["properties"]
    tc.assertEqual(set(row) - set(props), set(), "fields outside the schema")
    for req in SCHEMA["required"]:
        tc.assertIn(req, row)
    for tag in SCHEMA["x-tag-fields-forbidden"]:
        tc.assertNotIn(tag, row)
    tc.assertIsInstance(row["blocklists"], list)
    tc.assertIsInstance(row["errors"], list)


class Connectors(unittest.TestCase):
    def test_fixture_rows_match_expected(self):
        exp = expected("connector_rows.json")
        for name, mod in TOOLS.items():
            rows = mod.to_rows(_base.load_fixture(name), now=NOW)
            self.assertEqual(rows, exp[name], name)

    def test_rows_follow_schema_and_carry_no_tags(self):
        for name, mod in TOOLS.items():
            for row in _base.check_no_tags(mod.to_rows(_base.load_fixture(name), now=NOW)):
                check_schema(self, row)

    def test_check_no_tags_rejects_tag_fields(self):
        with self.assertRaises(ValueError):
            _base.check_no_tags([{"domain": "x.test", "status": "active"}])

    def test_missing_key_stops_before_any_call(self):
        for mod in TOOLS.values():
            with self.assertRaises(SystemExit):
                mod.fetch({})

    def test_dns_check_row_follows_schema(self):
        check_schema(self, expected("dns_check_good_domain.json"))


if __name__ == "__main__":
    unittest.main()
