"""Synthetic fixtures only; never inventory the developer's real workspace."""
import ast
import contextlib
import errno
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import types
import unittest
from unittest import mock

SCRIPT = Path(__file__).parent.parent / "scripts" / "workspace_inventory.py"
from scripts import workspace_inventory as inventory


@unittest.skipUnless(inventory._primitives_available(), "requires Linux/macOS descriptor primitives")
class InventoryTests(unittest.TestCase):
    def setUp(self):
        # macOS /var can itself be a symlink. Canonicalize only our fixture
        # location, never the inventory root inside the implementation.
        self.temp = tempfile.TemporaryDirectory(dir=os.path.realpath(tempfile.gettempdir()))
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "fixture"
        self.root.mkdir()

    def put(self, relative, content=b"synthetic fixture"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def entries(self, report):
        return {entry["path"]: entry for entry in report["entries"]}

    def assert_partial(self, report, code):
        self.assertFalse(report["complete"])
        self.assertEqual(report["completeness"], "partial")
        self.assertFalse(report["safety_approval"])
        self.assertIn(code, {issue["code"] for issue in report["issues"]})

    def test_empty_schema_and_non_safety_evidence(self):
        report = inventory.audit(self.root)
        self.assertTrue(report["complete"])
        self.assertEqual(report["schema_version"], "1.0")
        self.assertEqual(report["mode"], "read_only")
        self.assertEqual(report["inventory_consistency"], "live_non_atomic")
        self.assertFalse(report["safety_approval"])
        self.assertEqual(set(report["evidence"].values()), {"not_performed"})
        self.assertEqual(set(report["trust"].values()), {"untrusted"})
        self.assertEqual(report["summary"]["entries_seen"], 0)
        self.assertNotIn(str(self.root), json.dumps(report))
        self.assertNotIn("reclaimable_bytes", report["summary"])

    def test_protection_overrides_generated_names(self):
        protected = ["cache/private.sqlite", "cache/private.db", "cache/private.db-wal",
                     "cache/private.sqlite-shm", "cache/credentials.blob", "cache/.env.local",
                     "cache/key.pem", "cache/token.blob", "cache/identity.blob",
                     "cache/memory/chunk.blob", "cache/user/profile.blob",
                     "cache/agents/runtime.blob", "cache/state/current.blob",
                     "cache/config/app.toml", "cache/.git/objects/object",
                     "cache/skills/thing/payload", "cache/skill-history/old/payload",
                     "build/main.py", "dist/readme.md", "build/data.csv",
                     "test-results/recovery.zip", "cache/.ssh/blob",
                     "cache/.coverage", "cache/.coverage.machine.123"]
        for name in protected:
            self.put(name)
        report = inventory.audit(self.root)
        self.assertTrue(report["complete"])
        for name in protected:
            with self.subTest(name=name):
                entry = self.entries(report)[name]
                self.assertEqual(entry["proposedAction"], "retain")
                self.assertFalse(entry["generated_hint"])
                self.assertIn(entry["classification"], {"ACTIVE", "SOURCE", "REQUIRED-RECOVERY"})

    def test_generated_hint_is_review_only_never_delete(self):
        names = [".pytest_cache/blob", "__pycache__/module.pyc", "coverage/blob",
                 "test-results/blob", "build/blob", "dist/blob"]
        for name in names:
            self.put(name)
        report = inventory.audit(self.root)
        for name in names:
            entry = self.entries(report)[name]
            self.assertEqual(entry["classification"], "REVIEW_GENERATED")
            self.assertEqual(entry["proposedAction"], "review_only")
            self.assertTrue(entry["generated_hint"])
        for entry in report["entries"]:
            self.assertIn(entry["proposedAction"], {"retain", "review_only"})
            self.assertNotEqual(entry["classification"], "DISPOSABLE")

    def test_empty_expected_requires_empty_generated_directory(self):
        (self.root / "__pycache__").mkdir()
        (self.root / "unknown-empty").mkdir()
        (self.root / "memory").mkdir()
        entries = self.entries(inventory.audit(self.root))
        self.assertEqual(entries["__pycache__"]["classification"], "EMPTY-EXPECTED")
        self.assertEqual(entries["__pycache__"]["proposedAction"], "retain")
        self.assertEqual(entries["unknown-empty"]["classification"], "UNKNOWN")
        self.assertEqual(entries["memory"]["classification"], "ACTIVE")

    def test_protected_root_context_and_cache_root(self):
        protected = self.root / "memory" / "nested"
        protected.mkdir(parents=True)
        (protected / "build").mkdir()
        (protected / "build" / "blob").write_bytes(b"fixture")
        report = inventory.audit(protected)
        self.assertTrue(all(not entry["generated_hint"] for entry in report["entries"]))
        cache = self.root / "cache"
        cache.mkdir()
        (cache / "blob").write_bytes(b"fixture")
        report = inventory.audit(cache)
        self.assertTrue(self.entries(report)["blob"]["generated_hint"])

    def test_metadata_and_hardlink_aware_allocation(self):
        first = self.put("first", b"x" * 8192)
        os.link(first, self.root / "second")
        info = first.stat()
        report = inventory.audit(self.root)
        self.assertTrue(report["complete"])
        self.assertEqual(report["summary"]["logical_bytes_by_path"], info.st_size * 2)
        self.assertEqual(report["summary"]["unique_allocated_bytes"], info.st_blocks * 512)
        for entry in report["entries"]:
            self.assertEqual(entry["type"], "regular")
            self.assertEqual(entry["logical_size"], info.st_size)
            self.assertEqual(entry["mtime_ns"], info.st_mtime_ns)
            self.assertEqual(entry["device"], info.st_dev)
            self.assertEqual(entry["inode"], info.st_ino)
            self.assertEqual(entry["nlink"], 2)

    def test_symlinks_outside_and_broken_are_not_followed_or_read(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "not_inventory").write_bytes(b"fixture")
        (self.root / "link").symlink_to(outside, target_is_directory=True)
        (self.root / "broken").symlink_to(self.base / "missing")
        with mock.patch.object(inventory.os, "readlink", side_effect=AssertionError("readlink forbidden")):
            report = inventory.audit(self.root)
        self.assertTrue(report["complete"])
        self.assertEqual(set(self.entries(report)), {"link", "broken"})
        self.assertTrue(all(entry["type"] == "symlink" for entry in report["entries"]))
        self.assertTrue(all(not entry["generated_hint"] for entry in report["entries"]))

    def test_root_symlink_and_ancestor_symlink_rejected(self):
        self.put("sub/file")
        link = self.base / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        for root in (link, link / "sub", str(link) + "/../fixture", str(link) + "/"):
            with self.subTest(root=str(root)):
                report = inventory.audit(root)
                self.assert_partial(report, "root_rejected")
                self.assertEqual(report["entries"], [])

    def test_filesystem_root_missing_regular_and_nul_roots_rejected(self):
        file = self.put("regular")
        for root in ("/", "/./", self.base / "missing", file, "", "bad\x00root"):
            with self.subTest(root=str(root)):
                self.assert_partial(inventory.audit(root), "root_rejected")
        self.assert_partial(inventory.audit("/tmp/.."), "root_rejected")

    def test_fifo_skipped_without_opening(self):
        os.mkfifo(self.root / "pipe")
        report = inventory.audit(self.root)
        self.assert_partial(report, "special_file_skipped")
        self.assertEqual(self.entries(report)["pipe"]["type"], "fifo")
        self.assertEqual(report["summary"]["unique_allocated_bytes"], 0)

    def test_no_regular_file_open_and_only_safe_directory_flags(self):
        self.put("nested/file")
        self.put("cache/blob")
        real_open = os.open
        calls = []

        def guarded_open(path, flags, *args, **kwargs):
            self.assertTrue(flags & os.O_DIRECTORY)
            self.assertTrue(flags & os.O_NOFOLLOW)
            self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
            fd = real_open(path, flags, *args, **kwargs)
            self.assertTrue(stat.S_ISDIR(os.fstat(fd).st_mode))
            calls.append(path)
            return fd

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "open", side_effect=guarded_open), \
                mock.patch("builtins.open", side_effect=AssertionError("file open forbidden")):
            report = inventory.audit(self.root)
        self.assertTrue(report["complete"])
        self.assertTrue(calls)
        self.assertNotIn("file", calls)
        self.assertNotIn("blob", calls)

    def test_streaming_entry_bound_never_fetches_an_extra_name(self):
        for number in range(30):
            self.put("file-" + str(number))
        real_scandir = os.scandir
        consumed = []

        class GuardedIterator:
            def __init__(self, fd):
                self.iterator = real_scandir(fd)

            def __next__(self):
                consumed.append(1)
                if len(consumed) > 3:
                    raise AssertionError("stream read past entry bound")
                return next(self.iterator)

            def close(self):
                self.iterator.close()

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "scandir", side_effect=GuardedIterator):
            report = inventory.audit(self.root, max_entries=3)
        self.assert_partial(report, "entry_limit")
        self.assertEqual(len(consumed), 3)
        self.assertEqual(report["summary"]["entries_seen"], 3)
        self.assertEqual(len(report["entries"]), 3)

    def test_exact_entry_bound_is_conservatively_partial(self):
        self.put("only")
        self.assert_partial(inventory.audit(self.root, max_entries=1), "entry_limit")

    def test_depth_bound_and_zero_depth(self):
        self.put("level1/level2/file")
        report = inventory.audit(self.root, max_depth=1)
        self.assert_partial(report, "depth_limit")
        self.assertEqual(set(self.entries(report)), {"level1"})
        report = inventory.audit(self.root, max_depth=0)
        self.assert_partial(report, "depth_limit")
        self.assertEqual(report["entries"], [])

    def test_stat_error_is_incomplete(self):
        self.put("vanished")
        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "stat", side_effect=FileNotFoundError(errno.ENOENT, "fixture")):
            report = inventory.audit(self.root)
        self.assert_partial(report, "stat_error")
        self.assertEqual(self.entries(report)["vanished"]["type"], "unavailable")

    def test_scan_open_error_is_incomplete(self):
        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "scandir", side_effect=PermissionError(errno.EACCES, "fixture")):
            report = inventory.audit(self.root)
        self.assert_partial(report, "scan_error")

    def test_scan_iteration_error_is_incomplete(self):
        class BrokenIterator:
            def __next__(self):
                raise OSError(errno.EIO, "fixture")

            def close(self):
                pass

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "scandir", return_value=BrokenIterator()):
            report = inventory.audit(self.root)
        self.assert_partial(report, "scan_error")

    def test_cross_filesystem_is_not_opened_or_counted(self):
        (self.root / "mounted").mkdir()
        real_stat = os.stat
        real_open = os.open
        opened = []

        def fake_stat(path, *args, **kwargs):
            result = real_stat(path, *args, **kwargs)
            if path == "mounted":
                fields = {"st_mode": result.st_mode, "st_size": result.st_size,
                          "st_mtime_ns": result.st_mtime_ns, "st_dev": result.st_dev,
                          "st_ino": result.st_ino, "st_nlink": result.st_nlink}
                fields["st_dev"] += 1
                return types.SimpleNamespace(**fields)
            return result

        def tracked_open(path, *args, **kwargs):
            opened.append(path)
            return real_open(path, *args, **kwargs)

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "stat", side_effect=fake_stat), \
                mock.patch.object(inventory.os, "open", side_effect=tracked_open):
            report = inventory.audit(self.root)
        self.assert_partial(report, "filesystem_boundary")
        self.assertNotIn("mounted", opened)

    def test_directory_replaced_by_symlink_race_is_not_followed(self):
        (self.root / "sub").mkdir()
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "not_inventory").write_bytes(b"fixture")
        real_open = os.open

        def racing_open(path, *args, **kwargs):
            if path == "sub":
                (self.root / "sub").rmdir()
                (self.root / "sub").symlink_to(outside, target_is_directory=True)
            return real_open(path, *args, **kwargs)

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "open", side_effect=racing_open):
            report = inventory.audit(self.root)
        self.assert_partial(report, "directory_open_error")
        self.assertEqual(set(self.entries(report)), {"sub"})

    def test_directory_identity_race_is_incomplete(self):
        (self.root / "sub").mkdir()
        real_stat = os.stat

        def fake_stat(path, *args, **kwargs):
            result = real_stat(path, *args, **kwargs)
            fields = {"st_mode": result.st_mode, "st_size": result.st_size,
                      "st_mtime_ns": result.st_mtime_ns, "st_dev": result.st_dev,
                      "st_ino": result.st_ino, "st_nlink": result.st_nlink}
            fields["st_ino"] += 1
            return types.SimpleNamespace(**fields)

        with mock.patch.object(inventory, "_primitives_available", return_value=True), \
                mock.patch.object(inventory.os, "stat", side_effect=fake_stat):
            report = inventory.audit(self.root)
        self.assert_partial(report, "directory_changed")

    def test_tree_content_and_metadata_unchanged(self):
        self.put("cache/blob", b"synthetic bytes")
        first = self.put("src/main.py", b"raise RuntimeError('must never execute fixture')")
        os.link(first, self.root / "hardlink")
        (self.root / "symlink").symlink_to("cache/blob")
        os.mkfifo(self.root / "pipe")

        def snapshot():
            result = {}
            for path in [self.root] + sorted(self.root.rglob("*")):
                info = path.lstat()
                content = path.read_bytes() if stat.S_ISREG(info.st_mode) else None
                result[str(path.relative_to(self.root))] = (
                    info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino,
                    info.st_dev, info.st_nlink, content)
            return result

        before = snapshot()
        inventory.audit(self.root)
        self.assertEqual(snapshot(), before)

    def test_cli_json_only_and_partial_stderr(self):
        for args, expected in ((["--root", str(self.root)], 0),
                               (["--root", str(self.base / "missing")], 1)):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                result = inventory.main(args)
            self.assertEqual(result, expected)
            report = json.loads(out.getvalue())
            self.assertEqual(report["mode"], "read_only")
            self.assertEqual(bool(err.getvalue()), expected != 0)

    def test_cli_help_does_not_write_non_json_to_stdout(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as error:
                inventory.main(["--help"])
        self.assertEqual(error.exception.code, 0)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("--root", err.getvalue())

    def test_cli_root_required_no_execute_and_invalid_bounds(self):
        for args in ([], ["--root", str(self.root), "--execute"],
                     ["--root", str(self.root), "--max-entries", "0"],
                     ["--root", str(self.root), "--max-entries", "nan"],
                     ["--root", str(self.root), "--max-depth", "-1"]):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                with self.assertRaises(SystemExit) as error:
                    inventory.main(args)
            self.assertNotEqual(error.exception.code, 0)
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue())

    def test_implementation_ceiling_rejected_by_api_and_cli(self):
        for kwargs in ({"max_entries": inventory.MAX_ENTRIES + 1},
                       {"max_entries": 10 ** 30},
                       {"max_depth": inventory.MAX_DEPTH + 1},
                       {"max_depth": 10 ** 30}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                inventory.audit(self.root, **kwargs)
        for flags in (["--max-entries", str(inventory.MAX_ENTRIES + 1)],
                      ["--max-depth", str(inventory.MAX_DEPTH + 1)]):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    inventory.main(["--root", str(self.root)] + flags)
            self.assertEqual(error.exception.code, 2)

    def test_recognized_authored_formats_inside_generated_folders(self):
        names = ["build/results.xlsx", "dist/slide.pptx", "build/main.zig",
                 "coverage/table.ods", "build/component.cs"]
        for name in names:
            self.put(name)
        entries = self.entries(inventory.audit(self.root))
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(entries[name]["classification"], "SOURCE")
                self.assertEqual(entries[name]["proposedAction"], "retain")

    def test_core_identity_and_database_temporary_names_retained(self):
        names = ["cache/SOUL.md", "cache/IDENTITY.md", "cache/HEARTBEAT.md",
                 "cache/store.sqlite.tmp-123", "cache/index.db.tmp"]
        for name in names:
            self.put(name)
        entries = self.entries(inventory.audit(self.root))
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(entries[name]["proposedAction"], "retain")
                self.assertFalse(entries[name]["generated_hint"])

    def test_synthetic_example_classifications_match_helper(self):
        expected = {"AGENTS.md": "ACTIVE", "memory/notes.md": "ACTIVE",
                    "project/source.py": "SOURCE", "project/results.xlsx": "SOURCE",
                    ".pytest_cache/blob": "REVIEW_GENERATED",
                    "build/custom_rule.py": "SOURCE",
                    "cache/runtime.sqlite-wal": "REQUIRED-RECOVERY",
                    "rollback/source.tar.gz": "REQUIRED-RECOVERY",
                    "old-unknown.opaque": "UNKNOWN"}
        for name in expected:
            self.put(name)
        (self.root / "__pycache__").mkdir()
        entries = self.entries(inventory.audit(self.root))
        for name, label in expected.items():
            with self.subTest(name=name):
                self.assertEqual(entries[name]["classification"], label)
        self.assertEqual(entries["__pycache__"]["classification"], "EMPTY-EXPECTED")
        self.assertEqual(entries["__pycache__"]["proposedAction"], "retain")

    def test_api_validates_bounds(self):
        for value in (0, -1, True, 1.5, "5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                inventory.audit(self.root, max_entries=value)
        for value in (-1, True, 1.5, "5"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                inventory.audit(self.root, max_depth=value)


    @staticmethod
    def stat_fixture(info, **changes):
        fields = {"st_mode": info.st_mode, "st_size": info.st_size,
                  "st_mtime_ns": info.st_mtime_ns, "st_dev": info.st_dev,
                  "st_ino": info.st_ino, "st_nlink": info.st_nlink,
                  "st_blocks": info.st_blocks}
        fields.update(changes)
        return types.SimpleNamespace(**fields)

    def test_allocation_unavailable_is_generated_by_helper(self):
        self.put("blob")
        real_stat = os.stat
        def missing_blocks(path, *args, **kwargs):
            info = self.stat_fixture(real_stat(path, *args, **kwargs))
            del info.st_blocks
            return info
        with mock.patch.object(inventory, "_primitives_available", return_value=True),                 mock.patch.object(inventory.os, "stat", side_effect=missing_blocks):
            report = inventory.audit(self.root)
        self.assert_partial(report, "allocation_unavailable")
        self.assertIsNone(report["summary"]["unique_allocated_bytes"])
        self.assertIsNone(self.entries(report)["blob"]["allocated_bytes"])
        self.assertEqual(report["summary"]["logical_bytes_by_path"], len(b"synthetic fixture"))

    def test_repeated_inode_change_is_generated_by_helper(self):
        first = self.put("first", b"fixture")
        os.link(first, self.root / "second")
        real_stat = os.stat
        calls = []
        def changed_second_observation(path, *args, **kwargs):
            info = real_stat(path, *args, **kwargs)
            calls.append(path)
            return self.stat_fixture(info, st_size=info.st_size + (1 if len(calls) == 2 else 0))
        with mock.patch.object(inventory, "_primitives_available", return_value=True),                 mock.patch.object(inventory.os, "stat", side_effect=changed_second_observation):
            report = inventory.audit(self.root)
        self.assert_partial(report, "inode_changed")
        self.assertEqual(len(calls), 2)
        self.assertEqual(report["summary"]["logical_bytes_by_path"], 2 * len(b"fixture") + 1)
        self.assertEqual(report["summary"]["unique_allocated_bytes"], first.stat().st_blocks * 512)

    def test_opened_directory_stat_error_is_generated_by_helper(self):
        sub = self.root / "sub"
        sub.mkdir()
        identity = (sub.stat().st_dev, sub.stat().st_ino)
        real_fstat = os.fstat
        def failed_child_stat(fd):
            info = real_fstat(fd)
            if (info.st_dev, info.st_ino) == identity:
                raise OSError(errno.EIO, "synthetic child stat failure")
            return info
        with mock.patch.object(inventory.os, "fstat", side_effect=failed_child_stat):
            report = inventory.audit(self.root)
        self.assert_partial(report, "directory_stat_error")
        self.assertEqual(set(self.entries(report)), {"sub"})

    def test_repeated_directory_is_generated_by_helper(self):
        first, second = self.root / "first_dir", self.root / "second_dir"
        first.mkdir()
        second.mkdir()
        first_info, second_info = first.stat(), second.stat()
        real_stat, real_fstat = os.stat, os.fstat
        def aliased_stat(path, *args, **kwargs):
            info = real_stat(path, *args, **kwargs)
            return first_info if path == "second_dir" else info
        def aliased_fstat(fd):
            info = real_fstat(fd)
            return first_info if (info.st_dev, info.st_ino) == (second_info.st_dev, second_info.st_ino) else info
        with mock.patch.object(inventory, "_primitives_available", return_value=True),                 mock.patch.object(inventory.os, "stat", side_effect=aliased_stat),                 mock.patch.object(inventory.os, "fstat", side_effect=aliased_fstat):
            report = inventory.audit(self.root)
        self.assert_partial(report, "directory_repeated")
        self.assertEqual(set(self.entries(report)), {"first_dir", "second_dir"})
        self.assertEqual(sum(i["code"] == "directory_repeated" for i in report["issues"]), 1)


class PortableContractTests(unittest.TestCase):
    def test_missing_primitives_fail_closed_without_open(self):
        with mock.patch.object(inventory, "_primitives_available", return_value=False), \
                mock.patch.object(inventory.os, "open", side_effect=AssertionError("must not open")):
            report = inventory.audit("synthetic-unused-root")
        self.assertFalse(report["complete"])
        self.assertEqual(report["issues"][0]["code"], "unsupported_platform")
        self.assertFalse(report["safety_approval"])

    def test_missing_follow_symlink_primitive_fails_closed(self):
        with mock.patch.object(inventory.os, "supports_follow_symlinks", set()):
            self.assertFalse(inventory._primitives_available())
            report = inventory.audit("synthetic-unused-root")
        self.assertFalse(report["complete"])
        self.assertEqual(report["entries"], [])

    def test_windows_not_claimed_supported(self):
        with mock.patch.object(inventory.sys, "platform", "win32"):
            self.assertFalse(inventory._primitives_available())

    def test_python39_syntax_and_stdlib_only_imports(self):
        source = SCRIPT.read_text(encoding="utf-8")
        tree = ast.parse(source, feature_version=(3, 9))
        imports = {name.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                   for name in node.names}
        self.assertLessEqual(imports, {"argparse", "collections", "json", "os", "stat", "sys"})
        self.assertFalse(any(isinstance(node, ast.ImportFrom) for node in ast.walk(tree)))


if __name__ == "__main__":
    unittest.main()
