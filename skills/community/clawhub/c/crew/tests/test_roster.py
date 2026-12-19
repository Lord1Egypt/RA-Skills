"""Tests for the roster: registration, members that leave, handover cards, coming back.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import json
import os
import shutil
import time

from test_crew import CrewTest, crew

roster = crew.roster
CARD = """# ada 交接卡
- 职责：解析器和它的测试

## 已定的结论
- 数字一律按十进制解析，前导零报错（用户 12-01 说的，见 SPEC.md 第 3 节）
- 错误信息用中文，带行号和列号（tests/test_errors.py 里固定了格式）

## 当前进度
词法分析做完并测过；语法分析做到表达式，语句还没开始。下一步是 if 语句。

## 关键文件
- src/lexer.py 词法分析
- src/parser.py 语法分析，做到 parse_expr

## 未决问题
无

## 踩过的坑
- 试过用正则一次切完所有 token，嵌套注释处理不了，改成了手写状态机
"""


class RosterTest(CrewTest):
    def setUp(self):
        super().setUp()
        self.patch(crew, "session_running", lambda agent, sid: None)

    def args(self, *argv):
        return crew.build_parser().parse_args(list(argv))

    def run_plain(self, *argv):
        """A command that takes no --dir."""
        import contextlib
        import io
        a, buf, code = self.args(*argv), io.StringIO(), 0
        with contextlib.redirect_stdout(buf):
            try:
                a.fn(a)
            except SystemExit as e:
                code = e.code
        return code, buf.getvalue()

    def book(self):
        return roster.load()["groups"]

    def write(self, path, text):
        p = os.path.join(self.d, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


class Registration(RosterTest):
    def test_every_change_is_mirrored(self):
        state = self.group(("main", "claude", "opus", {}), ("ada", "codex", "gpt", {}))
        gid = crew.load(self.d)["id"]
        self.assertEqual(state["id"], gid)
        g = self.book()[gid]
        self.assertEqual((g["name"], g["dir"], [m["name"] for m in g["members"]]),
                         ("g", self.d, ["main", "ada"]))
        self.run_json("role", "--for", "ada", "写解析器")
        self.assertEqual(self.book()[gid]["members"][1]["role"], "写解析器")
        self.assertEqual(len(self.book()), 1)

    def test_a_moved_folder_keeps_its_id_and_a_copy_gets_a_new_one(self):
        self.group(("main", "claude", "opus", {}))
        gid = crew.load(self.d)["id"]
        new = self.d + "-moved"
        shutil.move(self.d, new)
        try:
            crew.store(new, crew.load(new))
            self.assertEqual((list(self.book()), self.book()[gid]["dir"]), ([gid], new))
            shutil.copytree(new, self.d)
            crew.store(self.d, crew.load(self.d))
            self.assertEqual(len(self.book()), 2)
            self.assertNotEqual(crew.load(self.d)["id"], gid)
        finally:
            shutil.rmtree(new, ignore_errors=True)

    def test_a_group_registered_by_scan_keeps_that_id(self):
        with open(os.path.join(self.d, ".crew.json"), "w") as f:
            json.dump({"group": "g", "members": [{"name": "main", "agent": "claude", "model": "opus",
                                                  "session_id": "s1", "session": "g-main"}]}, f)
        code, out = self.run_plain("roster", "--scan", os.path.dirname(self.d))
        self.assertIn(self.d, [x["dir"] for x in json.loads(out)["scanned"]])
        gid = next(iter(self.book()))
        self.assertNotIn("id", crew.load(self.d))       # scanning does not touch the project
        crew.store(self.d, crew.load(self.d))
        self.assertEqual((crew.load(self.d)["id"], len(self.book())), (gid, 1))

    def test_moved_before_it_had_an_id_is_matched_by_its_main(self):
        state = {"group": "g", "members": [{"name": "main", "agent": "claude", "session_id": "s1",
                                            "session": "g-main"}]}
        roster.sync("/nowhere/g", dict(state))
        crew.store(self.d, state)
        self.assertEqual((len(self.book()), self.book()[state["id"]]["dir"]), (1, self.d))

    def test_an_unreadable_roster_is_left_alone_and_stops_nothing(self):
        p = os.path.join(self.home.name, roster.FILE)
        with open(p, "w") as f:
            f.write("{ not json")
        self.group(("main", "claude", "opus", {}), ("ada", "codex", "gpt", {}))
        self.assertEqual(self.run_json("remove", "ada")[0], 0)
        with open(p) as f:
            self.assertEqual(f.read(), "{ not json")
        self.assertEqual(self.run_plain("roster")[0], 1)


class Leaving(RosterTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("ada", "codex", "gpt", {"role": "解析器"}),
                   ("bob", "agy", "neon", {}))
        self.gid = crew.load(self.d)["id"]

    def gone(self):
        return {m["name"]: m for m in crew.load(self.d).get("retired", [])}

    def test_remove_keeps_the_record(self):
        self.live = {"g-ada"}
        code, r = self.run_json("remove", "ada")
        self.assertEqual((r["removed"], r["left"], self.killed), ("ada", ["main", "bob"], ["g-ada"]))
        rec = self.gone()["ada"]
        self.assertEqual((rec["why"], rec["role"], rec["agent"]), ("removed", "解析器", "codex"))
        self.assertEqual([m["name"] for m in self.book()[self.gid]["retired"]], ["ada"])
        self.assertIn("已离开：ada", self.run_cmd("board", "--text", "--no-quota")[1])

    def test_the_name_of_someone_who_left_is_not_reused_by_accident(self):
        self.run_json("remove", "ada")
        state = crew.load(self.d)
        with self.assertRaises(SystemExit):
            with self.quiet():
                crew.new_session(state, "ada")
        self.assertEqual(crew.new_session(state, "ada", back=True), "g-ada")
        self.assertEqual(crew.free_name(state, "ada"), "ada-2")

    def quiet(self):
        import contextlib
        import io
        return contextlib.redirect_stdout(io.StringIO())

    def test_forget_leaves_nothing(self):
        self.run_json("remove", "ada", "--forget")
        self.assertEqual(self.gone(), {})
        self.run_json("remove", "bob")
        kept = roster.keep(self.gid, "bob")
        self.assertIn("--forget", self.run_json("remove", "bob")[1]["error"])
        self.assertEqual(self.run_json("remove", "bob", "--forget")[1]["forgotten"], "bob")
        self.assertEqual((self.gone(), os.path.exists(kept)), ({}, False))

    def test_the_conversation_is_archived(self):
        log = os.path.join(self.d, "log.jsonl")
        with open(log, "w") as f:
            f.write(json.dumps({"type": "user", "uuid": "u1", "timestamp": "2026-12-01T00:00:00Z",
                                "message": {"content": "数字按十进制"}}) + "\n")
        state = crew.load(self.d)
        state["members"][1].update(agent="claude", session_id="abcdef12-0000")
        crew.store(self.d, state)
        self.patch(crew, "transcript_file", lambda agent, sid: log if sid == "abcdef12-0000" else None)
        code, r = self.run_json("remove", "ada")
        self.assertTrue(r["archive"].endswith("ada/conversation-abcdef12.md"))
        with open(r["archive"], encoding="utf-8") as f:
            self.assertIn("数字按十进制", f.read())


class Cards(RosterTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("ada", "claude", "opus", {}),
                   ("rv", "claude", "opus", {"review": {"of": "ada"}}))
        self.live = {"g-ada", "g-rv"}
        self.sent, self.outcome = [], ("finished", "交接卡已写好")
        self.patch(crew, "deliver", lambda d, s, m, t: self.sent.append(t) or "typed")
        self.patch(crew, "look", lambda d, m, ask, rec, seen: self.outcome)
        self.patch(crew, "WAIT_POLL", 0)
        self.patch(crew, "turn_end", lambda agent, sid: None)
        self.prompt = None                      # when the member last took a request
        self.patch(crew, "last_prompt", lambda agent, sid: self.prompt)

    def test_problems(self):
        self.assertEqual(crew.card_problems(None), ["没有这个文件"])
        self.assertEqual(crew.card_problems(CARD), [])
        bad = crew.card_problems("# x 交接卡\n- 职责：<一句话>\n## 已定的结论\n短")
        self.assertEqual(len(bad), 3)
        self.assertIn("未决问题", bad[0])

    def test_own_card(self):
        self.who = "ada"
        code, r = self.run_json("card")
        self.assertIn(os.path.join(self.d, ".crew", "cards", "ada.md"), r["how"])
        self.assertEqual(self.run_json("card", "--check")[0], 1)
        self.write(".crew/cards/ada.md", CARD)
        code, r = self.run_json("card", "--check")
        m = crew.load(self.d)["members"][1]
        self.assertEqual((r["status"], m["role"], m["card"]), ("ready", "解析器和它的测试", r["card"]))
        with open(r["card"], encoding="utf-8") as f:
            self.assertEqual(f.read(), CARD)
        self.write(".crew/cards/ada.md", CARD + "\n- 补一条\n")
        self.run_json("card", "--check")
        self.assertEqual(len(os.listdir(os.path.dirname(r["card"]))), 2)   # the earlier card is kept

    def test_main_asks_a_member(self):
        deliver = crew.deliver
        self.patch(crew, "deliver", lambda d, s, m, t: self.write(".crew/cards/ada.md", CARD) or deliver(d, s, m, t))
        code, r = self.run_json("card", "ada")
        self.assertEqual((r["status"], r["role"]), ("ready", "解析器和它的测试"))
        self.assertIn("## 踩过的坑", self.sent[0])
        self.who = "ada"
        self.assertEqual(self.run_json("card", "rv")[0], 1)

    def test_no_card_written_or_a_poor_one(self):
        self.assertEqual(self.run_json("card", "ada")[1]["status"], "not_written")
        self.patch(crew, "turn_end", lambda agent, sid: {"at": time.time() + 5, "kind": "finished", "said": ""})
        self.patch(crew, "deliver", lambda d, s, m, t: self.write(".crew/cards/ada.md", "# 卡\n随便写写"))
        code, r = self.run_json("card", "ada")
        self.assertEqual(r["status"], "invalid")
        self.assertNotIn("card", crew.load(self.d)["members"][1])

    def test_an_old_file_is_not_taken_for_the_answer(self):
        self.write(".crew/cards/ada.md", CARD)
        old = time.time() - 600
        os.utime(os.path.join(self.d, ".crew/cards/ada.md"), (old, old))
        self.assertEqual(self.run_json("card", "ada")[1]["status"], "not_written")

    def test_still_writing_is_not_asked_twice(self):
        self.outcome = (None, "")
        self.assertEqual(self.run_json("card", "ada", "--minutes", "0")[1]["status"], "pending")
        code, r = self.run_json("card", "ada", "--minutes", "0")
        self.assertEqual((r["via"], len(self.sent)), ("asked_before", 1))
        # once that turn is over without a card, the next call asks again
        self.patch(crew, "turn_end", lambda agent, sid: {"at": time.time() + 5, "kind": "finished", "said": ""})
        self.run_json("card", "ada", "--minutes", "0")
        self.assertEqual(len(self.sent), 2)

    def test_reviewers_and_closed_members_cannot_write(self):
        self.assertIn("只读审阅者", self.run_json("card", "rv")[1]["error"])
        self.live = set()
        self.assertIn("不在 tmux", self.run_json("card", "ada")[1]["error"])


class Retire(Cards):
    def card_on_request(self):
        self.patch(crew, "deliver", lambda d, s, m, t: self.write(".crew/cards/ada.md", CARD) or
                   self.sent.append(t) or "typed")

    def test_card_then_out(self):
        self.card_on_request()
        code, r = self.run_json("retire", "ada")
        self.assertEqual((r["retired"], r["closed_session"], self.killed), ("ada", True, ["g-ada"]))
        rec = crew.load(self.d)["retired"][0]
        self.assertEqual((rec["why"], rec["card"], rec["role"]), ("retired", r["card"], "解析器和它的测试"))
        self.assertTrue(os.path.exists(r["card"]))

    def test_without_a_usable_card_the_member_stays(self):
        code, r = self.run_json("retire", "ada")
        self.assertEqual((r["retired"], r["card_status"], self.killed), (None, "not_written", []))
        self.assertEqual(len(crew.load(self.d)["members"]), 3)
        self.assertEqual(self.run_json("retire", "ada", "--no-card")[1]["retired"], "ada")

    def test_a_card_from_its_latest_turn_is_not_asked_for_again(self):
        self.write(".crew/cards/ada.md", CARD)
        self.prompt = time.time() - 30          # the request it wrote the card for
        code, r = self.run_json("retire", "ada")
        self.assertEqual((self.sent, self.killed), ([], ["g-ada"]))
        self.assertTrue(os.path.exists(r["card"]))

    def test_a_card_from_before_its_latest_request_is(self):
        self.write(".crew/cards/ada.md", CARD)
        self.prompt = time.time() + 60
        self.card_on_request()
        self.run_json("retire", "ada")
        self.assertEqual(len(self.sent), 1)

    def test_no_conversation_to_judge_by_means_asking(self):
        self.write(".crew/cards/ada.md", CARD)
        self.card_on_request()
        self.run_json("retire", "ada")
        self.assertEqual(len(self.sent), 1)

    def test_who_cannot_write_leaves_without_a_card(self):
        code, r = self.run_json("retire", "rv")
        self.assertEqual((r["retired"], r["card"]), ("rv", None))
        self.assertIn("只读审阅者", r["card_note"])
        self.live = set()
        self.assertIn("不在 tmux", self.run_json("retire", "ada")[1]["card_note"])

    def test_only_main_and_never_main(self):
        self.assertEqual(self.run_json("retire", "main")[0], 1)
        self.who = "ada"
        self.assertEqual(self.run_json("retire", "rv")[0], 1)


class Rehire(RosterTest):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}),
                   ("ada", "codex", "gpt-6", {"session_id": "old-id", "role": "解析器", "mcp_approve": ["x"]}),
                   ("rv", "claude", "opus", {"review": {"of": "ada"}}))
        self.intros = []
        self.patch(crew, "caller", lambda state, group: (self.who, "g-" + self.who, "/dev/ttys001"))
        self.patch(crew, "client_tty", lambda s: "/dev/ttys001")
        self.patch(crew, "git_exclude", lambda d: [])
        self.patch(crew, "codex_mcp_servers", lambda cwd=None: ["x"])
        self.patch(crew, "quota_warning", lambda a, m: None)

        def launch(d, state, m, tty, direction, intro):
            self.intros.append(intro)
            state["members"].append(m)
            crew.store(d, state)
            return tty, "ready", ["x"]
        self.patch(crew, "launch", launch)
        gid = crew.load(self.d)["id"]
        state = crew.load(self.d)
        card = os.path.join(roster.keep(gid, "ada"), "card.md")
        arch = os.path.join(roster.keep(gid, "ada"), "conversation-old.md")
        for p, t in ((card, CARD), (arch, "## 第 1 轮\n数字按十进制\n")):
            with open(p, "w", encoding="utf-8") as f:
                f.write(t)
        state["members"][1]["card"] = card
        crew.store(self.d, state)
        self.run_json("remove", "ada")
        state = crew.load(self.d)
        state["retired"][0]["archive"] = arch
        crew.store(self.d, state)
        self.run_json("remove", "rv")

    def test_same_seat_new_agent(self):
        code, r = self.run_json("rehire", "ada")
        m = crew.member(crew.load(self.d), "ada")
        self.assertEqual((code, m["agent"], m["model"], m["role"], m["mcp_approve"]),
                         (0, "codex", "gpt-6", "解析器", ["x"]))
        self.assertEqual((m["previous"][0]["session_id"], m["session_id"]), ("old-id", None))
        self.assertEqual([x["name"] for x in crew.load(self.d)["retired"]], ["rv"])
        with open(os.path.join(self.d, ".crew/cards/ada.md"), encoding="utf-8") as f:
            self.assertEqual(f.read(), CARD)
        self.assertTrue(os.path.exists(os.path.join(self.d, ".crew/archive/ada.md")))
        self.assertIn(os.path.join(self.d, ".crew/cards/ada.md"), self.intros[0])
        self.assertIn("先不要动手做", self.intros[0])
        self.assertEqual(r["rehired"]["from"], "codex gpt-6")

    def test_another_cli_needs_its_model(self):
        self.assertIn("--model", self.run_json("rehire", "ada", "--agent", "claude")[1]["error"])
        self.run_json("rehire", "ada", "--agent", "claude", "--model", "haiku", "--role", "解析器和测试")
        m = crew.member(crew.load(self.d), "ada")
        self.assertEqual((m["agent"], m["model"], m["effort"], m["role"]), ("claude", "haiku", "high", "解析器和测试"))
        self.assertNotIn("mcp_approve", m)

    def test_without_a_card(self):
        state = crew.load(self.d)
        state["retired"][0]["card"] = None
        crew.store(self.d, state)
        self.run_json("rehire", "ada")
        self.assertIn("没有留下交接卡", self.intros[0])
        self.assertIn("现在只需回复：ada 就绪。", self.intros[0])

    def test_who_cannot_come_back(self):
        self.assertIn("重新运行 review", self.run_json("rehire", "rv")[1]["error"])
        self.assertIn("可以叫回来的：ada", self.run_json("rehire", "zed")[1]["error"])
        self.assertIn("rehire ada", self.run_json("spawn", "--name", "ada", "--agent", "claude",
                                                  "--model", "haiku")[1]["error"])


class View(RosterTest):
    def test_view_and_text(self):
        self.group(("main", "claude", "opus", {"session_id": "m1"}),
                   ("ada", "codex", "gpt", {"role": "<script>alert(1)</script> & 解析器"}),
                   ("bob", "agy", "neon", {"session_id": "b1"}))
        gid = crew.load(self.d)["id"]
        self.live = {"g-ada"}
        self.patch(crew, "open_sessions", lambda: {"g-ada", "other"})
        self.patch(crew, "session_running", lambda agent, sid: 1 if sid == "m1" else None)
        self.write(".crew/cards/ada.md", CARD)
        self.who = "ada"
        self.run_json("card", "--check")
        self.who = "main"
        self.run_json("remove", "bob")
        g = next(x for x in crew.roster_view() if x["id"] == gid)
        self.assertEqual([(r["name"], r["state"], r["record"]) for r in g["members"]],
                         [("main", "在线", "没有了"), ("ada", "在线", "在 CLI 里"), ("bob", "已移除", "没有了")])
        code, out = self.run_plain("roster", "--text")
        self.assertIn("| ada | <script>alert(1)</script> & 解析器 | codex · gpt | 在线 | 在 CLI 里 | 有 |", out)
        self.assertIn("| bob | — | agy · neon | 已移除（%s） | 没有了 | — |" % time.strftime("%Y-%m-%d"), out)

    def test_members_known_only_from_history(self):
        self.group(("main", "claude", "opus", {}), ("ada", "codex", "gpt", {}))
        gid = crew.load(self.d)["id"]
        old = [{"name": "ada", "agent": "codex", "session": "g-ada"},       # still a member: skipped
               {"name": "zed", "agent": "agy", "model": "neon", "session": "g-zed", "role": "配图"}]
        self.assertEqual(roster.add_history(self.d, "g", old), gid)
        roster.add_history(self.d, "g", old)                                 # twice changes nothing
        self.run_json("role", "--for", "ada", "解析器")                       # a later change keeps them
        g = next(x for x in crew.roster_view() if x["id"] == gid)
        self.assertEqual([(r["name"], r["state"]) for r in g["members"]],
                         [("main", "离线"), ("ada", "离线"), ("zed", "历史补登")])
        gone = roster.add_history("/nowhere/flower", "flower", old[1:])
        g = next(x for x in crew.roster_view() if x["id"] == gone)
        self.assertEqual((g["folder"], g["from_history"], len(g["members"])), ("不在了", True, 1))

    def test_archive_everything_still_in_the_clis(self):
        self.group(("main", "claude", "opus", {"session_id": "aaaaaaaa-1"}),
                   ("ada", "claude", "opus", {"session_id": "bbbbbbbb-2"}),
                   ("bob", "codex", "gpt", {"session_id": "cccccccc-3"}),
                   ("del", "claude", "opus", {"session_id": "eeeeeeee-5"}))
        gid = crew.load(self.d)["id"]
        roster.add_history(self.d, "g", [{"name": "zed", "agent": "claude", "session": "g-zed",
                                          "session_id": "dddddddd-4"}])
        roster.delete(gid, "del")                                          # deleted: not exported again
        logs = {}
        for sid, said in (("aaaaaaaa-1", "主对话"), ("bbbbbbbb-2", "解析器"), ("dddddddd-4", "旧成员"),
                          ("eeeeeeee-5", "已删除")):
            logs[sid] = os.path.join(self.d, sid + ".jsonl")
            with open(logs[sid], "w") as f:
                f.write(json.dumps({"type": "user", "uuid": "u", "timestamp": "2026-12-01T00:00:00Z",
                                    "message": {"content": said}}) + "\n")
        self.patch(crew, "transcript_file", lambda agent, sid: logs.get(sid))
        r = json.loads(self.run_plain("roster", "--archive")[1])
        self.assertEqual((sorted(r["archived"]["exported"]), r["archived"]["log_gone"]),
                         (["g/ada", "g/main", "g/zed"], 1))
        with open(roster.archive_path(gid, "zed", "dddddddd-4"), encoding="utf-8") as f:
            self.assertIn("旧成员", f.read())
        g = next(x for x in r["groups"] if x["id"] == gid)
        self.assertEqual([(x["name"], x["record"]) for x in g["members"]],
                         [("main", "在 CLI 里，已备份"), ("ada", "在 CLI 里，已备份"), ("bob", "没有了"),
                          ("zed", "已归档")])
        r = json.loads(self.run_plain("roster", "--archive")[1])          # nothing new: nothing rewritten
        self.assertEqual((r["archived"]["exported"], r["archived"]["already_current"]), ([], 3))
        del logs["bbbbbbbb-2"]                                             # the CLI dropped it: the export stays
        g = next(x for x in crew.roster_view() if x["id"] == gid)
        self.assertEqual(g["members"][1]["record"], "已归档")

    def test_a_folder_that_is_gone(self):
        roster.sync("/nowhere/flower", {"group": "flower", "members": [
            {"name": "main", "agent": "claude", "session": "flower-main", "session_id": "x"}]})
        g = crew.roster_view()[0]
        self.assertEqual((g["folder"], g["members"][0]["state"]), ("不在了", "离线"))
        self.assertIn("目录不在了", self.run_plain("roster", "--text")[1])


class Delete(RosterTest):
    """Deleting from the roster: nothing in the project changes, and it can be undone."""

    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {"session_id": "m1"}),
                   ("ada", "codex", "gpt", {"session_id": "a1"}), ("bob", "agy", "neon", {}))
        self.gid = crew.load(self.d)["id"]
        roster.add_history(self.d, "g", [{"name": "zed", "agent": "claude", "session": "g-zed",
                                          "session_id": "z1"}])
        for n in ("ada", "zed"):
            with open(os.path.join(roster.keep(self.gid, n), "card.md"), "w") as f:
                f.write(n)
        self.up = set()
        self.patch(crew, "open_sessions", lambda: self.up)
        self.patch(crew, "session_running", lambda agent, sid: None)
        with open(os.path.join(self.d, ".crew.json")) as f:
            self.file = f.read()

    def names(self):
        return [r["name"] for g in crew.roster_view() if g["id"] == self.gid for r in g["members"]]

    def kept(self, n):
        return os.path.exists(os.path.join(self.home.name, roster.KEEP, self.gid, n, "card.md"))

    def test_a_member_the_project_lists_is_hidden_not_removed(self):
        r = crew.roster_delete(self.gid, "ada")
        self.assertEqual((r["deleted"], self.names(), self.kept("ada")), (["ada"], ["main", "bob", "zed"], False))
        with open(os.path.join(self.d, ".crew.json")) as f:
            self.assertEqual(f.read(), self.file)                  # the project is as it was
        self.run_json("role", "--for", "bob", "配图")                # later changes do not bring it back
        self.assertEqual(self.names(), ["main", "bob", "zed"])
        self.assertEqual(roster.trash()[0]["what"], "g / ada")
        self.assertEqual(roster.restore(r["id"])["restored"], ["ada"])
        self.assertEqual((self.names(), self.kept("ada"), roster.trash()), (["main", "ada", "bob", "zed"], True, []))

    def test_it_comes_back_running_or_with_a_new_conversation(self):
        crew.roster_delete(self.gid, "ada")
        self.up = {"g-ada"}
        self.assertIn("ada", self.names())                         # running again: shown
        self.up = set()
        self.assertNotIn("ada", self.names())
        state = crew.load(self.d)
        state["members"][1]["session_id"] = "a2"                   # the name has a new conversation
        crew.store(self.d, state)
        self.assertIn("ada", self.names())

    def test_one_known_only_from_history_is_removed(self):
        r = crew.roster_delete(self.gid, "zed")
        self.assertEqual((self.names(), self.kept("zed")), (["main", "ada", "bob"], False))
        self.assertNotIn("history", [k for k, v in roster.load()["groups"][self.gid].items() if v])
        roster.restore(r["id"])
        self.assertEqual((self.names(), self.kept("zed")), (["main", "ada", "bob", "zed"], True))

    def test_what_is_running_stays(self):
        self.up = {"g-ada"}
        r = crew.roster_delete(self.gid, "ada")
        self.assertEqual((r["id"], r["running"], self.kept("ada")), (None, ["ada"], True))
        r = crew.roster_delete(self.gid)                           # the whole group, but for ada
        self.assertEqual((sorted(r["deleted"]), r["running"], self.names()), (["bob", "main", "zed"], ["ada"], ["ada"]))
        self.assertEqual(roster.trash()[0]["what"], "g 整组（3 个）")
        self.up = set()
        crew.roster_delete(self.gid)
        self.assertEqual([g for g in crew.roster_view() if g["id"] == self.gid], [])   # nothing left to show
        with self.assertRaises(roster.Error):
            crew.roster_delete(self.gid, "ada")                    # not twice

    def test_a_group_known_only_from_history_goes_and_comes_back(self):
        gid = roster.add_history("/nowhere/flower", "flower", [
            {"name": "vision", "agent": "claude", "session": "flower-vision", "session_id": "v1"}])
        r = crew.roster_delete(gid)
        self.assertNotIn(gid, roster.load()["groups"])
        roster.restore(r["id"])
        g = roster.load()["groups"][gid]
        self.assertEqual((g["name"], g["source"], [m["name"] for m in g["history"]]), ("flower", "history", ["vision"]))

    def test_trash_is_cleared_after_a_while(self):
        r = crew.roster_delete(self.gid, "zed")
        box = os.path.join(self.home.name, roster.TRASH, r["id"])
        old = time.time() - (roster.TRASH_DAYS + 1) * 86400
        os.utime(os.path.join(box, "record.json"), (old, old))
        self.assertEqual((roster.trash(), os.path.exists(box)), ([], False))
        with self.assertRaises(roster.Error):
            roster.restore(r["id"])
        with self.assertRaises(roster.Error):
            roster.restore("../../etc")

    def test_from_the_command_line(self):
        code, out = self.run_plain("roster", "--forget", "g/zed")
        r = json.loads(out)
        self.assertEqual((r["forgotten"], r["group"], self.names()), (["zed"], "g", ["main", "ada", "bob"]))
        self.assertEqual(json.loads(self.run_plain("roster")[1])["trash"][0]["id"], r["trash"])
        self.assertEqual(json.loads(self.run_plain("roster", "--restore", r["trash"])[1])["restored"], ["zed"])
        self.assertEqual(self.run_plain("roster", "--forget", "nope")[0], 1)
        self.assertEqual(self.run_plain("roster", "--forget", "g/nobody")[0], 1)
        r = json.loads(self.run_plain("roster", "--forget", self.d)[1])    # by folder: the whole group
        self.assertEqual(len(r["forgotten"]), 4)


class Foreign(RosterTest):
    """A group file crew did not write, as a cloned repository could carry, is refused
    before anything acts on it; paths on record are used only inside crew's own folders."""
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("ada", "codex", "gpt-6.3-astra", {"session_id": "0a1b-2c"}))

    def rewrite(self, change):
        p = os.path.join(self.d, ".crew.json")
        with open(p, encoding="utf-8") as f:
            state = json.load(f)
        change(state)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(state, f)

    def test_what_crew_writes_is_accepted(self):
        self.rewrite(lambda s: s["members"][1].update(model="claude-opus-5-5[1m]", mcp_approve=["linear", "my_db"]))
        self.assertEqual(crew.read_state(self.d)["members"][1]["name"], "ada")

    def test_fields_that_are_not_plain_are_refused(self):
        for where, field, value in (
                ("member", "name", "../../x"), ("member", "name", "A b"), ("member", "agent", "sh"),
                ("member", "model", "--dangerously-skip"), ("member", "effort", "high -x"),
                ("member", "session_id", "a b"), ("member", "session", "g:0.1"),
                ("member", "mcp_approve", ['x.command="sh"']), ("member", "mcp_approve", "x"),
                ("group", "group", "../up"), ("group", "id", "../../up"), ("group", "members", {})):
            good = json.dumps(crew.read_state(self.d))
            self.rewrite(lambda s: (s["members"][1] if where == "member" else s).update({field: value}))
            with self.assertRaises(crew.BadState, msg="%s=%r" % (field, value)):
                crew.read_state(self.d)
            code, out = self.run_cmd("remove", "ada", "--forget")
            self.assertEqual((code, json.loads(out)["ok"]), (1, False))
            with open(os.path.join(self.d, ".crew.json"), "w", encoding="utf-8") as f:
                f.write(good)

    def test_a_retired_record_is_checked_too(self):
        self.rewrite(lambda s: s.update(retired=[{"name": "../x", "agent": "codex"}]))
        with self.assertRaises(crew.BadState):
            crew.read_state(self.d)

    def test_roster_folders_take_plain_names_only(self):
        outside = os.path.join(self.home.name, "precious")
        os.makedirs(outside)
        for gid, name in (("..", "precious"), ("g1", ".."), ("g1", "a/b"), ("", "x"), ("g1", None)):
            with self.assertRaises(roster.Error):
                roster.kept(gid, name)
            with self.assertRaises(roster.Error):
                roster.drop_kept(gid, name)
        self.assertTrue(os.path.isdir(outside))
        self.assertTrue(roster.kept("0123456789ab", "web-server").endswith(os.path.join("0123456789ab", "web-server")))

    def test_a_card_or_export_outside_crews_folders_is_not_handed_over(self):
        import tempfile
        with tempfile.TemporaryDirectory() as other:
            secret = os.path.join(other, "id_rsa")
            with open(secret, "w") as f:
                f.write("PRIVATE")
            text = crew.handover(self.d, "ada", {"agent": "codex", "model": "m", "card": secret, "archive": secret})
            self.assertIn("没有留下交接卡", text)
            self.assertFalse(os.path.exists(crew.card_file(self.d, "ada")))
            self.assertFalse(os.path.exists(os.path.join(self.d, ".crew", "archive", "ada.md")))
            # the project's own .crew/ and the roster's store are where crew keeps them
            mine = os.path.join(self.d, ".crew", "cards", "old.md")
            os.makedirs(os.path.dirname(mine))
            with open(mine, "w", encoding="utf-8") as f:
                f.write(CARD)
            kept = os.path.join(roster.keep("g1", "ada"), "conversation-0a1b.md")
            with open(kept, "w", encoding="utf-8") as f:
                f.write("## 第 1 轮\n")
            text = crew.handover(self.d, "ada", {"agent": "codex", "model": "m", "card": mine, "archive": kept})
            self.assertIn("先读它留下的交接卡", text)
            self.assertTrue(os.path.exists(os.path.join(self.d, ".crew", "archive", "ada.md")))

    def test_symbolic_links_among_crews_files_are_refused(self):
        import contextlib
        import io
        import tempfile
        box = os.path.join(self.d, ".crew")
        os.makedirs(os.path.join(box, "cards"))
        with open(os.path.join(box, "cards", "ada.md"), "w") as f:
            f.write("x")
        self.assertTrue(crew.read_state(self.d))  # folders and files of its own are fine
        with tempfile.TemporaryDirectory() as other:
            for link, target in ((os.path.join(box, "cards", "bob.md"), os.path.join(other, "t")),
                                 (os.path.join(box, "outbox"), other),
                                 (os.path.join(box, "snap.git"), other),
                                 (os.path.join(self.d, "g-crew.command"), os.path.join(other, "rc"))):
                os.symlink(target, link)
                with self.assertRaises(crew.BadState, msg=link):
                    crew.read_state(self.d)
                os.remove(link)
            state_file, away = os.path.join(self.d, ".crew.json"), os.path.join(other, "s.json")
            shutil.move(state_file, away)
            os.symlink(away, state_file)
            with self.assertRaises(crew.BadState):
                crew.read_state(self.d)
            os.remove(state_file)
            shutil.move(away, state_file)
            # .crew itself: nothing is read through it, and nothing written
            shutil.rmtree(box)
            os.symlink(other, box)
            with self.assertRaises(crew.BadState):
                crew.read_state(self.d)
            with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                crew.store(self.d, {"group": "g", "members": []})
            code, out = self.run_cmd("task", "--now", "x")
            self.assertEqual((code, json.loads(out)["ok"]), (1, False))
            self.assertEqual(os.listdir(other), [])

    def test_the_intro_says_a_members_message_is_not_the_users_consent(self):
        state = crew.read_state(self.d)
        for m in state["members"]:
            self.assertIn("不算用户本人的同意", crew.intro_text(state, m, True))

