"""1.0 acceptance cases: stdlib only, synthetic fixtures, no real inventory.

OfflineSchemaTests/StaticContractTests never import or execute the helper.
RuntimeContractTests lazily load it; execute under approved controls only.
The schema checker covers the explicitly used subset, not all JSON Schema.
"""
import ast
import collections
import contextlib
import copy
import errno
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock

if not __debug__:
    raise RuntimeError("Contract tests require assertions enabled (no python -O)")

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "workspace_inventory.py"
SCHEMA = json.loads((ROOT / "report-schema.json").read_text(encoding="utf-8"))
KEYWORDS = {"$schema", "$defs", "$ref", "title", "description", "type", "const",
            "enum", "required", "properties", "additionalProperties", "minimum",
            "maximum", "minLength", "minItems", "maxItems", "items", "allOf",
            "if", "then", "else"}


def same_json(a, b):
    # Python bool is an int subclass, but JSON false is not numeric zero.
    return type(a) is type(b) and a == b


def check_schema(value, schema=SCHEMA, location="$"):
    """Deterministic local subset checker; no downloads or third-party packages."""
    assert not set(schema) - KEYWORDS, "unsupported schema keyword"
    if "$ref" in schema:
        ref = schema["$ref"]
        assert ref.startswith("#/$defs/"), "external reference forbidden"
        check_schema(value, SCHEMA["$defs"][ref.split("/")[-1]], location)
    if "type" in schema:
        names = schema["type"]
        if isinstance(names, str):
            names = [names]
        types = {"object": dict, "array": list, "string": str, "integer": int,
                 "boolean": bool, "null": type(None)}
        assert any(type(value) is types[name] for name in names), location + ": type"
    if "const" in schema:
        assert same_json(value, schema["const"]), location + ": const"
    if "enum" in schema:
        assert any(same_json(value, item) for item in schema["enum"]), location + ": enum"
    if isinstance(value, dict):
        assert set(schema.get("required", [])) <= set(value), location + ": required"
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            assert set(value) <= set(props), location + ": extra fields"
        for key in set(value) & set(props):
            check_schema(value[key], props[key], location + "." + key)
    if type(value) is int:
        if "minimum" in schema:
            assert value >= schema["minimum"], location + ": minimum"
        if "maximum" in schema:
            assert value <= schema["maximum"], location + ": maximum"
    if isinstance(value, str) and "minLength" in schema:
        assert len(value) >= schema["minLength"], location + ": length"
    if isinstance(value, list):
        assert len(value) >= schema.get("minItems", 0), location + ": minItems"
        assert len(value) <= schema.get("maxItems", len(value)), location + ": maxItems"
        for item in value:
            if "items" in schema:
                check_schema(item, schema["items"], location + "[]")
    for branch in schema.get("allOf", []):
        check_schema(value, branch, location)
    if "if" in schema:
        try:
            check_schema(value, schema["if"], location)
        except AssertionError:
            branch = "else"
        else:
            branch = "then"
        if branch in schema:
            check_schema(value, schema[branch], location)


