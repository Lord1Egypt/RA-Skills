# Copyright 2027 Neomorphic LLC
# SPDX-License-Identifier: MIT-0
"""Run the public command as a separate process. Only synthetic inputs."""
import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_cart.py"


def custom(value, quantity=1):
    return {"variant_id": 53199243, "quantity": quantity,
            "properties": {"Initials": value, "_style": "DO_NOT_ECHO"}}


class Receipts(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.intent = {"field": "Initials", "expected": [custom("A "), custom("a", 2)]}
        self.cart = {"item_count": 3, "items": [custom("a", 2), custom("A ")]}

    def invoke(self, code, *paths):
        proc = subprocess.run([sys.executable, str(SCRIPT), *paths], cwd=self.path,
                              capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, code, proc.stdout)
        self.assertEqual(proc.stderr, b"")
        for marker in (b"DO_NOT_ECHO", b"_style", b"Initials", b"Engraving", b"LYN", b"007"):
            self.assertNotIn(marker, proc.stdout)
        receipt = json.loads(proc.stdout)
        self.assertEqual(receipt["result"], ["MATCH", "MISMATCH", "INVALID"][code])
        return receipt

    def trial(self, code, *, intent=None, cart=None):
        files = [self.path / name for name in ("DO_NOT_ECHO.json", "actual.json")]
        for path, doc in zip(files, [self.intent if intent is None else intent,
                                     self.cart if cart is None else cart]):
            path.write_bytes(doc if isinstance(doc, bytes) else json.dumps(doc).encode())
        return self.invoke(code, *files)

    def example(self, name, outcome, code, folder="journals"):
        directory = ROOT / "assets" / folder
        return self.invoke(code, directory / (name + ".json"), directory / (outcome + ".json"))

    def test_shareable_receipt(self):
        journal = ROOT / "assets" / "journals"
        for cart, code, phrase in [("copied", 1, "MISMATCH 明细不符"), ("right", 0, "MATCH 明细相符"),
                                   ("DO_NOT_ECHO", 2, "INVALID 输入无效")]:
            proc = subprocess.run([sys.executable, str(SCRIPT), "--receipt", journal / "one-each.json",
                                   journal / (cart + ".json")], cwd=self.path, capture_output=True, timeout=10)
            self.assertEqual(proc.returncode, code)
            self.assertEqual(proc.stderr, b"")
            body = proc.stdout.decode("utf-8")
            self.assertIn(phrase, body)
            for marker in ("LYN", "玥", "Engraving", "DO_NOT_ECHO", "4108:", ".json"):
                self.assertNotIn(marker, body)
            if code == 1:
                self.assertIn("Missing 1", body)
                self.assertIn("Extra 1", body)
                self.assertIn("+1", body)
                self.assertIn("-1", body)

    def test_two_clay(self):
        bad = self.example("one-each", "copied", 1)
        self.assertEqual((bad["want"], bad["got"], bad["missing"], bad["extra"]), (2, 2, 1, 1))
        self.assertTrue(bad["variant_totals_match"])
        self.assertEqual([(r["expected_rows"], r["item_rows"], r["delta"]) for r in bad["lines"]],
                         [([1], [1], 1), ([2], [], -1)])
        good = self.example("one-each", "right", 0)
        self.assertEqual(good["lines"][0]["item_rows"], [2])

    def test_correct_names_and_typefaces_assigned_to_the_wrong_mugs(self):
        directory = ROOT / "assets" / "mugs"
        def summary(file):
            cart = json.loads((directory / file).read_text(encoding="utf-8"))
            return (cart["item_count"], cart["currency"], cart["total_price"],
                    sorted(row["properties"]["Name"] for row in cart["items"]),
                    sorted(row["properties"]["Typeface"] for row in cart["items"]))
        self.assertEqual(summary("swapped.json"), summary("corrected.json"))
        wrong = self.example("list", "swapped", 1, "mugs")
        self.assertTrue(wrong["variant_totals_match"])
        self.assertEqual((wrong["missing"], wrong["extra"]), (2, 2))
        self.assertEqual(wrong["lines"][2]["item_rows"], [1])
        self.assertEqual(self.example("list", "corrected", 0, "mugs")["missing"], 0)

    def test_other_variant_and_unmarked(self):
        wrong = self.example("one-each", "moss", 1)
        self.assertFalse(wrong["variant_totals_match"])
        self.assertEqual([(r["variant_id"], r["delta"]) for r in wrong["lines"]],
                         [(4108, 0), (4108, -1), (4107, 1)])
        blank = self.example("one-each", "blank", 1)
        self.assertEqual(blank["lines"][-1]["expected_rows"], [])
        self.assertEqual(blank["lines"][1]["item_rows"], [])

    def test_edit_and_discount_split(self):
        bad = self.example("raise-second", "raised-first", 1)
        self.assertEqual([r["delta"] for r in bad["lines"]], [1, -1])
        good = self.example("raise-second", "split", 0)
        self.assertEqual(good["lines"][1]["item_rows"], [1, 3])
        self.assertEqual(good["lines"][1]["got"], 2)

    def test_five_tags(self):
        bad = self.example("keep-five", "shifted", 1, "tags")
        self.assertEqual([(r["want"], r["got"]) for r in bad["lines"]], [(3, 4), (2, 1)])
        self.example("keep-five", "unchanged", 0, "tags")

    def test_exact_text(self):
        for intended, observed in (("007", "7"), ("A ", "A"), ("A ", "a "),
                                   ("玥", "月"), ("é", "e\u0301"), ("A B", "A  B")):
            with self.subTest(intended=intended):
                self.intent["expected"][0] = custom(intended)
                self.cart["items"][1] = custom(observed)
                self.assertEqual(self.trial(1)["missing"], 1)
        self.cart["items"][1] = custom("A B")
        self.trial(0)
        for key in ("_style", "Initials"):
            other = copy.deepcopy(self.cart)
            other["items"][0]["properties"].pop(key)
            self.trial(1, cart=other)

    def test_all_lines_and_order(self):
        self.intent["expected"].append(custom("A "))
        self.cart["items"][1]["quantity"] = 2
        self.cart["item_count"] = 4
        props = self.cart["items"][1]["properties"]
        self.cart["items"][1]["properties"] = dict(reversed(list(props.items())))
        self.assertEqual(self.trial(0)["lines"][0]["expected_rows"], [1, 3])
        self.cart["items"].append(dict(variant_id=21, properties=None, quantity=3))
        self.cart["item_count"] += 3
        self.assertEqual(self.trial(1)["extra"], 3)
        self.intent["expected"].append(dict(variant_id=21, properties={}, quantity=3))
        self.trial(0)
        self.assertEqual(self.trial(1, cart={"item_count": 0, "items": []})["missing"], 7)

    def test_no_weak_plan(self):
        for doc in (self.cart, {}, dict(self.intent, typo=True), dict(self.intent, field="initials"),
                    dict(self.intent, expected=[]), dict(self.intent, expected=[custom("x"), custom("x")]),
                    dict(self.intent, expected=[custom("x"), custom(" ")]),
                    dict(self.intent, expected=[custom("a"), dict(custom("b"), variant_id=42)]),
                    dict(self.intent, expected=[custom("a"), dict(custom("b"), key="x")])):
            self.trial(2, intent=doc)

    def test_bad_evidence(self):
        for doc in (self.intent, {"items": []}, {"item_count": False, "items": []},
                    {"item_count": 0, "items": {}}, dict(self.cart, status=422),
                    dict(self.cart, item_count=2), dict(self.cart, item_count=3.0)):
            self.trial(2, cart=doc)
        for name, value in (("quantity", True), ("quantity", -1), ("quantity", 0),
                            ("quantity", 2.0), ("quantity", "2"), ("properties", []),
                            ("variant_id", "53199243"), ("variant_id", False),
                            ("properties", {"Initials": 7}), ("id", 1), ("key", "1:abc"),
                            ("has_components", True), ("parent_relationship", {}),
                            ("selling_plan_allocation", {"selling_plan": {"id": 18}})):
            other = copy.deepcopy(self.cart)
            other["items"][0][name] = value
            self.trial(2, cart=other)
        for name in ("variant_id", "quantity", "properties"):
            other = copy.deepcopy(self.cart)
            del other["items"][0][name]
            self.trial(2, cart=other)
        for row in self.cart["items"]:
            row["key"] = "53199243:repeated"
        self.trial(2)

    def test_bad_files_and_usage(self):
        self.invoke(2)
        self.invoke(2, "DO_NOT_ECHO", "missing")
        for data in (b"{", b"\xff", b'{"x":NaN}', b'{"x":1,"x":2}', b" " * 1048577):
            self.trial(2, cart=data)
        # Last-key-wins would otherwise produce a false match.
        raw = json.dumps(self.cart).replace('"Initials":', '"Initials":"wrong","Initials":')
        self.trial(2, cart=raw.encode())


if __name__ == "__main__":
    unittest.main(verbosity=2)
