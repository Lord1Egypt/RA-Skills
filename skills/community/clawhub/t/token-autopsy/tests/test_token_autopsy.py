"""Comprehensive unittest suite for hardfence skill 01: token-autopsy (29 tests)."""

from __future__ import annotations

import ast
import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
REPO_ROOT = SKILL_DIR.parent.parent
for _p in (str(REPO_ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import autopsy_cli
import ignore_patcher
import log_parsers
import read_guard_hook
import snowball_math

FIXTURE_SESSION = SKILL_DIR / "fixtures" / "bleeding_session.jsonl"
FIXTURE_LARGE_PY = SKILL_DIR / "fixtures" / "sample_large_module.py"
CLI_SCRIPT = SCRIPTS_DIR / "autopsy_cli.py"

FORBIDDEN_NET_MODULES = frozenset({
    "urllib",
    "socket",
    "http",
    "ftplib",
    "smtplib",
    "ssl",
    "xmlrpc",
    "requests",
    "httpx",
    "aiohttp",
    "websockets",
    "paramiko",
})


class TestLogParsers(unittest.TestCase):
    def test_01_parse_claude_code_fixture_session(self) -> None:
        session = log_parsers.parse_jsonl_session(FIXTURE_SESSION)
        self.assertEqual(session.session_id, "sess_acme_payments_bleeding_01")
        self.assertEqual(len(session.turns), 32)
        self.assertEqual(session.model, "claude-opus-4-6")

        waste_categories = [
            inj.category
            for t in session.turns
            for inj in t.injections
            if inj.is_waste
        ]
        self.assertIn("lockfile", waste_categories)
        self.assertIn("sourcemap", waste_categories)
        self.assertEqual(waste_categories.count("test_log"), 2)

    def test_02_parse_codex_jsonl_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "codex_session.jsonl"
            records = [
                {
                    "type": "session_meta",
                    "session_id": "codex_sess_01",
                    "payload": {"model": "gpt-5-codex"},
                },
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 3000,
                                "cached_input_tokens": 0,
                                "output_tokens": 500,
                            }
                        },
                    },
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "function_call",
                        "call_id": "call_1",
                        "name": "read_file",
                        "arguments": json.dumps({"file_path": "/repo/package-lock.json"}),
                    },
                },
                {
                    "type": "response_item",
                    "payload": {
                        "type": "function_call_output",
                        "call_id": "call_1",
                        "output": "x" * 40_000,
                    },
                },
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {
                            "last_token_usage": {
                                "input_tokens": 1200,
                                "cached_input_tokens": 13500,
                                "output_tokens": 400,
                            }
                        },
                    },
                },
            ]
            with log_path.open("w", encoding="utf-8") as fh:
                for rec in records:
                    fh.write(json.dumps(rec) + "\n")

            sess = log_parsers.parse_jsonl_session(log_path)
            self.assertEqual(sess.source, "codex")
            self.assertEqual(len(sess.turns), 2)
            self.assertEqual(sess.model, "gpt-5-codex")
            injs = [inj for t in sess.turns for inj in t.injections]
            self.assertEqual(len(injs), 1)
            self.assertEqual(injs[0].category, "lockfile")
            self.assertTrue(injs[0].is_waste)

    def test_03_parse_malformed_jsonl_lines_tolerant(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "corrupt.jsonl"
            p.write_text(
                "\n{broken json\n[1, 2, 3]\n"
                + json.dumps({"model": "claude-sonnet-4", "usage": {"input_tokens": 1000, "output_tokens": 200}})
                + "\nnot-json-at-all\n",
                encoding="utf-8",
            )
            sess = log_parsers.parse_jsonl_session(p)
            self.assertEqual(len(sess.turns), 1)
            self.assertEqual(sess.turns[0].input_tokens, 1000)

    def test_04_parse_cursor_vscdb_readonly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "state.vscdb"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE ItemTable (key TEXT PRIMARY KEY, value TEXT)")
            composer_payload = {
                "allComposers": [
                    {
                        "composerId": "comp-abc-123",
                        "model": "claude-sonnet-4",
                        "bubbles": [
                            {"role": "user", "text": "Fix payment retry bug " * 40},
                            {"role": "assistant", "text": "Here is the patched logic " * 80},
                        ],
                    }
                ]
            }
            conn.execute(
                "INSERT INTO ItemTable (key, value) VALUES (?, ?)",
                ("composer.composerData", json.dumps(composer_payload)),
            )
            conn.commit()
            conn.close()

            mtime_before = db_path.stat().st_mtime
            sessions = log_parsers.parse_cursor_vscdb(db_path)
            mtime_after = db_path.stat().st_mtime
            self.assertEqual(len(sessions), 1)
            self.assertEqual(sessions[0].source, "cursor_vscdb")
            self.assertEqual(len(sessions[0].turns), 2)
            self.assertEqual(mtime_before, mtime_after)

    def test_05_discover_sessions_filters_by_days(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            proj_dir = fake_home / ".claude" / "projects" / "demo-proj"
            proj_dir.mkdir(parents=True)

            recent = proj_dir / "recent.jsonl"
            old = proj_dir / "old.jsonl"
            sample_line = json.dumps({"model": "claude-sonnet-4", "usage": {"input_tokens": 500, "output_tokens": 100}}) + "\n"
            recent.write_text(sample_line, encoding="utf-8")
            old.write_text(sample_line, encoding="utf-8")

            old_ts = time.time() - 30 * 86400
            os.utime(old, (old_ts, old_ts))

            found = log_parsers.discover_sessions(days=7, home=fake_home, include_cursor=False)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0].session_id, "recent")

    def test_06_workspace_entropy_fallback_respects_claudeignore(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "node_modules" / "pkg").mkdir(parents=True)
            (root / "node_modules" / "pkg" / "index.js").write_text("a" * 20_000, encoding="utf-8")
            (root / "pnpm-lock.yaml").write_text("lock: 1\n" * 4000, encoding="utf-8")
            (root / "app.js.map").write_text("{}" * 5000, encoding="utf-8")
            (root / "big_dump.json").write_text("{" + '"a":1,' * 20_000 + '"z":0}', encoding="utf-8")

            report_before = log_parsers.analyze_workspace_entropy(root)
            self.assertFalse(report_before.has_claudeignore)
            unignored_before = [f for f in report_before.findings if not f.ignored]
            self.assertGreaterEqual(len(unignored_before), 4)

            (root / ".claudeignore").write_text("node_modules/\npnpm-lock.yaml\n*.map\n", encoding="utf-8")
            report_after = log_parsers.analyze_workspace_entropy(root)
            self.assertTrue(report_after.has_claudeignore)
            unignored_paths = {f.path for f in report_after.findings if not f.ignored}
            self.assertNotIn("node_modules/", unignored_paths)
            self.assertNotIn("pnpm-lock.yaml", unignored_paths)
            self.assertIn("big_dump.json", unignored_paths)