def check_report(report):
    check_schema(report)
    entries, summary = report["entries"], report["summary"]
    assert summary["entries_seen"] == len(entries) <= report["limits"]["max_entries"]
    assert summary["entries_by_type"] == dict(collections.Counter(e["type"] for e in entries))
    assert summary["entries_by_classification"] == dict(collections.Counter(
        e["classification"] for e in entries))
    paths = [entry["path"] for entry in entries]
    assert len(paths) == len(set(paths)), "duplicate observed paths"
    for path in paths + [issue["path"] for issue in report["issues"]]:
        assert "\x00" not in path
        if path == ".":
            assert path not in paths, "entry root forbidden"
        else:
            assert all(part not in {"", ".", ".."} for part in path.split("/"))
    for issue in report["issues"]:
        assert issue["path"] == "." or issue["path"] in paths, "issue outside observation"
    reasons = {
        "ACTIVE": {"protected_identity_credentials_memory_or_state", "protected_configuration"},
        "SOURCE": {"protected_source_documentation_or_git"},
        "REQUIRED-RECOVERY": {"protected_database_or_recovery_sidecar", "protected_data_archive_or_recovery"},
        "UNKNOWN": {"metadata_unavailable", "no_retention_or_safety_evidence"},
        "REVIEW_GENERATED": {"generated_name_hint_requires_manual_checks"},
        "EMPTY-EXPECTED": {"empty_generated_name_hint_not_safety_evidence"},
    }
    boundary = {i["path"] for i in report["issues"] if i["code"] == "filesystem_boundary"}
    allocation_missing = {i["path"] for i in report["issues"] if i["code"] == "allocation_unavailable"}
    logical, allocated = 0, {}
    for entry in entries:
        assert entry["reason"] in reasons[entry["classification"]]
        path = entry["path"]
        if entry["classification"] == "REVIEW_GENERATED" and path not in boundary:
            assert entry["proposedAction"] == "review_only"
        if entry["type"] == "symlink" and path not in boundary:
            assert entry.get("inspection") == "link_metadata_only_target_not_read"
        if entry["type"] in {"fifo", "socket", "character_device", "block_device", "unknown"}:
            assert path in boundary or any(
                i["code"] == "special_file_skipped" and i["path"] == path
                for i in report["issues"]), "special file requires a named gap"
        if entry["type"] == "unavailable":
            assert any(i["code"] == "stat_error" and i["path"] == path for i in report["issues"])
        if entry["type"] == "regular" and path not in boundary:
            logical += entry["logical_size"]
            amount = entry["allocated_bytes"]
            if amount is None:
                assert path in allocation_missing
            else:
                assert amount % 512 == 0
                key = (entry["device"], entry["inode"])
                allocated[key] = max(allocated.get(key, 0), amount)
        else:
            assert entry["allocated_bytes"] is None
    assert summary["logical_bytes_by_path"] == logical
    assert summary["unique_allocated_bytes"] == (None if allocation_missing else sum(allocated.values()))


def example_entry(path="item.opaque", kind="regular", inode=1):
    return dict(path=path, type=kind, logical_size=3, mtime_ns=-1, device=1,
                inode=inode, nlink=1, allocated_bytes=512 if kind == "regular" else None,
                classification="UNKNOWN", reason="no_retention_or_safety_evidence",
                generated_hint=False, proposedAction="retain")


def example_report(entries=None, issues=None):
    entries, issues = entries or [], issues or []
    regular = [e for e in entries if e["type"] == "regular"]
    unique = {}
    for entry in regular:
        key = (entry["device"], entry["inode"])
        unique[key] = max(unique.get(key, 0), entry["allocated_bytes"] or 0)
    return dict(schema_version="1.0", mode="read_only", complete=not issues,
                completeness="partial" if issues else "complete",
                inventory_consistency="live_non_atomic", safety_approval=False,
                evidence=dict.fromkeys(["dependency_checks", "holder_checks", "reconstruction_checks"], "not_performed"),
                trust=dict(sources="untrusted", metadata="untrusted"),
                limits=dict(max_entries=10000, max_depth=32), entries=entries, issues=issues,
                summary=dict(entries_seen=len(entries), logical_bytes_by_path=sum(e["logical_size"] for e in regular),
                             unique_allocated_bytes=sum(unique.values()), byte_accounting_scope="regular_files_only",
                             allocated_byte_source="st_blocks_times_512_not_reclaimable",
                             entries_by_type=dict(collections.Counter(e["type"] for e in entries)),
                             entries_by_classification=dict(collections.Counter(e["classification"] for e in entries))))


