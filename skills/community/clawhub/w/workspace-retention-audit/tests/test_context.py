"""Synthetic classifier equivalence and work bounds, not filesystem certification."""
import itertools
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from scripts import workspace_inventory as inventory


def legacy_classify(path, kind, root_protection=None, root_generated=False):
    """Pre-2.1 decision order; independent of the new classification helper."""
    protected = root_protection or inventory._protection(path)
    if protected:
        return protected[0], protected[1], False
    if kind in {"regular", "directory"} and (root_generated or any(
            part.lower() in inventory._GENERATED for part in path.split("/"))):
        return "REVIEW_GENERATED", "generated_name_hint_requires_manual_checks", True
    return "UNKNOWN", "no_retention_or_safety_evidence", False


def incremental(parts, kind, protected=None, generated=False):
    for name in parts:
        protected, generated = inventory._child_context(name, protected, generated)
    return inventory._classification(kind, protected, generated)


class ContextTests(unittest.TestCase):
    def test_legacy_equivalence_over_synthetic_paths_and_root_contexts(self):
        names = ("plain", "Cache", "src", "memory", "data", "file.py",
                 "item.blob", "settings.json", ".env.local", "db.sqlite-wal",
                 "secret-token", "odd\n樣本")
        roots = ((None, False), (None, True),
                 (inventory._protection("src"), True),
                 (inventory._protection("memory"), False))
        for depth in range(1, 4):
            for parts in itertools.product(names, repeat=depth):
                path = "/".join(parts)
                for protected, generated in roots:
                    for kind in ("regular", "directory", "symlink", "fifo"):
                        expected = legacy_classify(path, kind, protected, generated)
                        self.assertEqual(incremental(parts, kind, protected, generated),
                                         expected, (path, kind, protected, generated))

    def test_first_protection_wins_not_leaf_or_global_priority(self):
        # Counterexample to selecting the most protective-looking leaf.
        self.assertEqual(incremental(("src", "memory", "x"), "regular")[0], "SOURCE")
        self.assertEqual(incremental(("data", "src", "x"), "regular")[0],
                         "REQUIRED-RECOVERY")
        self.assertEqual(incremental(("cache", "memory", "x"), "regular")[0], "ACTIVE")
        self.assertEqual(incremental(("cache", "item.blob"), "symlink")[0], "UNKNOWN")

    def test_incremental_protection_inspects_at_most_one_component_per_entry(self):
        real = inventory._protection
        with mock.patch.object(inventory, "_protection", wraps=real) as check:
            incremental(("plain",) * 32, "regular")
        self.assertEqual(check.call_count, 32)
        self.assertTrue(all("/" not in call.args[0] for call in check.call_args_list))
        with mock.patch.object(inventory, "_protection", wraps=real) as check:
            incremental(("src",) + ("plain",) * 31, "regular")
        self.assertEqual(check.call_count, 1)

    def test_generated_is_not_disposal_authority(self):
        for kind in ("regular", "directory", "symlink", "fifo"):
            classification, reason, generated = incremental(("cache", "opaque"), kind)
            self.assertNotIn(classification, {"DISPOSABLE", "delete"})
            self.assertEqual(generated, kind in {"regular", "directory"})

    @unittest.skipUnless(inventory._primitives_available(), "requires POSIX descriptors")
    def test_audit_frame_context_matches_legacy_full_path(self):
        with tempfile.TemporaryDirectory(dir=os.path.realpath(tempfile.gettempdir())) as tmp:
            root = Path(tmp) / "fixture"
            for relative in ("plain/branch/cache/item.blob", "src/memory/item.blob",
                             "data/src/item.blob", "cache/secret/item.blob"):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"synthetic")
            # Only the first root-context check may inspect multiple components.
            with mock.patch.object(inventory, "_protection",
                                   wraps=inventory._protection) as check:
                report = inventory.audit(root)
            self.assertTrue(report["complete"])
            self.assertTrue(all("/" not in call.args[0]
                                for call in check.call_args_list[1:]))
            parts = [p for p in str(root).split("/") if p not in {"", "."}]
            context = [p for p in parts[:-1] if p.lower() not in {"user", "users"}]
            protection = inventory._protection("/".join(context + parts[-1:]))
            generated = any(p.lower() in inventory._GENERATED for p in parts)
            for entry in report["entries"]:
                self.assertEqual((entry["classification"], entry["reason"],
                                  entry["generated_hint"]),
                                 legacy_classify(entry["path"], entry["type"],
                                                 protection, generated))


if __name__ == "__main__":
    unittest.main()