class TestSnowballMath(unittest.TestCase):
    def test_07_model_pricing_resolution(self) -> None:
        self.assertAlmostEqual(snowball_math.resolve_pricing("claude-opus-4-6").input_per_m, 15.0)
        self.assertAlmostEqual(snowball_math.resolve_pricing("claude-sonnet-4-5").cache_read_per_m, 0.30)
        self.assertAlmostEqual(snowball_math.resolve_pricing("claude-3-5-haiku").input_per_m, 0.80)
        self.assertAlmostEqual(snowball_math.resolve_pricing("gpt-5-codex").input_per_m, 1.25)
        self.assertAlmostEqual(snowball_math.resolve_pricing("gpt-4o").input_per_m, 2.50)
        self.assertAlmostEqual(snowball_math.resolve_pricing("gemini-2.5-pro").input_per_m, 1.25)
        self.assertAlmostEqual(snowball_math.resolve_pricing("gemini-2.5-flash").input_per_m, 0.30)
        self.assertEqual(snowball_math.resolve_pricing("unknown-custom-model").name, "claude-sonnet-4")

    def test_08_snowball_math_exact_replay_without_compaction(self) -> None:
        # 5 turns (0..4), injection at turn 1 => replays on turns 2, 3, 4 (3 replays)
        turns = [
            log_parsers.TurnRecord(turn_index=i, model="claude-sonnet-4", input_tokens=1000, cache_read_tokens=50_000 if i > 0 else 0)
            for i in range(5)
        ]
        inj = log_parsers.ToolInjection(
            turn_index=1,
            tool_name="Read",
            target="pnpm-lock.yaml",
            command_or_arg="pnpm-lock.yaml",
            payload_bytes=40_000,
            estimated_tokens=10_000,
            category="lockfile",
            is_waste=True,
        )
        replays, sb_tokens, sb_cost = snowball_math.compute_injection_snowball(inj, turns, set(), set())
        self.assertEqual(replays, 3)
        self.assertEqual(sb_tokens, 40_000)
        # Initial 10k @ input $3/M ($0.03) + 3 replays @ cache_read $0.30/M ($0.009) = $0.039
        self.assertAlmostEqual(sb_cost, 0.039, places=6)

    def test_09_snowball_math_stops_at_compaction_boundary(self) -> None:
        turns = [
            log_parsers.TurnRecord(turn_index=i, model="claude-sonnet-4", input_tokens=1000, cache_read_tokens=40_000)
            for i in range(10)
        ]
        inj = log_parsers.ToolInjection(
            turn_index=1,
            tool_name="Read",
            target="pnpm-lock.yaml",
            command_or_arg="pnpm-lock.yaml",
            payload_bytes=40_000,
            estimated_tokens=10_000,
            category="lockfile",
            is_waste=True,
        )
        # Compaction at turn 5 => replays only on turns 2, 3, 4 (3 replays instead of 8)
        replays, sb_tokens, _cost = snowball_math.compute_injection_snowball(inj, turns, {5}, set())
        self.assertEqual(replays, 3)
        self.assertEqual(sb_tokens, 40_000)

    def test_10_snowball_math_amplifies_on_cache_collapse(self) -> None:
        turns = [
            log_parsers.TurnRecord(turn_index=i, model="claude-opus-4", input_tokens=1000, cache_read_tokens=50_000)
            for i in range(5)
        ]
        turns[3].cache_creation_tokens = 40_000
        inj = log_parsers.ToolInjection(
            turn_index=0,
            tool_name="Read",
            target="dist/bundle.js.map",
            command_or_arg="dist/bundle.js.map",
            payload_bytes=80_000,
            estimated_tokens=20_000,
            category="sourcemap",
            is_waste=True,
        )
        _, _, normal_cost = snowball_math.compute_injection_snowball(inj, turns, set(), set())
        _, _, collapse_cost = snowball_math.compute_injection_snowball(inj, turns, set(), {3})
        self.assertGreater(collapse_cost, normal_cost + 0.30)

    def test_11_cache_collapse_detection_threshold(self) -> None:
        sess = log_parsers.SessionRecord(
            session_id="s1",
            source="jsonl",
            source_path="s1.jsonl",
            turns=[
                log_parsers.TurnRecord(0, model="claude-sonnet-4", input_tokens=1000, cache_read_tokens=50_000),
                # 30% drop -> NOT a collapse
                log_parsers.TurnRecord(1, model="claude-sonnet-4", input_tokens=1000, cache_read_tokens=35_000),
                # >50% drop (35k -> 10k) -> COLLAPSE
                log_parsers.TurnRecord(2, model="claude-sonnet-4", input_tokens=25_000, cache_read_tokens=10_000),
                # Compaction -> excluded from cache collapse
                log_parsers.TurnRecord(3, model="claude-sonnet-4", input_tokens=2000, cache_read_tokens=2000, is_compaction=True),
            ],
        )
        collapses = snowball_math.detect_cache_collapses(sess)
        self.assertEqual(len(collapses), 1)
        self.assertEqual(collapses[0].turn_index, 2)
        self.assertGreater(collapses[0].drop_ratio, 0.5)

    def test_12_compaction_detection_explicit_and_implicit(self) -> None:
        sess = log_parsers.SessionRecord(
            session_id="s2",
            source="jsonl",
            source_path="s2.jsonl",
            turns=[
                log_parsers.TurnRecord(0, model="claude-sonnet-4", input_tokens=5_000, cache_read_tokens=60_000),
                # Implicit >55% drop from 65k -> 15k
                log_parsers.TurnRecord(1, model="claude-sonnet-4", input_tokens=5_000, cache_read_tokens=10_000),
                log_parsers.TurnRecord(2, model="claude-sonnet-4", input_tokens=2_000, cache_read_tokens=16_000),
                # Explicit compaction
                log_parsers.TurnRecord(3, model="claude-sonnet-4", input_tokens=2_000, cache_read_tokens=14_000, is_compaction=True),
            ],
        )
        comps = snowball_math.detect_compactions(sess)
        self.assertEqual([c.turn_index for c in comps], [1, 3])


