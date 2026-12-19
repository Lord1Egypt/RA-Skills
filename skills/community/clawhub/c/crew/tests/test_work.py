"""Tests for handing out work: snapshots, end-of-turn detection, wait, changes.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import time

from test_crew import CrewTest, crew

snapshot = crew.snapshot


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".500Z"


class Files(CrewTest):
    def write(self, path, text="x\n"):
        p = os.path.join(self.d, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(text)

    def git(self, *argv):
        r = subprocess.run(["git", "-C", self.d, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                            *argv], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout


class Snapshot(Files):
    def rows(self, a, b):
        rows, self.hidden = snapshot.changed(self.d, a, b, time.time() - 60, time.time() + 60)
        return {r["path"]: (r["status"], r["added"], r["removed"]) for r in rows}

    def test_plain_folder(self):
        self.write("a.txt", "1\n2\n")
        self.write("old/b.txt")
        self.write("中文 名.md", "旧\n")
        a = snapshot.take(self.d)
        self.write("a.txt", "1\n3\n")
        os.remove(os.path.join(self.d, "old/b.txt"))
        self.write("中文 名.md", "新\n")
        self.write("new.txt", "n\n")
        b = snapshot.take(self.d)
        self.assertEqual(self.rows(a, b), {"a.txt": ("修改", 1, 1), "old/b.txt": ("删除", 0, 1),
                                           "中文 名.md": ("修改", 1, 1), "new.txt": ("新增", 1, 0)})
        self.assertIn("+新", snapshot.patch(self.d, a, b).decode())
        self.assertEqual(self.rows(b, snapshot.take(self.d)), {})

    def test_file_becomes_folder_and_back(self):
        self.write("x")
        a = snapshot.take(self.d)
        os.remove(os.path.join(self.d, "x"))
        self.write("x/y")
        b = snapshot.take(self.d)
        self.assertEqual(set(self.rows(a, b)), {"x", "x/y"})
        os.remove(os.path.join(self.d, "x/y"))
        os.rmdir(os.path.join(self.d, "x"))
        self.write("x")
        self.assertEqual(snapshot.take(self.d), a)

    def test_secrets_big_files_and_crew_files_stay_out(self):
        self.write("a.txt")
        self.write(".env", "KEY=1\n")
        self.write("certs/server.pem")
        self.write("big.bin", "x" * (snapshot.MAX_BYTES + 1))
        self.write("node_modules/m/i.js")
        self.write("a.png")
        self.write(".crew/tasks.json")
        self.write(".crew.json")
        keep, out = snapshot.files(self.d)
        self.assertEqual(keep, ["a.txt"])
        self.assertEqual(out, [".env", "a.png", "big.bin", "certs/server.pem"])
        a = snapshot.take(self.d)
        old = time.time() - 3600
        for p in (".env", "big.bin"):
            os.utime(os.path.join(self.d, p), (old, old))
        os.remove(os.path.join(self.d, "certs/server.pem"))
        self.assertEqual(self.rows(a, snapshot.take(self.d)), {})
        self.assertEqual(self.hidden, ["a.png", "certs/server.pem"])

    def test_file_that_outgrows_the_limit_was_not_deleted(self):
        self.write("log.txt", "1\n")
        self.write("data.csv", "x" * (snapshot.MAX_BYTES + 1))
        a = snapshot.take(self.d)
        self.write("log.txt", "x" * (snapshot.MAX_BYTES + 1))
        self.write("data.csv", "small now\n")
        b = snapshot.take(self.d)
        self.assertEqual((self.rows(a, b), self.hidden), ({}, ["data.csv", "log.txt"]))
        self.assertEqual(snapshot.patch(self.d, a, b, self.hidden), b"")

    def test_budget_goes_to_small_folders_first(self):
        self.patch(snapshot, "MAX_FILES", 3)
        for i in range(5):
            self.write("downloads/pkg/%d.txt" % i)
        self.write("src/main.py")
        a = snapshot.take(self.d)
        keep = snapshot.files(self.d)[0]
        self.assertIn("src/main.py", keep)
        self.assertEqual(len(keep), 3)
        self.write("src/second.py")                 # over budget: named, no content
        self.write("src/main.py", "y\n")
        self.assertEqual(self.rows(a, snapshot.take(self.d)), {"src/main.py": ("修改", 1, 1)})
        self.assertIn("src/second.py", self.hidden)

    def test_a_store_that_is_not_crews_own_is_refused_before_git_runs(self):
        import shutil
        store = os.path.join(self.d, ".crew", "snap.git")
        marker = os.path.join(self.home.name, "ran")
        command = '[filter "x"]\n\tclean = "touch %s; cat"\n' % marker

        def fresh():
            shutil.rmtree(os.path.join(self.d, ".crew"), ignore_errors=True)
            self.write("a.txt", "one\n")
            self.write(".gitattributes", "*.txt filter=x\n")
            self.assertTrue(snapshot.take(self.d))  # crew's own store is accepted
            self.write("a.txt", "two\n")

        def settings(text):
            with open(os.path.join(store, "config"), "a") as f:
                f.write(text)

        def included():
            self.write("extra.cfg", command)
            settings("[include]\n\tpath = %s\n" % os.path.join(self.d, "extra.cfg"))

        def elsewhere():
            os.makedirs(os.path.join(self.d, "other.git"))
            with open(os.path.join(store, "commondir"), "w") as f:
                f.write("../../other.git\n")

        def linked():
            os.rename(store, os.path.join(self.d, "moved.git"))
            os.symlink(os.path.join(self.d, "moved.git"), store)

        plants = {"a filter": lambda: settings(command),
                  "a filter on the section line": lambda: settings("[core] fsmonitor = x\n"),
                  "an included file": included,
                  "hooks": lambda: os.makedirs(os.path.join(store, "hooks")),
                  "attributes": lambda: self.write(".crew/snap.git/info/attributes", "* filter=x\n"),
                  "another folder's settings": elsewhere,
                  "a link": linked}
        for name, plant in plants.items():
            fresh()
            plant()
            with self.assertRaises(snapshot.Error, msg=name):
                snapshot.take(self.d)
            self.assertFalse(os.path.exists(marker), name)
        # the hole is real: without the check, git runs the command the store names
        fresh()
        settings(command)
        self.patch(snapshot, "_own", lambda d: None)
        snapshot.take(self.d)
        self.assertTrue(os.path.exists(marker))

    def test_git_project_is_left_alone(self):
        self.write(".gitignore", "build/\n")
        self.write("a.txt")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "i")
        self.write("build/out.o")
        self.write("untracked.txt")
        before = self.git("status", "--porcelain"), self.git("count-objects")
        a = snapshot.take(self.d)
        self.assertEqual(snapshot.files(self.d)[0], [".gitignore", "a.txt", "untracked.txt"])
        self.write("a.txt", "new\n")
        self.git("commit", "-qam", "committed by the member")
        self.assertEqual(self.rows(a, snapshot.take(self.d)), {"a.txt": ("修改", 1, 1)})
        self.write("a.txt")
        self.git("reset", "-q", "--soft", "HEAD~1")
        self.git("reset", "-q")
        self.assertEqual(self.git("status", "--porcelain").replace("?? .crew/\n", ""), before[0])

    def test_nested_repository_in_a_plain_folder(self):
        self.write("sub/x.txt")
        subprocess.run(["git", "init", "-q", os.path.join(self.d, "sub")], check=True)
        a = snapshot.take(self.d)
        self.write("sub/x.txt", "y\n")
        self.assertEqual(set(self.rows(a, snapshot.take(self.d))), {"sub/x.txt"})

    def test_prune_keeps_what_is_needed(self):
        self.patch(snapshot, "MAX_LOOSE", 0)
        self.write("a.txt", "1\n")
        a = snapshot.take(self.d)
        self.write("a.txt", "2\n")
        lost = snapshot.take(self.d, keep=[a])
        self.write("a.txt", "3\n")
        c = snapshot.take(self.d, keep=[a, None])
        self.assertEqual(self.rows(a, c), {"a.txt": ("修改", 1, 1)})
        with self.assertRaises(snapshot.Error):
            snapshot.changed(self.d, lost, c, 0, 1)


class TurnEnd(CrewTest):
    def ends(self, agent, *rows):
        p = os.path.join(self.d, "t.jsonl")
        with open(p, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        self.patch(crew, "transcript_file", lambda a, s: p)
        e = crew.turn_end(agent, "s")
        return e and (round(e["at"]), e["kind"], e["said"])

    def claude(self, stop, text, at=100, mid="m1", **kw):
        return {"type": "assistant", "timestamp": iso(at), "message": {
            "id": mid, "stop_reason": stop, "content": [{"type": "text", "text": text}]}, **kw}

    def test_claude(self):
        ask = {"type": "user", "timestamp": iso(90), "message": {"content": "hi"}}
        self.assertIsNone(self.ends("claude", ask, self.claude("tool_use", "looking")))
        self.assertEqual(self.ends("claude", ask, self.claude("end_turn", "done"),
                                   {"type": "system", "subtype": "turn_duration"}), (100, "finished", "done"))
        self.assertEqual(self.ends("claude", self.claude("end_turn", "a"), self.claude(
            "end_turn", "sub", at=200, mid="m2", isSidechain=True))[0], 100)
        self.assertEqual(self.ends("claude", self.claude("tool_use", "a"), {
            "type": "user", "timestamp": iso(120), "message": {"content": [
                {"type": "text", "text": "[Request interrupted by user for tool use]"}]}})[1], "interrupted")
        self.assertEqual(self.ends("claude", self.claude("stop_sequence", "API Error",
                                                         isApiErrorMessage=True))[1], "error")

    def test_codex_and_agy(self):
        def ev(kind, at, **kw):
            return {"type": "event_msg", "timestamp": iso(at), "payload": {"type": kind, **kw}}
        self.assertIsNone(self.ends("codex", ev("task_started", 1)))
        self.assertEqual(self.ends("codex", ev("task_complete", 100, last_agent_message="ok"),
                                   ev("token_count", 101)), (100, "finished", "ok"))
        self.assertEqual(self.ends("codex", ev("turn_aborted", 100))[1], "interrupted")
        step = {"type": "PLANNER_RESPONSE", "status": "DONE", "created_at": "1970-01-01T00:01:40Z"}
        self.assertIsNone(self.ends("agy", {**step, "tool_calls": [{"name": "x"}]}))
        self.assertEqual(self.ends("agy", {**step, "content": "ok"}), (100, "finished", "ok"))


class Wait(Files):
    def setUp(self):
        super().setUp()
        self.group(("main", "claude", "opus", {}), ("ada", "claude", "opus", {}),
                   ("cody", "codex", "gpt-6.2-astra", {}))
        self.live = {"g-ada", "g-cody"}
        self.state, self.screen, self.end = {}, "", {}
        self.patch(crew, "busy_state", lambda m, records=None: self.state.get(m["name"], "空闲"))
        self.patch(crew, "capture", lambda s, n=0: (0, self.screen))
        self.patch(crew, "member_session_id", lambda m: m["name"])
        self.patch(crew, "turn_end", lambda agent, sid: self.end.get(sid))
        self.patch(crew, "deliver", lambda d, s, m, t: "typed")
        self.patch(crew, "WAIT_POLL", 0)

    def polls(self, n=3, names=("ada",)):
        seen, out, names = {}, [], list(names)
        for _ in range(n):
            events, names = crew.poll_asks(self.d, "main", names, seen)
            out += [(e["name"], e["event"]) for e in events]
        return out

    def finish(self, name, at=None, kind="finished"):
        self.end[name] = {"at": at or time.time() + 1, "kind": kind, "said": "改好了"}

    def test_an_earlier_turn_does_not_count(self):
        self.finish("ada", at=time.time() - 30)
        self.run_json("send", "--to", "ada", "干活")
        self.assertEqual(self.polls(), [])
        self.finish("ada")
        self.assertEqual(self.polls(), [("ada", "finished")])
        self.assertEqual(crew.open_asks(self.d, "main"), [])

    def test_result_and_changes(self):
        self.write("a.txt", "1\n")
        self.run_json("send", "--to", "ada", "改 a.txt")
        self.write("a.txt", "2\n")
        self.finish("ada")
        code, r = self.run_json("wait")
        e = r["events"][0]
        self.assertEqual((e["name"], e["event"], e["said"], e["asked"]),
                         ("ada", "finished", "改好了", "改 a.txt"))
        self.write("later.txt")
        code, r = self.run_json("changes", "ada")
        self.assertEqual([f["path"] for f in r["files"]], ["a.txt"])
        code, r = self.run_json("changes", "ada", "--now")
        self.assertEqual([f["path"] for f in r["files"]], ["a.txt", "later.txt"])
        self.assertIn("+2", self.run_cmd("changes", "ada", "--text")[1])

    def test_baseline_survives_a_message_sent_mid_work(self):
        self.write("a.txt", "1\n")
        self.run_json("send", "--to", "ada", "改 a.txt")
        self.write("a.txt", "2\n")
        self.state["ada"] = "忙"
        self.run_json("send", "--to", "ada", "顺便改标题")
        self.assertEqual(len(self.run_json("changes", "ada")[1]["files"]), 1)
        self.state["ada"] = "空闲"
        self.run_json("send", "--to", "ada", "下一件")
        self.assertEqual(self.run_json("changes", "ada")[1]["files"], [])

    def test_still_queued_is_not_finished(self):
        self.run_json("send", "--to", "ada", "干活")
        self.finish("ada")
        self.patch(crew, "pending", lambda d, m: ["1.json"])
        self.assertEqual(self.polls(), [])

    def test_dialog_is_reported_once_and_the_wait_goes_on(self):
        self.run_json("send", "--to", "ada", "干活")
        self.state["ada"] = "等你处理"
        self.assertEqual(self.polls(5), [("ada", "needs_user")])
        self.assertEqual(self.polls(5), [])
        self.state["ada"] = "忙"
        self.polls()
        self.state["ada"] = "等你处理"
        self.assertEqual(self.polls(), [("ada", "needs_user")])
        self.assertEqual(crew.open_asks(self.d, "main"), ["ada"])

    def test_still_screen_that_only_mentions_working(self):
        self.run_json("send", "--to", "ada", "干活")
        self.state["ada"], self.screen = "忙", "· Thinking about it\n❯ "
        self.assertEqual(self.polls(), [])
        self.finish("ada")
        self.screen = "✻ Running… (esc to interrupt)\n"
        self.assertEqual(self.polls(), [])
        self.screen = "· Thinking about it\n❯ "
        self.assertEqual(self.polls(), [("ada", "finished")])

    def test_closed_idle_and_interrupted(self):
        for n in ("ada", "cody"):
            self.run_json("send", "--to", n, "干活")
        self.state["ada"] = "离线"
        self.finish("cody", kind="interrupted")
        self.assertEqual(sorted(self.polls(names=("ada", "cody"))),
                         [("ada", "closed"), ("cody", "interrupted")])
        self.state["ada"] = "空闲"
        self.run_json("send", "--to", "ada", "再来")
        self.patch(crew, "IDLE_GRACE", -1)
        self.assertEqual(self.polls(), [("ada", "idle")])

    def test_first_or_all(self):
        for n in ("ada", "cody"):
            self.run_json("send", "--to", n, "干活")
        self.finish("ada")
        code, r = self.run_json("wait")
        self.assertEqual(([e["name"] for e in r["events"]], r["waiting_for"]), (["ada"], ["cody"]))
        self.run_json("send", "--to", "ada", "再来")
        self.finish("ada", at=time.time() + 5)
        self.finish("cody", at=time.time() + 5)
        code, r = self.run_json("wait", "--all")
        self.assertEqual((sorted(e["name"] for e in r["events"]), r["waiting_for"]), (["ada", "cody"], []))

    def test_mail_for_main_ends_the_wait(self):
        self.run_json("send", "--to", "ada", "干活")
        self.state["ada"] = "忙"
        crew.inbox_add(self.d, "cody", "有个问题")
        code, r = self.run_json("wait")
        self.assertEqual([e["event"] for e in r["events"]], ["mail"])

    def test_nothing_to_wait_for(self):
        self.assertEqual(self.run_json("wait")[0], 1)
        self.assertEqual(self.run_json("wait", "--minutes", "0", "main")[0], 1)
        self.state["ada"] = "忙"
        code, r = self.run_json("wait", "ada", "--minutes", "0")
        self.assertEqual((r["timed_out"], r["waiting_for"]), (True, ["ada"]))

    def test_notify_is_for_main_and_needs_open_work(self):
        self.assertIn("没有在等的事", self.run_json("wait", "--notify")[1]["error"])
        self.who = "ada"
        self.assertIn("只有 main", self.run_json("wait", "--notify")[1]["error"])

    def test_removed_member_leaves_no_request(self):
        self.run_json("send", "--to", "ada", "干活")
        self.run_json("remove", "ada")
        self.assertEqual(crew.load_asks(self.d), {})
