"""Tests for the terminal layer and what crew does with it: which terminal is used, what a
member's pane inherits, how screen and cmux hook state combine. No real terminal needed.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import os
import subprocess
import unittest

from test_crew import CrewTest, crew

terminal = crew.terminal
PANE = {"tty": "/dev/ttys001", "id": "S1", "title": "", "workspace": "W1", "window": "N1"}


class Split(CrewTest):
    def setUp(self):
        super().setUp()
        self.calls = []
        self.patch(terminal, "surfaces", lambda: [PANE])
        self.patch(terminal, "cmux", lambda *a, stdin=None: self.calls.append(a) or
                   (0, "OK surface:2 (01234567-89AB-CDEF-0123-456789ABCDEF) workspace:1"))

    def test_cmux_pane_is_split_in_cmux(self):
        argv = ["/bin/zsh", "pane.zsh", "g-x", "/a b", "it's", 'q"$HOME`!']
        self.assertEqual(terminal.split("/dev/ttys001", "v", argv, "x", {"K": "v w"}), "cmux")
        split, rename = self.calls
        self.assertIn("right", split)
        self.assertEqual(split[split.index("--focus") + 1], "false")
        self.assertEqual(rename[0], "rename-tab")
        # the typed line only runs a private file, which deletes itself and keeps argv intact
        cmd = split[split.index("--command") + 1]
        self.assertTrue(cmd.startswith("exec /bin/zsh "))
        path = cmd.split()[-1]
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        with open(path) as f:
            body = f.read()
        show = body.replace("exec /bin/zsh pane.zsh", "printf '%s\\n' \"$K\"", 1)
        with open(path, "w") as f:
            f.write(show)
        out = subprocess.run(["/bin/zsh", path], capture_output=True, text=True).stdout
        self.assertEqual(out.splitlines(), ["v w"] + argv[2:])
        self.assertFalse(os.path.exists(path))

    def test_unknown_tty_does_not_launch_iterm(self):
        self.patch(terminal, "_osa", lambda *a, **k: self.fail("asked iTerm2"))
        self.assertIsNone(terminal.split("/dev/ttys009", "v", ["/bin/zsh"]))

    def test_other_ttys_go_to_a_running_iterm(self):
        self.patch(terminal, "iterm_running", lambda: True)
        self.patch(terminal, "_osa", lambda script, *a, **k: "/dev/ttys010")
        self.assertEqual(terminal.split("/dev/ttys009", "h", ["/bin/zsh", "a"]), "iterm2")


class PaneEnv(CrewTest):
    def test_members_get_no_computer_use_and_reviewers_no_wrappers(self):
        self.assertEqual(crew.pane_env({"name": "main"}), {})
        env = crew.pane_env({"name": "coder"})
        self.assertEqual(env, {"CMUX_COMPUTER_USE_MCP_DISABLED": "1"})
        env = crew.pane_env({"name": "review-x", "review": {"of": "x"}})
        self.assertEqual(env["CREW_NO_CMUX_HOOKS"], "1")
        self.assertEqual(env["CMUX_COMPUTER_USE_MCP_DISABLED"], "1")


CLAUDE_BOX = "─" * 40 + "\n❯ \n" + "─" * 40 + "\n"
DIALOG = " Do you want to proceed?\n ❯ 1. Yes\n   2. No\n esc to cancel\n"


class State(CrewTest):
    m = {"name": "a", "agent": "claude", "session": "g-a"}

    def state(self, screen, hook=None, box="empty", later=None):
        self.live = {"g-a"}
        frames = [screen, screen if later is None else later]
        self.patch(crew, "capture", lambda s, n=0: (0, frames.pop(0) if len(frames) > 1 else frames[0]))
        self.patch(crew, "input_state", lambda m: box)
        self.patch(crew, "hook_record", lambda m, r: {"agent_lifecycle": hook} if hook else None)
        self.patch(crew.time, "sleep", lambda s: None)
        return crew.busy_state(self.m, {})

    def test_screen_alone(self):
        self.assertEqual(self.state(CLAUDE_BOX + " ? for shortcuts"), "空闲")
        self.assertEqual(self.state(CLAUDE_BOX + " esc to interrupt"), "忙")
        self.assertEqual(self.state(DIALOG, box="unknown"), "等你处理")

    def test_dialog_wins_over_a_late_hook(self):
        self.assertEqual(self.state(DIALOG, "running", "unknown"), "等你处理")

    def test_needs_input_with_a_normal_box_is_idle(self):
        self.assertEqual(self.state(CLAUDE_BOX, "needsInput"), "空闲")
        self.assertEqual(self.state("some question", "needsInput", "unknown"), "等你处理")

    def test_running_after_esc_is_idle(self):
        self.assertEqual(self.state("Interrupted\n" + CLAUDE_BOX, "running"), "空闲")
        self.assertEqual(self.state(CLAUDE_BOX, "running", later="*" + CLAUDE_BOX), "忙")

    def test_busy_words_in_an_idle_members_answer(self):
        self.assertEqual(self.state("Thinking about it\n" + CLAUDE_BOX, "idle"), "空闲")


class Trust(CrewTest):
    def test_moves_to_the_accepting_option(self):
        claude = " Yes or no?\n%s No, exit\n%s Yes, I trust this folder\n"
        codex = "  Trust this folder? Codex can read\n%s 1. Trust and continue\n%s 2. Back to Agent Command Center\n"
        self.assertEqual(crew.trust_key(claude % (" ❯", "  ")), "Down")
        self.assertEqual(crew.trust_key(claude % ("  ", " ❯")), "Enter")
        self.assertEqual(crew.trust_key(codex % ("›", " ")), "Enter")
        self.assertEqual(crew.trust_key(codex % (" ", "›")), "Up")


class Startup(CrewTest):
    UPDATE = ("  Update available · 1 → 2\n› 1. Update now (runs `sh`)\n  2. Skip\n"
              "  enter continue · esc skip\n")

    def play(self, *frames):
        self.keys, frames = [], list(frames)
        self.patch(crew.time, "sleep", lambda s: None)
        self.patch(crew, "keys", lambda s, *k: self.keys.extend(k))
        self.patch(crew, "capture", lambda s, n=0: (0, frames.pop(0) if len(frames) > 1 else frames[0]))

    def test_an_update_offer_is_skipped_never_accepted(self):
        self.play(self.UPDATE, "› \n")
        self.assertEqual(crew.wait_ready("g-a"), "ready")
        self.assertEqual(self.keys, ["Escape"])

    def test_the_opening_screen_is_not_ready(self):
        logo = "  >_ OpenAI Codex\n" + "    ⣠⣴⣾⣿⣿⣿⣿⣿⣿⣷⣦⣠⣤⣤⣤⣤⣄\n" * 4 + "› Ask Codex to do anything\n"
        trust = "  Trust this folder? Codex can read\n› 1. Trust and continue\n  2. Back to Agent Command Center\n"
        self.play(logo, logo, logo, logo, logo, trust, "› \n")
        self.assertEqual(crew.wait_ready("g-a"), "ready")
        self.assertEqual(self.keys, ["Enter"])
        # a CLI that keeps such a screen is still taken as ready in the end
        clock = iter(range(0, 1000, 5))
        self.patch(crew.time, "time", lambda: next(clock))
        self.play(logo)
        self.assertEqual(crew.wait_ready("g-a"), "ready")

    def test_other_questions_are_left_to_the_user(self):
        self.play("Pick a theme\n› 1. Dark\n  2. Light\n")
        self.assertEqual(crew.wait_ready("g-a"), "dialog")
        self.assertEqual(self.keys, [])

    def test_setup_text_is_never_typed_into_a_dialog(self):
        self.play(self.UPDATE)
        self.patch(crew, "typed", lambda m, t: None)
        self.patch(crew, "send_text", lambda s, t: self.fail("typed into a dialog"))
        self.assertIsNone(crew.type_when_clear({"session": "g-a"}, "x", timeout=0))


class Restore(CrewTest):
    def setUp(self):
        super().setUp()
        state = self.group(("main", "claude", "opus", {}), ("a", "claude", "opus", {}))
        state["terminal"] = "cmux"
        crew.store(self.d, state)
        self.opened = []
        self.patch(crew, "client_tty", lambda s: None)
        self.patch(crew, "detached", lambda: False)
        self.patch(crew.time, "sleep", lambda s: None)
        self.patch(terminal, "open_in_cmux", lambda p: self.opened.append(p) or True)
        self.patch(terminal, "window", lambda which, *a, **k: self.opened.append(which))
        env = os.environ.pop("CMUX_SURFACE_ID", None)
        if env is not None:
            self.addCleanup(os.environ.__setitem__, "CMUX_SURFACE_ID", env)

    def test_from_outside_a_cmux_group_is_handed_to_cmux(self):
        code, r = self.run_json("restore")
        self.assertEqual(r["action"], "handed_to_cmux")
        self.assertEqual(self.opened, [os.path.join(self.d, "g-crew.command")])

    def test_refused_inside_cmux_does_not_loop(self):
        os.environ["CMUX_SURFACE_ID"] = "X"
        self.addCleanup(os.environ.pop, "CMUX_SURFACE_ID", None)
        code, r = self.run_json("restore")
        self.assertEqual((code, self.opened), (1, []))

    def test_terminal_can_be_forced(self):
        code, r = self.run_json("restore", "--terminal", "iterm2")
        self.assertEqual((r["terminal"], self.opened), ("iterm2", ["iterm2"]))

    def test_inside_cmux_restores_there(self):
        self.patch(terminal, "inside_cmux", lambda: True)
        self.patch(terminal, "cmux_ready", lambda: True)
        self.patch(crew, "sidebar", lambda *a, **k: None)
        self.assertEqual(self.run_json("restore")[1]["terminal"], "cmux")


class Mail(CrewTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("a", "claude", "opus", {}))
        self.live, self.who, self.notes = {"g-a"}, "a", []
        self.patch(crew, "main_surface", lambda state: PANE)
        self.patch(terminal, "notify", lambda s, t, b, banner: self.notes.append((b, banner)))

    def test_claude_main_in_cmux_gets_the_message_at_once(self):
        sent = []
        self.patch(terminal, "agent_message", lambda sid, frm, text: sent.append((sid, text)) or True)
        self.assertEqual(self.run_json("send", "--to", "main", "好了")[1]["via"], "cmux")
        self.assertEqual(sent[0][0], "S1")
        self.assertEqual(crew.inbox_unread(self.d), 0)

    def test_inbox_when_cmux_does_not_take_it(self):
        self.patch(terminal, "agent_message", lambda *a: False)
        self.assertEqual(self.run_json("send", "--to", "main", "好了")[1]["via"], "inbox")
        self.assertEqual((crew.inbox_unread(self.d), self.notes), (1, [("a：好了", False)]))


if __name__ == "__main__":
    unittest.main()
