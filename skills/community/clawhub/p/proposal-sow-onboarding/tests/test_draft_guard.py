"""Tests for scripts/draft_guard.py. Stdlib only. Planted-fault style."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "draft_guard.py"


def run_guard(event, raw=None):
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=raw if raw is not None else json.dumps(event),
        capture_output=True,
        text=True,
        timeout=30,
    )
    return proc


class TestDraftGuard(unittest.TestCase):
    def test_normal_write_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "draft.md"
            target.write_text("# Draft\n", encoding="utf-8")
            event = {"tool_name": "Write",
                     "tool_input": {"file_path": str(target)}}
            proc = run_guard(event)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_signed_file_edit_denied(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sow.md"
            target.write_text("STATUS: SIGNED\n", encoding="utf-8")
            event = {"tool_name": "Edit",
                     "tool_input": {"file_path": str(target)}}
            proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)
        decision = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertIn("SIGNED", decision["permissionDecisionReason"])

    def test_signed_marker_case_insensitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "sow.md"
            target.write_text("Status: Signed\n", encoding="utf-8")
            event = {"tool_name": "Write",
                     "tool_input": {"file_path": str(target)}}
            proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_missing_file_allowed(self):
        event = {"tool_name": "Write",
                 "tool_input": {"file_path": "/nonexistent/draft.md"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0)

    def test_sendmail_denied(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "sendmail -t < draft.txt"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_smtp_library_denied(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "python3 -c 'import smtplib'"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_curl_post_to_sendgrid_denied(self):
        event = {"tool_name": "Bash", "tool_input": {
            "command": "curl -X POST https://api.sendgrid.com/v3/mail/send -d '{}'"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_curl_get_to_sendgrid_allowed(self):
        event = {"tool_name": "Bash", "tool_input": {
            "command": "curl https://api.sendgrid.com/v3/templates"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_osascript_send_denied(self):
        event = {"tool_name": "Bash", "tool_input": {
            "command": 'osascript -e \'tell app "Mail" to send msg\''}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_rm_rf_clients_denied(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "rm -rf clients/acme"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_single_file_rm_allowed(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "rm clients/acme/old-draft.md"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_plain_bash_allowed(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "ls clients"}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0)

    def test_send_tool_denied(self):
        event = {"tool_name": "mcp__gmail__send_email", "tool_input": {}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 2)

    def test_read_tool_allowed(self):
        event = {"tool_name": "list_sent_messages", "tool_input": {}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0)

    def test_draft_tool_allowed(self):
        event = {"tool_name": "create_draft", "tool_input": {}}
        proc = run_guard(event)
        self.assertEqual(proc.returncode, 0)

    def test_malformed_stdin_fails_open(self):
        proc = run_guard(None, raw="this is not json")
        self.assertEqual(proc.returncode, 0)

    def test_empty_stdin_fails_open(self):
        proc = run_guard(None, raw="")
        self.assertEqual(proc.returncode, 0)

    def test_deny_payload_shape(self):
        event = {"tool_name": "Bash",
                 "tool_input": {"command": "sendmail -t"}}
        proc = run_guard(event)
        payload = json.loads(proc.stdout)
        self.assertIn("hookSpecificOutput", payload)
        self.assertEqual(
            payload["hookSpecificOutput"]["hookEventName"], "PreToolUse"
        )


if __name__ == "__main__":
    unittest.main()