class OfflineSchemaTests(unittest.TestCase):
    def test_empty_regular_and_hardlink_examples(self):
        check_report(example_report())
        first, second = example_entry("first"), example_entry("second")
        first["nlink"] = second["nlink"] = 2
        check_report(example_report([first, second]))

    def test_partial_unavailable_special_and_link_examples(self):
        for kind, code in [("unavailable", "stat_error"), ("fifo", "special_file_skipped"),
                           ("socket", "special_file_skipped"), ("character_device", "special_file_skipped"),
                           ("block_device", "special_file_skipped"), ("unknown", "special_file_skipped")]:
            with self.subTest(kind=kind):
                entry = example_entry(kind=kind)
                if kind == "unavailable":
                    for key in ("logical_size", "mtime_ns", "device", "inode", "nlink", "allocated_bytes"):
                        entry[key] = None
                    entry["reason"] = "metadata_unavailable"
                check_report(example_report([entry], [dict(code=code, path=entry["path"], message="Synthetic gap", errno=None)]))
        link = example_entry(kind="symlink")
        link["inspection"] = "link_metadata_only_target_not_read"
        check_report(example_report([link]))
        check_report(example_report(issues=[dict(code="root_rejected", path=".", message="Synthetic rejection")]))

    def test_all_classifications_and_empty_observation(self):
        reasons = {"ACTIVE": "protected_configuration", "SOURCE": "protected_source_documentation_or_git",
                   "REQUIRED-RECOVERY": "protected_data_archive_or_recovery",
                   "REVIEW_GENERATED": "generated_name_hint_requires_manual_checks",
                   "EMPTY-EXPECTED": "empty_generated_name_hint_not_safety_evidence"}
        for label, reason in reasons.items():
            entry = example_entry(kind="directory" if label == "EMPTY-EXPECTED" else "regular")
            entry.update(classification=label, reason=reason)
            if label == "EMPTY-EXPECTED":
                entry["observed_empty"] = True
            if label == "REVIEW_GENERATED":
                entry.update(generated_hint=True, proposedAction="review_only")
            check_report(example_report([entry]))

    def test_missing_required_fields_and_unknown_fields_rejected(self):
        baseline = example_report([example_entry()])
        for keys in [(), ("evidence",), ("trust",), ("limits",), ("summary",), ("entries", 0)]:
            node = baseline
            for key in keys:
                node = node[key]
            for field in list(node):
                changed = copy.deepcopy(baseline)
                selected = changed
                for key in keys:
                    selected = selected[key]
                del selected[field]
                with self.subTest(keys=keys, field=field), self.assertRaises(AssertionError):
                    check_report(changed)
            changed = copy.deepcopy(baseline)
            selected = changed
            for key in keys:
                selected = selected[key]
            selected["undeclared"] = "not_allowed"
            with self.assertRaises(AssertionError):
                check_report(changed)

    def test_policy_types_enums_bounds_and_arithmetic_rejected(self):
        mutations = [(("schema_version",), "0.1"), (("safety_approval",), True),
                     (("safety_approval",), 0), (("complete",), 1), (("mode",), "execute"),
                     (("completeness",), "partial"), (("limits", "max_entries"), 10001),
                     (("limits", "max_depth"), 33), (("limits", "max_entries"), True),
                     (("summary", "entries_seen"), 7), (("summary", "logical_bytes_by_path"), 4),
                     (("summary", "unique_allocated_bytes"), 1024),
                     (("entries", 0, "path"), "../item"), (("entries", 0, "path"), "/item"),
                     (("entries", 0, "path"), "item\x00"), (("entries", 0, "type"), "file"),
                     (("entries", 0, "logical_size"), True), (("entries", 0, "generated_hint"), True),
                     (("entries", 0, "classification"), "DISPOSABLE"),
                     (("entries", 0, "proposedAction"), "delete"), (("entries", 0, "proposedAction"), "review_only"),
                     (("entries", 0, "reason"), "protected_configuration")]
        for keys, value in mutations:
            report = example_report([example_entry()])
            node = report
            for key in keys[:-1]:
                node = node[key]
            node[keys[-1]] = value
            with self.subTest(keys=keys, value=value), self.assertRaises(AssertionError):
                check_report(report)

    def test_ascii_json_roundtrip_for_untrusted_names(self):
        name = '樣本\n\t\r\x1b"\\.opaque'
        report = example_report([example_entry(name)])
        text = json.dumps(report, ensure_ascii=True)
        self.assertTrue(text.isascii())
        self.assertNotIn("\x1b", text)
        self.assertIn("\\u001b", text)
        check_report(json.loads(text))
        self.assertEqual(json.loads(text)["entries"][0]["path"], name)

    def test_cross_device_allocation_missing_and_policy_edges(self):
        entry = example_entry("remote", kind="symlink")
        report = example_report([entry], [dict(code="filesystem_boundary", path="remote", message="Synthetic boundary")])
        check_report(report)  # annotation may be absent on a device-boundary skip
        entry = example_entry("build/item.opaque")
        entry.update(classification="REVIEW_GENERATED", generated_hint=True,
                     reason="generated_name_hint_requires_manual_checks", proposedAction="retain", allocated_bytes=None)
        report = example_report([entry], [dict(code="filesystem_boundary", path=entry["path"], message="Synthetic boundary")])
        report["summary"].update(logical_bytes_by_path=0, unique_allocated_bytes=0)
        check_report(report)
        entry = example_entry()
        entry["allocated_bytes"] = None
        report = example_report([entry], [dict(code="allocation_unavailable", path=entry["path"], message="Synthetic allocation gap")])
        report["summary"]["unique_allocated_bytes"] = None
        check_report(report)

    def test_invalid_completeness_issue_and_entry_combinations(self):
        cases = []
        report = example_report()
        report.update(complete=False, completeness="partial")
        cases.append(report)  # partial without named gap
        report = example_report()
        report["issues"] = [dict(code="root_rejected", path=".", message="Synthetic gap")]
        cases.append(report)  # complete with gap
        for change in [dict(type="symlink"), dict(observed_empty=True), dict(inspection="link_metadata_only_target_not_read"),
                       dict(classification="EMPTY-EXPECTED", reason="empty_generated_name_hint_not_safety_evidence"),
                       dict(classification="REVIEW_GENERATED", reason="generated_name_hint_requires_manual_checks", generated_hint=False)]:
            entry = example_entry()
            entry.update(change)
            cases.append(example_report([entry]))
        for issue in [dict(code="delete_approved", path=".", message="Synthetic invalid code"),
                      dict(code="scan_error", path=".", message="", errno=True),
                      dict(code="scan_error", path="../escape", message="Synthetic invalid path")]:
            cases.append(example_report(issues=[issue]))
        duplicate = example_entry()
        cases.append(example_report([duplicate, copy.deepcopy(duplicate)]))
        for number, report in enumerate(cases):
            with self.subTest(number=number), self.assertRaises(AssertionError):
                check_report(report)

    def test_special_entries_require_gap_even_when_counts_match(self):
        for kind in ["fifo", "socket", "character_device", "block_device", "unknown"]:
            entry = example_entry(kind=kind)
            with self.subTest(kind=kind), self.assertRaises(AssertionError):
                check_report(example_report([entry]))
            check_report(example_report([entry], [dict(
                code="special_file_skipped", path=entry["path"], message="Synthetic gap")]))
            check_report(example_report([entry], [dict(
                code="filesystem_boundary", path=entry["path"], message="Synthetic boundary")]))

    def test_schema_is_local_closed_and_declared_subset(self):
        self.assertEqual(SCHEMA["$schema"], "https://json-schema.org/draft/2020-12/schema")
        def walk(node):
            self.assertFalse(set(node) - KEYWORDS)
            if "$ref" in node:
                self.assertTrue(node["$ref"].startswith("#/$defs/"))
                self.assertIn(node["$ref"].split("/")[-1], SCHEMA["$defs"])
            if node.get("type") == "object":
                self.assertIs(node["additionalProperties"], False)
            for key in ("properties", "$defs"):
                for child in node.get(key, {}).values():
                    walk(child)
            for key in ("items", "if", "then", "else"):
                if key in node:
                    walk(node[key])
            for child in node.get("allOf", []):
                walk(child)
        walk(SCHEMA)