class TestIgnorePatcher(unittest.TestCase):
    def test_13_ignore_patcher_detects_all_bloat_types(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for d in ("node_modules", "dist", "build", "storybook-static", ".next", "target", "__pycache__"):
                (root / d).mkdir()
                (root / d / "dummy.txt").write_text("x" * 500, encoding="utf-8")
            (root / "pnpm-lock.yaml").write_text("lock\n" * 200, encoding="utf-8")
            (root / "package-lock.json").write_text("{}" * 200, encoding="utf-8")
            (root / "yarn.lock").write_text("yarn\n" * 200, encoding="utf-8")
            (root / "app.js.map").write_text("map" * 200, encoding="utf-8")
            (root / "large.svg").write_text("<svg>" + "A" * 110_000 + "</svg>", encoding="utf-8")
            (root / "huge.json").write_text("[" + "1," * 60_000 + "0]", encoding="utf-8")
            (root / "vendor.min.js").write_text("var a=1;" * 200, encoding="utf-8")

            detected = ignore_patcher.scan_workspace_bloat(root)
            patterns = {d.pattern for d in detected}
            for expected in (
                "node_modules/",
                "dist/",
                "build/",
                "storybook-static/",
                ".next/",
                "target/",
                "__pycache__/",
                "pnpm-lock.yaml",
                "package-lock.json",
                "yarn.lock",
                "*.map",
                "*.min.js",
                "large.svg",
                "huge.json",
            ):
                self.assertIn(expected, patterns)

    def test_14_ignore_patcher_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pnpm-lock.yaml").write_text("lock\n" * 100, encoding="utf-8")
            report = ignore_patcher.patch_ignore_files(root, dry_run=True)
            self.assertTrue(report.dry_run)
            self.assertFalse((root / ".claudeignore").exists())
            self.assertFalse((root / ".cursorignore").exists())
            self.assertTrue(all(not p.written for p in report.plans))
            self.assertTrue(all("pnpm-lock.yaml" in p.added_rules for p in report.plans))

    def test_15_ignore_patcher_lossless_append_and_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "node_modules").mkdir()
            (root / "pnpm-lock.yaml").write_text("lock\n" * 100, encoding="utf-8")
            (root / "bundle.js.map").write_text("map" * 100, encoding="utf-8")

            existing_text = "# My custom project rules\nsecrets/\nnode_modules/\n"
            (root / ".claudeignore").write_text(existing_text, encoding="utf-8")

            report = ignore_patcher.patch_ignore_files(root, dry_run=False)
            claude_content = (root / ".claudeignore").read_text(encoding="utf-8")
            cursor_content = (root / ".cursorignore").read_text(encoding="utf-8")

            # Existing rules preserved verbatim
            self.assertTrue(claude_content.startswith(existing_text))
            # node_modules/ NOT duplicated
            self.assertEqual(claude_content.count("node_modules/"), 1)
            # Missing rules appended
            self.assertIn("pnpm-lock.yaml", claude_content)
            self.assertIn("*.map", claude_content)
            # .cursorignore also created with all rules
            self.assertIn("node_modules/", cursor_content)
            self.assertIn("pnpm-lock.yaml", cursor_content)
            self.assertTrue(all(p.written for p in report.plans))

    def test_16_ignore_patcher_idempotent_second_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pnpm-lock.yaml").write_text("lock\n" * 50, encoding="utf-8")

            first = ignore_patcher.patch_ignore_files(root, dry_run=False)
            self.assertTrue(all(p.written for p in first.plans))
            snapshot = (root / ".claudeignore").read_text(encoding="utf-8")

            second = ignore_patcher.patch_ignore_files(root, dry_run=False)
            self.assertTrue(all(not p.written and not p.added_rules for p in second.plans))
            self.assertEqual((root / ".claudeignore").read_text(encoding="utf-8"), snapshot)


