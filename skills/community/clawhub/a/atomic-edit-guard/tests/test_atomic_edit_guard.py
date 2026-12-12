"""Comprehensive unit & integration test suite for Skill 04: atomic-edit-guard."""

from __future__ import annotations

import ast
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_ROOT.parent.parent
for _p in (str(REPO_ROOT), str(SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fixtures.race_simulator import run_race_demo
from scripts.cas_hook import handle_post_read, handle_pre_write
from scripts.flock_ledger import (
    ExclusiveFileLock,
    LeaseLedger,
    LockTimeoutError,
    check_and_update_lease,
    compute_file_sha256,
    compute_text_sha256,
    load_blob_text,
    record_read_lease,
)
from scripts.shadow_ring import list_timeline, snapshot_before_write, undo_steps
from scripts.template_armor import check_template_armor, is_sacred_config, sacred_category

CLI_PATH = SKILL_ROOT / "scripts" / "atomic_cli.py"
FORBIDDEN_NETWORK_MODULES = {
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
}


class TestFlockAndLedger(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="hardfence_test_ledger_")
        self.ws = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_01_exclusive_lock_acquire_and_timeout(self) -> None:
        lock_file = self.ws / ".hardfence" / "unit.lock"
        with ExclusiveFileLock(lock_file, timeout=1.0):
            # A child process trying to lock the same file must time out quickly
            probe = "\n".join(
                [
                    "import sys",
                    f"sys.path.insert(0, {str(SKILL_ROOT)!r})",
                    "from scripts.flock_ledger import ExclusiveFileLock, LockTimeoutError",
                    f"lock = ExclusiveFileLock({str(lock_file)!r}, timeout=0.12, poll_interval=0.01)",
                    "try:",
                    "    lock.acquire()",
                    "    sys.exit(0)",
                    "except LockTimeoutError:",
                    "    sys.exit(42)",
                ]
            )
            res = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 42, msg=res.stderr)

        # Once released, acquiring again succeeds immediately
        with ExclusiveFileLock(lock_file, timeout=0.5):
            self.assertTrue(lock_file.exists())

    def test_02_exclusive_lock_multiprocess_mutual_exclusion(self) -> None:
        lock_file = self.ws / ".hardfence" / "counter.lock"
        counter_file = self.ws / "counter.txt"
        counter_file.write_text("0", encoding="utf-8")

        worker = "\n".join(
            [
                "import sys",
                "from pathlib import Path",
                f"sys.path.insert(0, {str(SKILL_ROOT)!r})",
                "from scripts.flock_ledger import ExclusiveFileLock",
                f"lf = Path({str(lock_file)!r})",
                f"cf = Path({str(counter_file)!r})",
                "for _ in range(15):",
                "    with ExclusiveFileLock(lf, timeout=5.0):",
                "        n = int(cf.read_text(encoding='utf-8'))",
                "        cf.write_text(str(n + 1), encoding='utf-8')",
            ]
        )
        procs = [subprocess.Popen([sys.executable, "-c", worker]) for _ in range(3)]
        for p in procs:
            self.assertEqual(p.wait(timeout=10), 0)
        self.assertEqual(int(counter_file.read_text(encoding="utf-8")), 45)

    def test_03_sqlite_wal_mode_enabled(self) -> None:
        ledger = LeaseLedger(self.ws)
        self.assertEqual(ledger.get_journal_mode(), "wal")
        self.assertTrue((self.ws / ".hardfence" / "ledger.db").is_file())

    def test_04_record_read_lease_and_base_blob_cache(self) -> None:
        target = self.ws / "app.py"
        text = "print('hello hardfence')\n"
        target.write_text(text, encoding="utf-8")
        sha = compute_file_sha256(target)
        assert sha is not None

        lease = record_read_lease(
            "agent-alpha",
            target,
            sha,
            workspace=self.ws,
            base_bytes=text.encode("utf-8"),
        )
        self.assertEqual(lease["sha256"], sha)
        self.assertEqual(load_blob_text(self.ws, sha), text)

    def test_05_check_and_update_lease_allows_matching_hash(self) -> None:
        target = self.ws / "service.py"
        v1 = "VALUE = 1\n"
        v2 = "VALUE = 2\n"
        target.write_text(v1, encoding="utf-8")
        h1 = compute_text_sha256(v1)
        h2 = compute_text_sha256(v2)

        record_read_lease("agent-a", target, h1, workspace=self.ws)
        res = check_and_update_lease("agent-a", target, h1, new_sha256=h2, workspace=self.ws)
        self.assertFalse(res.stale)
        self.assertTrue(res.has_lease)
        self.assertEqual(res.committed_sha256, h2)
        self.assertEqual(res.last_writer, "agent-a")

    def test_06_check_and_update_lease_detects_concurrent_drift(self) -> None:
        target = self.ws / "handler.py"
        h0 = compute_text_sha256("v0\n")
        h1 = compute_text_sha256("v1\n")

        record_read_lease("agent-a", target, h0, workspace=self.ws)
        record_read_lease("agent-b", target, h0, workspace=self.ws)
        # Agent A writes h1
        res_a = check_and_update_lease("agent-a", target, h0, new_sha256=h1, workspace=self.ws)
        self.assertFalse(res_a.stale)
        # Agent B checks against disk h1 with stale lease h0
        res_b = check_and_update_lease("agent-b", target, h1, workspace=self.ws)
        self.assertTrue(res_b.stale)
        self.assertEqual(res_b.last_writer, "agent-a")
        self.assertEqual(res_b.expected_sha256, h0)
        self.assertEqual(res_b.current_disk_sha256, h1)
        self.assertIsNotNone(res_b.elapsed_seconds)

    def test_07_external_unknown_modification_detected(self) -> None:
        target = self.ws / "external.py"
        h0 = compute_text_sha256("orig\n")
        h_ext = compute_text_sha256("edited-in-vim\n")

        record_read_lease("agent-a", target, h0, workspace=self.ws)
        res = check_and_update_lease("agent-a", target, h_ext, workspace=self.ws)
        self.assertTrue(res.stale)
        self.assertEqual(res.last_writer, "external/unknown")

    def test_08_same_agent_sequential_edits_do_not_false_positive(self) -> None:
        target = self.ws / "seq.py"
        h0 = compute_text_sha256("step0\n")
        h1 = compute_text_sha256("step1\n")
        h2 = compute_text_sha256("step2\n")

        record_read_lease("agent-solo", target, h0, workspace=self.ws)
        r1 = check_and_update_lease("agent-solo", target, h0, new_sha256=h1, workspace=self.ws)
        self.assertFalse(r1.stale)
        r2 = check_and_update_lease("agent-solo", target, h1, new_sha256=h2, workspace=self.ws)
        self.assertFalse(r2.stale)
        self.assertEqual(r2.committed_sha256, h2)


class TestShadowRing(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="hardfence_test_ring_")
        self.ws = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_09_snapshot_zlib_content_addressed_dedup(self) -> None:
        f1 = self.ws / "a.txt"
        f2 = self.ws / "b.txt"
        payload = "duplicate payload content\n" * 20
        f1.write_text(payload, encoding="utf-8")
        f2.write_text(payload, encoding="utf-8")

        s1 = snapshot_before_write(f1, agent_id="agent-1", workspace=self.ws)
        s2 = snapshot_before_write(f2, agent_id="agent-2", workspace=self.ws)
        self.assertEqual(s1["blob_sha256"], s2["blob_sha256"])

        blobs = list((self.ws / ".hardfence" / "blobs").glob("*.zlib"))
        self.assertEqual(len(blobs), 1)

    def test_10_list_timeline_ordering_and_file_filter(self) -> None:
        fa = self.ws / "a.py"
        fb = self.ws / "b.py"
        fa.write_text("a1\n", encoding="utf-8")
        fb.write_text("b1\n", encoding="utf-8")

        snapshot_before_write(fa, agent_id="a1", reason="edit-a1", workspace=self.ws)
        snapshot_before_write(fb, agent_id="b1", reason="edit-b1", workspace=self.ws)
        snapshot_before_write(fa, agent_id="a2", reason="edit-a2", workspace=self.ws)

        all_tl = list_timeline(limit=10, workspace=self.ws)
        self.assertEqual([e["reason"] for e in all_tl], ["edit-a2", "edit-b1", "edit-a1"])

        only_a = list_timeline(limit=10, workspace=self.ws, file_path=fa)
        self.assertEqual([e["reason"] for e in only_a], ["edit-a2", "edit-a1"])

    def test_11_single_step_undo_restores_exact_bytes_fast(self) -> None:
        target = self.ws / "core.py"
        target.write_text("version_1 = True\n", encoding="utf-8")
        snapshot_before_write(target, agent_id="agent-1", workspace=self.ws)
        target.write_text("version_2 = 'broken'\n", encoding="utf-8")

        res = undo_steps(steps=1, workspace=self.ws)
        self.assertTrue(res["ok"])
        self.assertEqual(res["steps_reverted"], 1)
        self.assertEqual(target.read_text(encoding="utf-8"), "version_1 = True\n")
        limit_ms = 500.0 if os.name == "nt" else 50.0
        self.assertLess(res["elapsed_ms"], limit_ms)

    def test_12_multi_step_undo_across_same_and_multiple_files(self) -> None:
        f1 = self.ws / "one.py"
        f2 = self.ws / "two.py"
        f1.write_text("one-v0\n", encoding="utf-8")
        f2.write_text("two-v0\n", encoding="utf-8")

        snapshot_before_write(f1, agent_id="a", workspace=self.ws)
        f1.write_text("one-v1\n", encoding="utf-8")
        snapshot_before_write(f2, agent_id="b", workspace=self.ws)
        f2.write_text("two-v1\n", encoding="utf-8")
        snapshot_before_write(f1, agent_id="c", workspace=self.ws)
        f1.write_text("one-v2\n", encoding="utf-8")

        # Undo 3 steps reverts both files back to v0
        res = undo_steps(steps=3, workspace=self.ws)
        self.assertTrue(res["ok"])
        self.assertEqual(res["steps_reverted"], 3)
        self.assertEqual(f1.read_text(encoding="utf-8"), "one-v0\n")
        self.assertEqual(f2.read_text(encoding="utf-8"), "two-v0\n")

    def test_13_undo_newly_created_file_deletes_it_cleanly(self) -> None:
        new_file = self.ws / "brand_new.py"
        self.assertFalse(new_file.exists())
        snapshot_before_write(new_file, agent_id="creator", reason="create", workspace=self.ws)
        new_file.write_text("created = 1\n", encoding="utf-8")
        self.assertTrue(new_file.exists())

        res = undo_steps(steps=1, workspace=self.ws)
        self.assertTrue(res["ok"])
        self.assertFalse(new_file.exists())
        self.assertEqual(res["restored_files"][0]["action"], "deleted_new_file")

    def test_14_ring_capacity_eviction_and_blob_gc(self) -> None:
        target = self.ws / "ring.txt"
        for i in range(8):
            target.write_text(f"unique-content-{i}\n", encoding="utf-8")
            snapshot_before_write(target, agent_id="bot", reason=f"step-{i}", workspace=self.ws, max_entries=4)

        tl = list_timeline(limit=20, workspace=self.ws)
        self.assertEqual(len(tl), 4)
        self.assertEqual([e["reason"] for e in tl], ["step-7", "step-6", "step-5", "step-4"])
        blobs = list((self.ws / ".hardfence" / "blobs").glob("*.zlib"))
        self.assertEqual(len(blobs), 4)

    def test_15_zero_deadlock_undo_with_git_index_lock_and_untracked_junk(self) -> None:
        # Simulate a deadlocked Git repo + untracked garbage
        git_dir = self.ws / ".git"
        git_dir.mkdir(parents=True, exist_ok=True)
        index_lock = git_dir / "index.lock"
        index_lock.write_text("LOCKED", encoding="utf-8")
        junk = self.ws / "untracked_junk.dat"
        junk.write_text("junk-data", encoding="utf-8")

        target = self.ws / "module.py"
        target.write_text("good = True\n", encoding="utf-8")
        snapshot_before_write(target, agent_id="ai", workspace=self.ws)
        target.write_text("good = False\n", encoding="utf-8")

        res = undo_steps(steps=1, workspace=self.ws)
        self.assertTrue(res["ok"])
        self.assertEqual(target.read_text(encoding="utf-8"), "good = True\n")
        self.assertTrue(index_lock.exists())
        self.assertTrue(junk.exists())


class TestTemplateArmor(unittest.TestCase):
    def test_16_sacred_config_path_detection(self) -> None:
        self.assertEqual(sacred_category("/repo/.env"), "dotenv")
        self.assertEqual(sacred_category("/repo/.env.production"), "dotenv")
        self.assertEqual(
            sacred_category("/repo/.gitlab/merge_request_templates/Default.md"),
            "gitlab_mr_template",
        )
        self.assertEqual(
            sacred_category("/repo/.github/PULL_REQUEST_TEMPLATE.md"),
            "github_pr_template",
        )
        self.assertEqual(sacred_category("/repo/tsconfig.json"), "tsconfig")
        self.assertEqual(sacred_category("/repo/pyproject.toml"), "pyproject")
        self.assertFalse(is_sacred_config("/repo/src/utils/math.py"))

    def test_17_blocks_stripped_escaped_dollar_in_dotenv(self) -> None:
        old_env = "DB_HOST=localhost\nDB_PASS=sec\\$ret\\$99\nPORT=5432\n"
        new_env = "DB_HOST=localhost\nDB_PASS=sec$ret$99\nPORT=5432\n"
        res = check_template_armor(".env.production", old_env, new_env, tool_name="Edit")
        self.assertTrue(res.blocked)
        self.assertEqual(res.rule, "ESCAPED_DOLLAR_STRIPPED")
        self.assertEqual(res.details["old_escaped_dollars"], 2)
        self.assertEqual(res.details["new_escaped_dollars"], 0)

    def test_18_allows_dotenv_edit_preserving_escaped_dollars(self) -> None:
        old_env = "DB_HOST=localhost\nDB_PASS=sec\\$ret\\$99\nPORT=5432\n"
        new_env = "DB_HOST=127.0.0.1\nDB_PASS=sec\\$ret\\$99\nPORT=5432\n"
        res = check_template_armor(".env", old_env, new_env, tool_name="Write")
        self.assertFalse(res.blocked)

    def test_19_blocks_destructive_write_shrinking_over_40_percent(self) -> None:
        old_pyproject = (
            "[project]\nname = 'hardfence'\nversion = '1.0.0'\n"
            "description = 'Deterministic rails for coding agents'\n"
            "requires-python = '>=3.9'\n"
            "[tool.ruff]\nline-length = 100\n"
            "[tool.mypy]\nstrict = true\n"
        )
        new_pyproject = "[project]\nname = 'hardfence'\n"
        res = check_template_armor("pyproject.toml", old_pyproject, new_pyproject, tool_name="Write")
        self.assertTrue(res.blocked)
        self.assertEqual(res.rule, "DESTRUCTIVE_SHRINK")
        self.assertGreater(res.details["shrink_percent"], 40.0)

    def test_20_allows_moderate_write_and_targeted_edit_on_tsconfig(self) -> None:
        old_ts = json.dumps(
            {
                "compilerOptions": {
                    "target": "ES2022",
                    "module": "ESNext",
                    "strict": True,
                    "esModuleInterop": True,
                },
                "include": ["src/**/*"],
            },
            indent=2,
        )
        # Small shrink (<40%) via Write should pass
        new_ts = old_ts.replace('"esModuleInterop": true,\n', "")
        self.assertFalse(check_template_armor("tsconfig.json", old_ts, new_ts, tool_name="Write").blocked)
        # Targeted Edit is not blocked by full-file Write shrink rule
        self.assertFalse(check_template_armor("tsconfig.json", old_ts, '{"strict": true}', tool_name="Edit").blocked)


class TestCasHookAndCliIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="hardfence_test_hook_")
        self.ws = Path(self._tmp.name)
        self._prev_bypass = os.environ.pop("HARDFENCE_BYPASS", None)

    def tearDown(self) -> None:
        if self._prev_bypass is not None:
            os.environ["HARDFENCE_BYPASS"] = self._prev_bypass
        else:
            os.environ.pop("HARDFENCE_BYPASS", None)
        self._tmp.cleanup()

    def test_21_hook_read_then_edit_allow_exit_0(self) -> None:
        target = self.ws / "calc.py"
        target.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_read = handle_post_read(
                {"tool_name": "Read", "agent_id": "agent-1", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc_read, 0)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc_write = handle_pre_write(
                {
                    "tool_name": "Edit",
                    "agent_id": "agent-1",
                    "tool_input": {
                        "file_path": str(target),
                        "old_string": "return a + b",
                        "new_string": "return int(a) + int(b)",
                    },
                },
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc_write, 0)
        parsed = json.loads(buf2.getvalue())
        self.assertEqual(parsed["decision"], "allow")
        self.assertEqual(len(list_timeline(workspace=self.ws)), 1)

    def test_22_hook_cas_conflict_blocks_exit_2_with_unified_diff(self) -> None:
        target = self.ws / "payments.py"
        target.write_text("def pay(x):\n    return x\n", encoding="utf-8", newline="\n")

        with redirect_stdout(io.StringIO()):
            handle_post_read(
                {"tool_name": "Read", "agent_id": "agent-A", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
                as_json=True,
            )
            handle_post_read(
                {"tool_name": "Read", "agent_id": "agent-B", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
                as_json=True,
            )

        # Agent A edits and writes to disk
        new_a = "def pay(x):\n    assert x > 0\n    return x\n"
        with redirect_stdout(io.StringIO()):
            rc_a = handle_pre_write(
                {
                    "tool_name": "Write",
                    "agent_id": "agent-A",
                    "tool_input": {"file_path": str(target), "content": new_a},
                },
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc_a, 0)
        target.write_text(new_a, encoding="utf-8", newline="\n")

        # Agent B tries to write with stale read lease -> Exit 2 + unified diff
        out_b = io.StringIO()
        with redirect_stdout(out_b):
            rc_b = handle_pre_write(
                {
                    "tool_name": "Write",
                    "agent_id": "agent-B",
                    "tool_input": {"file_path": str(target), "content": "def pay(x):\n    return x * 2\n"},
                },
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc_b, 2)
        payload = json.loads(out_b.getvalue())
        self.assertEqual(payload["decision"], "block")
        self.assertEqual(payload["details"]["conflict"], "CAS_STALE_LEASE")
        self.assertEqual(payload["details"]["cas"]["last_writer"], "agent-A")
        self.assertIn("+    assert x > 0", payload["details"]["unified_diff"])

    def test_23_hook_multiedit_blocks_sacred_env_escape_strip_exit_2(self) -> None:
        env_file = self.ws / ".env"
        env_file.write_text("APP=hardfence\nSECRET=pa\\$sw0rd\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            handle_post_read(
                {"tool_name": "Read", "agent_id": "agent-env", "tool_input": {"file_path": str(env_file)}},
                workspace=self.ws,
                as_json=True,
            )

        out = io.StringIO()
        with redirect_stdout(out):
            rc = handle_pre_write(
                {
                    "tool_name": "MultiEdit",
                    "agent_id": "agent-env",
                    "tool_input": {
                        "file_path": str(env_file),
                        "edits": [
                            {"old_string": "APP=hardfence", "new_string": "APP=hardfence2"},
                            {"old_string": "SECRET=pa\\$sw0rd", "new_string": "SECRET=pa$sw0rd"},
                        ],
                    },
                },
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc, 2)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["details"]["conflict"], "TEMPLATE_ARMOR")
        self.assertEqual(payload["details"]["armor"]["rule"], "ESCAPED_DOLLAR_STRIPPED")

    def test_24_hardfence_bypass_allows_conflict_and_still_records_snapshot(self) -> None:
        target = self.ws / "bypass.py"
        target.write_text("x = 1\n", encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            handle_post_read(
                {"tool_name": "Read", "agent_id": "agent-x", "tool_input": {"file_path": str(target)}},
                workspace=self.ws,
                as_json=True,
            )
        # External change creates stale state
        target.write_text("x = 999\n", encoding="utf-8")

        os.environ["HARDFENCE_BYPASS"] = "1"
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            rc = handle_pre_write(
                {
                    "tool_name": "Write",
                    "agent_id": "agent-x",
                    "tool_input": {"file_path": str(target), "content": "x = 2\n"},
                },
                workspace=self.ws,
                as_json=True,
            )
        self.assertEqual(rc, 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["decision"], "allow")
        self.assertIn("HARDFENCE_BYPASS=1", payload["reason"])
        self.assertEqual(len(list_timeline(workspace=self.ws)), 1)

    def test_25_real_dual_subprocess_race_simulator_end_to_end(self) -> None:
        report = run_race_demo()
        base = report["baseline_unguarded"]
        guard = report["guarded_hardfence"]
        undo = report["zero_deadlock_undo"]

        # Baseline suffers silent lost update
        self.assertTrue(base["silent_lost_update"])
        self.assertFalse(base["has_idempotency_fix"])
        self.assertTrue(base["has_telemetry_metric"])

        # Guarded blocks stale write with Exit 2 and preserves both features after delta merge
        self.assertEqual(guard["worker_telemetry"]["first_attempt_exit"], 2)
        self.assertTrue(guard["worker_telemetry"]["cas_blocked"])
        self.assertTrue(guard["worker_telemetry"]["merged_after_delta"])
        self.assertTrue(guard["has_idempotency_fix"])
        self.assertTrue(guard["has_telemetry_metric"])
        self.assertFalse(guard["silent_lost_update"])

        # Undo succeeds fast despite fake .git/index.lock
        self.assertTrue(undo["ok"])
        self.assertTrue(undo["git_index_lock_present"])
        self.assertTrue(undo["untracked_junk_intact"])
        self.assertTrue(undo["restored_has_idempotency"])
        self.assertTrue(undo["restored_removed_telemetry"])

    def test_26_cli_demo_timeline_undo_and_zero_network_ast_audit(self) -> None:
        # 1. CLI demo --json
        proc_demo = subprocess.run(
            [sys.executable, str(CLI_PATH), "demo", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(proc_demo.returncode, 0, msg=proc_demo.stderr)
        demo_json = json.loads(proc_demo.stdout)
        self.assertTrue(demo_json["guarded_hardfence"]["has_idempotency_fix"])
        self.assertTrue(demo_json["guarded_hardfence"]["has_telemetry_metric"])

        # 2. CLI hook-read -> hook-write -> timeline -> undo
        target = self.ws / "cli_e2e.py"
        target.write_text("v = 1\n", encoding="utf-8")
        p_read = subprocess.run(
            [sys.executable, str(CLI_PATH), "hook-read", "--dir", str(self.ws), "--json"],
            input=json.dumps({"tool_name": "Read", "agent_id": "cli-bot", "tool_input": {"file_path": str(target)}}),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_read.returncode, 0)

        p_write = subprocess.run(
            [sys.executable, str(CLI_PATH), "hook-write", "--dir", str(self.ws), "--json"],
            input=json.dumps(
                {
                    "tool_name": "Write",
                    "agent_id": "cli-bot",
                    "tool_input": {"file_path": str(target), "content": "v = 2\n"},
                }
            ),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_write.returncode, 0)
        target.write_text("v = 2\n", encoding="utf-8")

        p_tl = subprocess.run(
            [sys.executable, str(CLI_PATH), "timeline", "--dir", str(self.ws), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_tl.returncode, 0)
        self.assertEqual(json.loads(p_tl.stdout)["count"], 1)

        p_undo = subprocess.run(
            [sys.executable, str(CLI_PATH), "undo", "1", "--dir", str(self.ws), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_undo.returncode, 0)
        self.assertTrue(json.loads(p_undo.stdout)["ok"])
        self.assertEqual(target.read_text(encoding="utf-8"), "v = 1\n")

        # 3. Zero-network static AST audit across entire atomic-edit-guard skill
        for py_file in SKILL_ROOT.rglob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_mod = alias.name.split(".")[0]
                        self.assertNotIn(
                            root_mod,
                            FORBIDDEN_NETWORK_MODULES,
                            msg=f"Forbidden network import {alias.name} in {py_file}",
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root_mod = node.module.split(".")[0]
                    self.assertNotIn(
                        root_mod,
                        FORBIDDEN_NETWORK_MODULES,
                        msg=f"Forbidden network import {node.module} in {py_file}",
                    )


if __name__ == "__main__":
    unittest.main()