class StaticContractTests(unittest.TestCase):
    def test_helper_declares_schema_version_1_0(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        versions = [ast.literal_eval(n.value) for n in tree.body
                    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name)
                    and t.id == "SCHEMA_VERSION" for t in n.targets)]
        self.assertEqual(versions, ["1.0"], "pending Main helper schema-version update")

    def test_stable_api_signature_and_hard_ceiling_constants(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"), feature_version=(3, 9))
        functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
        self.assertEqual([a.arg for a in functions["audit"].args.args], ["root", "max_entries", "max_depth"])
        self.assertEqual([ast.literal_eval(v) for v in functions["audit"].args.defaults], [10000, 32])
        self.assertEqual([a.arg for a in functions["main"].args.args], ["argv"])
        constants = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
                     if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                     and n.targets[0].id in {"MAX_ENTRIES", "MAX_DEPTH"}}
        self.assertEqual(constants, {"MAX_ENTRIES": 10000, "MAX_DEPTH": 32})

    def test_no_network_subprocess_or_mutation_import_surface(self):
        tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
        imports = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        self.assertLessEqual(imports, {"argparse", "collections", "json", "os", "stat", "sys"})
        self.assertFalse(any(isinstance(n, ast.ImportFrom) for n in ast.walk(tree)))
        forbidden = {"remove", "unlink", "rmdir", "rename", "replace", "mkdir", "makedirs", "chmod", "chown",
                     "truncate", "utime", "system", "popen", "execv", "spawnv", "readlink"}
        calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == "os"}
        self.assertFalse(calls & forbidden)
        # Defense-in-depth source assertion, not a proof of absence of side effects.

    def test_existing_safety_regressions_remain_present(self):
        tree = ast.parse((ROOT / "tests" / "test_inventory.py").read_text(encoding="utf-8"))
        names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self.assertLessEqual({"test_metadata_and_hardlink_aware_allocation",
                              "test_no_regular_file_open_and_only_safe_directory_flags",
                              "test_tree_content_and_metadata_unchanged",
                              "test_directory_replaced_by_symlink_race_is_not_followed",
                              "test_directory_identity_race_is_incomplete",
                              "test_cross_filesystem_is_not_opened_or_counted"}, names)


class RuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts import workspace_inventory
        cls.inventory = workspace_inventory
        if not cls.inventory._primitives_available():
            raise unittest.SkipTest("requires macOS/Linux safe descriptor primitives")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="v1fixture-", dir=os.path.realpath(tempfile.gettempdir()))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "fixture"
        self.root.mkdir()

    def put(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic fixture only")
        return path

    def cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = self.inventory.main(args)
            except SystemExit as error:
                code = error.code
        return code, out.getvalue(), err.getvalue()

    def test_helper_schema_version_is_exactly_1_0(self):
        # Deliberately fails while Main's helper still emits 0.1. No compatibility bypass.
        self.assertEqual(self.inventory.SCHEMA_VERSION, "1.0")
        check_report(self.inventory.audit(self.root))

    def test_representative_report_and_cli_exit_semantics(self):
        self.put("build/opaque.unrecognized")
        for flags, expected in [([], 0), (["--max-depth", "0"], 1), (["--max-entries", "1"], 1)]:
            code, out, err = self.cli(["--root", str(self.root)] + flags)
            self.assertEqual(code, expected)
            report = json.loads(out)  # rejects a second document or progress text
            check_report(report)
            self.assertEqual(out.count("\n"), 1)
            self.assertEqual(report["complete"], expected == 0)
            self.assertIs(report["safety_approval"], False)
            self.assertEqual(bool(err), expected == 1)
        code, out, err = self.cli(["--root", str(self.root / "missing\n樣本")])
        self.assertEqual(code, 1)
        check_report(json.loads(out))
        self.assertNotIn(str(self.root), err)
        self.assertNotIn("樣本", err)

    def test_invalid_arguments_help_and_no_execute(self):
        for args in [[], ["--root", str(self.root), "--execute"],
                     ["--root", str(self.root), "--exclude", "private"],
                     ["--root", str(self.root), "--max-entries", "10001"],
                     ["--root", str(self.root), "--max-depth", "33"],
                     ["--root", str(self.root), "--max-entries", "0"],
                     ["--root", str(self.root), "--max-depth", "-1"],
                     ["--root", str(self.root), "--max-depth", "nan"]]:
            code, out, err = self.cli(args)
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertTrue(err)
        code, out, err = self.cli(["--help"])
        self.assertEqual((code, out), (0, ""))
        for flag in ["--root", "--max-entries", "--max-depth"]:
            self.assertIn(flag, err)

    def test_api_bounds_rejected_before_open(self):
        with mock.patch.object(self.inventory, "_open_root", side_effect=AssertionError("no root open")):
            for key, values in [("max_entries", [0, -1, 10001, 10**50, True, 1.0, "1", None]),
                                ("max_depth", [-1, 33, 10**50, True, 1.0, "1", None])]:
                for value in values:
                    with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                        self.inventory.audit(self.root, **{key: value})
        report = self.inventory.audit(self.root, max_entries=10000, max_depth=32)
        self.assertEqual(report["limits"], {"max_entries": 10000, "max_depth": 32})

    def test_unknown_suffix_and_derived_looking_authored_files(self):
        expected = {"opaque.unrecognized": ("UNKNOWN", "retain"),
                    "build/opaque.unrecognized": ("REVIEW_GENERATED", "review_only"),
                    "build/generated.min.js": ("SOURCE", "retain"),
                    "dist/compiled.py": ("SOURCE", "retain"),
                    "cache/generated-guide.pdf": ("SOURCE", "retain"),
                    "build/calculated.xlsx": ("SOURCE", "retain"),
                    "dist/backup.tar.gz": ("REQUIRED-RECOVERY", "retain"),
                    "cache/config.json": ("ACTIVE", "retain")}
        for name in expected:
            self.put(name)
        report = self.inventory.audit(self.root)
        entries = {e["path"]: e for e in report["entries"]}
        for name, pair in expected.items():
            self.assertEqual((entries[name]["classification"], entries[name]["proposedAction"]), pair)
        check_report(report)

    def test_cli_escapes_non_ascii_and_control_names(self):
        names = ['樣本\n\t\r\x1b"\\.opaque', "cache/樣本\n.unrecognized"]
        for name in names:
            self.put(name)
        code, out, err = self.cli(["--root", str(self.root)])
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.isascii())
        self.assertEqual(out.count("\n"), 1)
        self.assertNotIn("\x1b", out)
        self.assertIn("\\u001b", out)
        report = json.loads(out)
        self.assertTrue(set(names) <= {e["path"] for e in report["entries"]})
        check_report(report)

    def test_special_file_and_symlink_race_never_open_bodies(self):
        inv = self.inventory
        os.mkfifo(self.root / "pipe\n樣本")
        (self.root / "sub").mkdir()
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "not_inventory").write_bytes(b"synthetic outside sentinel")
        real_open = os.open
        def guarded_open(path, flags, *args, **kwargs):
            self.assertTrue(flags & os.O_DIRECTORY)
            self.assertTrue(flags & os.O_NOFOLLOW)
            self.assertTrue(flags & os.O_CLOEXEC)
            self.assertFalse(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
            if path == "sub":
                (self.root / "sub").rmdir()
                (self.root / "sub").symlink_to(outside, target_is_directory=True)
            self.assertNotEqual(path, "pipe\n樣本")
            fd = real_open(path, flags, *args, **kwargs)
            self.assertTrue(stat.S_ISDIR(os.fstat(fd).st_mode))
            return fd
        with mock.patch.object(inv, "_primitives_available", return_value=True), \
                mock.patch.object(inv.os, "open", side_effect=guarded_open), \
                mock.patch("builtins.open", side_effect=AssertionError("no body open")), \
                mock.patch.object(inv.os, "readlink", side_effect=AssertionError("no link target read")):
            code, out, err = self.cli(["--root", str(self.root)])
        self.assertEqual(code, 1)
        report = json.loads(out)
        self.assertEqual({e["path"] for e in report["entries"]}, {"sub", "pipe\n樣本"})
        self.assertEqual({i["code"] for i in report["issues"]}, {"special_file_skipped", "directory_open_error"})
        for raw in [str(self.root), "pipe", "樣本", "outside", "sub"]:
            self.assertNotIn(raw, err)
        check_report(report)

    def test_exception_messages_never_leak_to_stderr(self):
        raw = "synthetic-target-樣本\n\x1b"
        with mock.patch.object(self.inventory, "audit", side_effect=OSError(errno.EACCES, raw, raw)):
            code, out, err = self.cli(["--root", str(self.root)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("PermissionError", err)
        self.assertNotIn(raw, err)
        self.assertNotIn(str(self.root), err)


if __name__ == "__main__":
    unittest.main()