class TestReadGuardHook(unittest.TestCase):
    def test_17_read_guard_blocks_large_python_with_ast_skeleton(self) -> None:
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(FIXTURE_LARGE_PY)}})
        err = io.StringIO()
        with redirect_stderr(err):
            code = read_guard_hook.run_hook(raw_text=payload)
        output = err.getvalue()
        self.assertEqual(code, 2)
        self.assertIn("BLOCKED full Read", output)
        self.assertIn("class RiskScoringEngine [L", output)
        self.assertIn("def evaluate_intent(", output)
        self.assertIn("offset", output)
        self.assertIn("limit", output)
        # Strictly < 500 tokens (~2000 chars)
        self.assertLess(len(output), 2_000)

    def test_18_read_guard_allows_sliced_large_python(self) -> None:
        payload = json.dumps({
            "tool_name": "Read",
            "tool_input": {"file_path": str(FIXTURE_LARGE_PY), "offset": 45, "limit": 80},
        })
        out = io.StringIO()
        with redirect_stdout(out):
            code = read_guard_hook.run_hook(raw_text=payload)
        self.assertEqual(code, 0)

    def test_19_read_guard_allows_small_normal_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            small_py = Path(tmp) / "helper.py"
            small_py.write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
            payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(small_py)}})
            code = read_guard_hook.run_hook(raw_text=payload)
            self.assertEqual(code, 0)

    def test_20_read_guard_blocks_lockfile_sourcemap_minified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for fname, body in (
                ("pnpm-lock.yaml", "lockfileVersion: '9.0'\n" * 40),
                ("bundle.js.map", '{"version":3,"mappings":"AAAA"}' * 30),
                ("vendor.min.js", "function a(){return 1}" * 50),
            ):
                fp = Path(tmp) / fname
                fp.write_text(body, encoding="utf-8")
                payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(fp)}})
                err = io.StringIO()
                with redirect_stderr(err):
                    code = read_guard_hook.run_hook(raw_text=payload)
                self.assertEqual(code, 2, f"Expected Exit 2 for {fname}")
                self.assertIn("BLOCKED", err.getvalue())

    def test_21_read_guard_regex_skeleton_ts_go_rust(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ts_file = Path(tmp) / "service.ts"
            ts_file.write_text(
                "export class PaymentService {\n"
                "  async authorize(id: string) {\n"
                "    return id;\n"
                "  }\n"
                "}\n"
                "export function formatAmount(n: number) {\n"
                "  return String(n);\n"
                "}\n"
                + ("// padding comment line\n" * 1600),
                encoding="utf-8",
            )
            go_file = Path(tmp) / "worker.go"
            go_file.write_text(
                "package main\n"
                "type Ledger struct {\n  ID string\n}\n"
                "func (l *Ledger) Post(amount int) error {\n  return nil\n}\n"
                + ("// go padding\n" * 2600),
                encoding="utf-8",
            )
            rs_file = Path(tmp) / "engine.rs"
            rs_file.write_text(
                "pub struct RiskEngine {\n  limit: u64,\n}\n"
                "pub async fn score_tx(id: &str) -> u32 {\n  42\n}\n"
                + ("// rust padding\n" * 2400),
                encoding="utf-8",
            )

            for fp, expected_sym in (
                (ts_file, "class PaymentService [L1-L5]"),
                (go_file, "func (l *Ledger) Post(amount int) [L5-L7]"),
                (rs_file, "fn score_tx(id: &str) [L4-L6]"),
            ):
                payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(fp)}})
                err = io.StringIO()
                with redirect_stderr(err):
                    code = read_guard_hook.run_hook(raw_text=payload)
                self.assertEqual(code, 2)
                self.assertIn(expected_sym, err.getvalue())

    def test_22_read_guard_env_max_bytes_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mod = Path(tmp) / "medium.py"
            mod.write_text("def compute_tax(x: float) -> float:\n    return x * 0.1\n" + ("# pad\n" * 200), encoding="utf-8")
            payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(mod)}})
            with mock.patch.dict(os.environ, {"HARDFENCE_MAX_READ_BYTES": "512"}):
                err = io.StringIO()
                with redirect_stderr(err):
                    code = read_guard_hook.run_hook(raw_text=payload)
                self.assertEqual(code, 2)
                self.assertIn("def compute_tax(x) [L1-L2]", err.getvalue())

    def test_23_read_guard_bypass_env_allows_exit_0(self) -> None:
        payload = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(FIXTURE_LARGE_PY)}})
        with mock.patch.dict(os.environ, {"HARDFENCE_BYPASS": "1"}):
            out = io.StringIO()
            with redirect_stdout(out):
                code = read_guard_hook.run_hook(raw_text=payload)
            self.assertEqual(code, 0)
            self.assertIn("HARDFENCE_BYPASS=1", out.getvalue())

    def test_24_read_guard_non_read_tool_and_malformed_json_fail_open(self) -> None:
        bash_payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls -la"}})
        self.assertEqual(read_guard_hook.run_hook(raw_text=bash_payload), 0)
        self.assertEqual(read_guard_hook.run_hook(raw_text="{invalid json"), 0)
        self.assertEqual(read_guard_hook.run_hook(raw_text=""), 0)


