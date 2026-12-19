"""Tests for the parts of crew.py that need no tmux, terminal or agent CLI.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import crew  # noqa: E402


class CrewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = os.path.realpath(self.tmp.name)
        self._undo = []
        crew._GROUP_DIR = None
        self.live = set()          # tmux sessions that "exist"
        self.killed = []
        self.who = "main"
        self.patch(crew, "alive", lambda s: s in self.live)
        self.patch(crew, "caller", lambda state, group: (self.who, "g-" + self.who, None))
        self.patch(crew, "calling_agent", lambda: ("claude", None))
        self.patch(crew, "tmux", self.fake_tmux)
        # no test may reach the real cmux or iTerm2
        self.patch(crew.terminal, "cmux_cli", lambda: None)
        self.patch(crew.terminal, "cmux_ready", lambda: False)
        self.patch(crew.terminal, "iterm_running", lambda: False)
        # nor the CLIs' model lists
        self.patch(crew, "_options", lambda agent: [])
        # nor the user's roster
        self.home = tempfile.TemporaryDirectory()
        self.patch(crew.roster, "home", lambda: self.home.name)

    def tearDown(self):
        for obj, name, old in reversed(self._undo):
            setattr(obj, name, old)
        self.tmp.cleanup()
        self.home.cleanup()

    def patch(self, obj, name, value):
        self._undo.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)

    def fake_tmux(self, *argv, stdin=None):
        if argv[:1] == ("kill-session",):
            self.killed.append(argv[-1].lstrip("="))
            self.live.discard(argv[-1].lstrip("="))
        return 0, ""

    def group(self, *members):
        state = {"group": "g", "members": [
            {"name": n, "agent": a, "model": mdl, "effort": "high", "session_id": None,
             "session": "g-" + n, "split": None, **extra}
            for n, a, mdl, extra in members]}
        crew.store(self.d, state)
        return state

    def run_cmd(self, *argv):
        args = crew.build_parser().parse_args(list(argv) + ["--dir", self.d])
        buf, code = io.StringIO(), 0
        with contextlib.redirect_stdout(buf):
            try:
                args.fn(args)
            except SystemExit as e:
                code = e.code
        return code, buf.getvalue()

    def run_json(self, *argv):
        code, out = self.run_cmd(*argv)
        return code, json.loads(out)


class Basics(CrewTest):
    def test_group_name(self):
        self.assertEqual(crew.group_name("/x/My Project_2"), "my-project-2")
        self.assertEqual(crew.group_name("/x/中文"), "crew")


class Board(CrewTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}),
                   ("gpt", "codex", "gpt-6.2-astra", {}),
                   ("review-gpt", "claude", "opus", {"review": {"of": "gpt"}}))
        self.patch(crew, "busy_state", lambda m, records=None: "空闲")
        self.patch(crew, "live_model", lambda m: "gpt-6.1-terra" if m["name"] == "gpt" else None)

    def test_markdown_sections(self):
        self.who = "main"
        self.run_cmd("task", "--for", "gpt", "--now", "a | b", "--next", "x", "--next", "y")
        self.run_cmd("flow", "--add", "定稿@用户", "--add", "实现@gpt", "--add", "测试@review-gpt",
                     "--add", "发布@main")
        self.run_cmd("flow", "--status", "1", "done")
        self.run_cmd("flow", "--status", "2", "doing")
        self.run_cmd("flow", "--status", "3", "blocked")
        crew.log_message(self.d, "gpt", "main", [], "inbox", "做完了")
        crew.inbox_add(self.d, "gpt", "[from gpt 10:00] 做完了")
        code, out = self.run_cmd("board", "--text", "--no-quota")
        self.assertEqual(code, 0)
        self.assertIn("| 成员 | 状态 | CLI · 模型 | 额度 | 现在 | 排期 | 更新于 |", out)
        self.assertIn("| gpt | 空闲 | codex · gpt-6.2-astra | — | a \\| b | 1. x；2. y |", out)
        self.assertIn("| review-gpt（只读审阅 gpt） |", out)
        self.assertIn("⚠ gpt 的模型被换了：配置 gpt-6.2-astra，窗格里是 gpt-6.1-terra", out)
        self.assertIn("✉ main 收件箱有 1 条未读", out)
        self.assertIn("▶实现（gpt）、⏸测试（review-gpt） → 发布（main）", out)
        self.assertIn("已完成：定稿", out)
        self.assertIn("- ", out.split("**最近消息**")[1])
        # sections in the order the user reads them
        self.assertLess(out.index("| 成员 |"), out.index("**关键路径**"))
        self.assertLess(out.index("**关键路径**"), out.index("**最近消息**"))


    def test_main_asking_from_outside_tmux_is_not_offline(self):
        self.patch(crew, "busy_state", lambda m, records=None: "离线")
        code, r = self.run_json("board", "--no-quota")
        self.assertEqual([m["state"] for m in r["members"]], ["在线", "离线", "离线"])


class Argv(CrewTest):
    def setUp(self):
        super().setUp()
        self.patch(crew, "codex_mcp_servers", lambda cwd=None: ["blender", "gateway"])

    def test_codex_reviewer_has_no_mcp(self):
        argv = crew.agent_argv({"name": "review-x", "agent": "codex", "model": "m",
                                "effort": "high", "review": {"of": "x"}}, resume=False)
        self.assertIn("read-only", argv)
        self.assertNotIn("danger-full-access", argv)
        for flag in (["--disable", "plugins"], ["--disable", "apps"],
                     ["-c", "mcp_servers.blender.enabled=false"],
                     ["-c", "mcp_servers.gateway.enabled=false"]):
            i = argv.index(flag[1])
            self.assertEqual(argv[i - 1], flag[0])

    def test_claude_reviewer_has_no_mcp(self):
        argv = crew.agent_argv({"name": "review-x", "agent": "claude", "model": "opus",
                                "effort": "high", "review": {"of": "x"}}, resume=False)
        self.assertIn("--strict-mcp-config", argv)
        self.assertIn('--mcp-config={"mcpServers":{}}', argv)

    def test_codex_member_mcp_approve(self):
        argv = crew.agent_argv({"name": "coder", "agent": "codex", "model": "m", "effort": "high",
                                "mcp_approve": ["gateway"]}, resume=True)
        self.assertIn("danger-full-access", argv)
        self.assertIn('mcp_servers.gateway.default_tools_approval_mode="approve"', argv)
        self.assertNotIn("--disable", argv)


class Inbox(CrewTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("gpt", "codex", "m", {}),
                   ("coder", "claude", "opus", {}))
        self.live = {"g-gpt", "g-coder"}            # main is not in tmux
        self.sent = []
        self.patch(crew, "deliver", lambda d, state, m, text: self.sent.append((m["name"], text))
                   or "typed")

    def test_message_and_cc_to_offline_main_wait_in_inbox(self):
        self.who = "gpt"
        code, r = self.run_json("send", "--to", "main", "v3 好了")
        self.assertEqual((code, r["via"]), (0, "inbox"))
        code, r = self.run_json("send", "--to", "coder", "--cc", "main", "--summary", "交给 coder",
                                "请看 v3")
        self.assertEqual(r["cc"], {"main": "inbox"})
        self.assertEqual(self.sent[0][0], "coder")
        self.assertEqual(r.get("main_inbox_unread"), 2)

        self.who = "main"
        code, out = self.run_cmd("inbox", "--text")
        self.assertIn("2 条未读", out)
        self.assertIn("v3 好了", out)
        self.assertIn("[cc from gpt", out)
        self.assertEqual(crew.inbox_unread(self.d), 0)
        code, r = self.run_json("inbox", "--all")
        self.assertEqual(len(r["messages"]), 2)

    def test_offline_member_other_than_main_is_an_error(self):
        self.who = "gpt"
        self.live.discard("g-coder")
        code, r = self.run_json("send", "--to", "coder", "hi")
        self.assertEqual(code, 1)
        self.assertIn("不在 tmux 中", r["error"])

    def test_only_main_reads_the_inbox(self):
        self.who = "gpt"
        code, r = self.run_json("inbox")
        self.assertEqual(code, 1)


class Members(CrewTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("a", "codex", "m", {}), ("b", "agy", "n", {}))
        self.live = {"g-a"}

    def names(self):
        return [m["name"] for m in crew.load(self.d)["members"]]

    def test_remove_closes_the_session_and_forgets_tasks(self):
        crew.store_tasks(self.d, {"a": {"now": "x", "next": []}})
        code, r = self.run_json("remove", "a")
        self.assertEqual((code, r["removed"], r["closed_session"]), (0, "a", True))
        self.assertEqual(self.killed, ["g-a"])
        self.assertNotIn("a", crew.load_tasks(self.d))
        self.assertEqual(self.names(), ["main", "b"])

    def test_remove_refuses_main_and_non_main_callers(self):
        self.assertEqual(self.run_json("remove", "main")[0], 1)
        self.who = "a"
        self.assertEqual(self.run_json("remove", "b")[0], 1)


class GitExclude(CrewTest):
    def test_adds_patterns_once_and_hides_crew_files(self):
        subprocess.run(["git", "init", "-q", self.d], check=True)
        self.assertEqual(crew.git_exclude(self.d), crew.CREW_FILES)
        self.assertEqual(crew.git_exclude(self.d), [])
        os.makedirs(os.path.join(self.d, ".crew"))
        for p in (".crew.json", ".crew/x", "g-crew.command"):
            open(os.path.join(self.d, p), "w").close()
        st = subprocess.run(["git", "-C", self.d, "status", "--porcelain"],
                            capture_output=True, text=True).stdout
        self.assertEqual(st, "")

    def test_not_a_repo(self):
        self.assertEqual(crew.git_exclude(self.d), [])


if __name__ == "__main__":
    unittest.main()