class TestCLIEndToEndAndCompliance(unittest.TestCase):
    def test_25_privacy_path_masking_default_vs_full_path(self) -> None:
        proc_masked = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--demo", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        data_masked = json.loads(proc_masked.stdout)
        top_target_masked = data_masked["autopsy"]["top_vampires"][0]["target"]
        self.assertNotIn("acme-payments-api", top_target_masked)
        self.assertIn("ac***pi", top_target_masked)
        self.assertTrue(top_target_masked.endswith("pnpm-lock.yaml"))

        proc_full = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--demo", "--json", "--full-path"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        data_full = json.loads(proc_full.stdout)
        top_target_full = data_full["autopsy"]["top_vampires"][0]["target"]
        self.assertIn("acme-payments-api", top_target_full)

    def test_26_cli_demo_end_to_end_text_and_json(self) -> None:
        proc_txt = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--demo", "--no-color"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        self.assertEqual(proc_txt.returncode, 0)
        self.assertIn("HARDFENCE // TOKEN AUTOPSY", proc_txt.stdout)
        self.assertIn("WASTE RATIO", proc_txt.stdout)
        self.assertIn("CACHE MISS", proc_txt.stdout)
        self.assertIn("COMPACTION", proc_txt.stdout)
        self.assertIn("Est. Monthly Savings", proc_txt.stdout)

        proc_json = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--demo", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        parsed = json.loads(proc_json.stdout)
        self.assertEqual(parsed["mode"], "demo")
        self.assertEqual(parsed["autopsy"]["total_turns"], 32)
        self.assertEqual(parsed["autopsy"]["cache_collapse_count"], 1)
        self.assertEqual(parsed["autopsy"]["compaction_count"], 1)
        self.assertEqual(parsed["autopsy"]["top_vampires"][0]["category"], "lockfile")
        self.assertTrue(parsed["read_guard_preview"]["blocked"])
        self.assertEqual(parsed["read_guard_preview"]["exit_code"], 2)

    def test_27_cli_path_dir_entropy_and_fix_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "dist").mkdir()
            (root / "dist" / "app.js").write_text("console.log(1);" * 500, encoding="utf-8")
            (root / "pnpm-lock.yaml").write_text("lock\n" * 500, encoding="utf-8")

            proc = subprocess.run(
                [sys.executable, str(CLI_SCRIPT), "--path", str(root), "--fix", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["mode"], "workspace_entropy")
            self.assertTrue((root / ".claudeignore").is_file())
            self.assertTrue((root / ".cursorignore").is_file())
            self.assertIn("dist/", (root / ".claudeignore").read_text(encoding="utf-8"))
            self.assertIn("pnpm-lock.yaml", (root / ".cursorignore").read_text(encoding="utf-8"))

    def test_28_cli_hook_submode_end_to_end_exit_2_and_0(self) -> None:
        blocked_in = json.dumps({"tool_name": "Read", "tool_input": {"file_path": str(FIXTURE_LARGE_PY)}})
        proc_block = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--hook"],
            input=blocked_in,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc_block.returncode, 2)
        self.assertIn("AST/Symbol Skeleton", proc_block.stderr)

        allowed_in = json.dumps({
            "tool_name": "Read",
            "tool_input": {"file_path": str(FIXTURE_LARGE_PY), "offset": 1, "limit": 60},
        })
        proc_allow = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--hook"],
            input=allowed_in,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc_allow.returncode, 0)

    def test_29_zero_network_imports_ast_audit(self) -> None:
        py_files = list(SKILL_DIR.rglob("*.py"))
        self.assertGreaterEqual(len(py_files), 6)
        for py_file in py_files:
            tree = ast.parse(py_file.read_text(encoding="utf-8", errors="replace"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        self.assertNotIn(top, FORBIDDEN_NET_MODULES, f"Forbidden import {alias.name} in {py_file}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    self.assertNotIn(top, FORBIDDEN_NET_MODULES, f"Forbidden from-import {node.module} in {py_file}")


if __name__ == "__main__":
    unittest.main()
