"""Tests for model advice: the user's preference for a task first, then remaining quota.

Run from the skill directory: python3 -m unittest discover -s tests
"""
import contextlib
import io
import json
import os

from test_crew import CrewTest, crew

advise = crew.advise
EVERY = [("codex", "gpt-6.3-astra"), ("codex", "gpt-6.2-astra"), ("codex", "gpt-6-astra"),
         ("codex", "gpt-6-luna"), ("agy", "gemini-4-neon"), ("agy", "gemini-4-carbon"),
         ("agy", "claude-opus-5-5"), ("claude", "fable"), ("claude", "opus")]
MENU = [("codex", "gpt-6.3-astra"), ("codex", "gpt-6.2-astra"), ("agy", "gemini-4-neon"),
        ("agy", "gemini-4-carbon"), ("claude", "fable"), ("claude", "opus")]


def opts(rows):
    return [{"agent": a, "model": m, "label": m, "efforts": ["high"]} for a, m in rows]


def quota(codex=80, gemini=90, claude=50):
    q = {"codex": {"pools": [{"label": "5 小时", "remaining": codex}]},
         "agy": {"pools": [{"label": "Gemini", "scope": "gemini", "remaining": gemini},
                           {"label": "第三方", "scope": "3p", "remaining": 100}]},
         "claude": {"pools": [{"label": "5 小时", "remaining": claude}]}}
    return {a: v for a, v in q.items() if v["pools"][0]["remaining"] is not None}


def roles(**tasks):
    t = {"main": {"label": "统筹"}, "coding": {}, "eval": {}, "frontend": {}}
    for k, v in tasks.items():
        t[k] = dict(t.get(k) or {}, **v)
    return {"tasks": t, "policy": {"min_quota": 20, "avoid_for_members": []}}


class Advise(CrewTest):
    def models(self, res):
        return [r["model"] for r in res["candidates"]]

    def test_newest_version_first(self):
        names = ["gpt-6-astra", "claude-opus-5-5", "gpt-6.3-astra", "opus", "gpt-6.2-astra"]
        self.assertEqual(sorted(names, key=advise.version_key),
                         ["opus", "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-astra", "claude-opus-5-5"])

    def test_preference_first_then_quota(self):
        r = advise.advise("eval", opts(MENU), quota(), roles(eval={"prefer": ["astra"]}))
        self.assertEqual((r["pick"]["model"], r["pick"]["tier"]), ("gpt-6.3-astra", "偏好"))
        self.assertEqual(self.models(r), ["gpt-6.3-astra", "gemini-4-neon", "gemini-4-carbon",
                                          "gpt-6.2-astra", "fable", "opus"])
        self.assertEqual([c["preferred"] for c in r["candidates"]], [True] + [False] * 5)
        self.assertIsNone(r["note"])

    def test_several_preferences_keep_their_order(self):
        r = advise.advise("frontend", opts(MENU), quota(), roles(frontend={"prefer": ["carbon", "fable"]}))
        self.assertEqual(self.models(r)[:2], ["gemini-4-carbon", "fable"])
        self.assertIn("第 2 选择", r["candidates"][1]["why"])

    def test_an_entry_can_name_its_cli(self):
        every = opts(EVERY)
        r = advise.advise("coding", every, quota(), roles(coding={"prefer": ["agy/opus"]}))
        self.assertEqual((r["pick"]["agent"], r["pick"]["model"]), ("agy", "claude-opus-5-5"))
        r = advise.advise("coding", every, quota(), roles(coding={"prefer": ["claude/opus"]}))
        self.assertEqual((r["pick"]["agent"], r["pick"]["model"]), ("claude", "opus"))
        r = advise.advise("coding", every, quota(), roles(coding={"prefer": ["opus"]}))
        self.assertEqual((r["pick"]["agent"], r["pick"]["model"]), ("claude", "opus"))  # the alias is the newest

    def test_short_of_quota_goes_last(self):
        r = advise.advise("eval", opts(MENU), quota(codex=5), roles(eval={"prefer": ["astra"]}))
        self.assertEqual(r["pick"]["model"], "gemini-4-neon")
        last = r["candidates"][-2:]
        self.assertEqual([(c["model"], c["tier"]) for c in last],
                         [("gpt-6.3-astra", "额度不足"), ("gpt-6.2-astra", "额度不足")])
        self.assertIn("只剩 5%", last[0]["why"])

    def test_unknown_quota_keeps_the_option(self):
        r = advise.advise("eval", opts(MENU), {}, roles(eval={"prefer": ["astra"]}))
        self.assertEqual((r["pick"]["model"], r["pick"]["quota"]), ("gpt-6.3-astra", None))
        self.assertEqual(len(r["candidates"]), 6)

    def test_avoid_missing_and_no_preference(self):
        r = advise.advise("eval", opts(MENU), quota(),
                          roles(eval={"prefer": ["sol", "neon"], "avoid": ["carbon"]}))
        self.assertEqual((r["not_on_offer"], r["pick"]["model"]), (["sol"], "gemini-4-neon"))
        self.assertNotIn("gemini-4-carbon", self.models(r))
        r = advise.advise("main", opts(MENU), quota(), roles())
        self.assertEqual((r["pick"]["model"], r["prefer"]), ("gemini-4-neon", None))   # most quota left
        self.assertIn("没有指定偏好", r["note"])
        self.assertIn("未知任务类型", advise.advise("nope", opts(MENU), quota(), roles())["error"])

    def test_shortlist_adds_what_is_preferred_outside_the_menu(self):
        menu, every = opts(MENU), opts(EVERY)
        got = advise.shortlist("eval", menu, every, roles(eval={"prefer": ["luna", "astra"]}))
        self.assertEqual([o["model"] for o in got][len(menu):], ["gpt-6-luna"])

    def test_a_family_name_is_its_plainest_newest_model(self):
        rows = opts(EVERY + [("codex", "gpt-6.4-astra-mini")])
        self.assertEqual([advise.family(n) for n in ("gpt-6.3-astra", "claude-opus-5-5", "opus")],
                         ["gpt-astra", "claude-opus", "opus"])
        self.assertEqual([o["model"] for o in advise.fitting("astra", rows)],
                         ["gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-astra"])        # not the mini
        self.assertEqual(advise.fitting("astra-mini", rows)[0]["model"], "gpt-6.4-astra-mini")
        self.assertEqual(advise.fitting("nope", rows), [])

    def test_spawn_and_review_take_a_family_name(self):
        self.patch(crew, "_options", lambda agent: [o for o in opts(EVERY) if o["agent"] == agent])
        for agent, said, got in (("codex", "astra", "gpt-6.3-astra"), ("codex", "gpt-6.2-astra", "gpt-6.2-astra"),
                                 ("agy", "neon", "gemini-4-neon"), ("agy", "neon-high", "gemini-4-neon"),
                                 ("claude", "opus", "opus"), ("claude", "claude-opus-5-5", "claude-opus-5-5")):
            self.assertEqual(crew.member_model(agent, said, "high"), got, said)
        for said, got in (("astra", ("codex", "gpt-6.3-astra")), ("neon", ("agy", "gemini-4-neon")),
                          ("opus", ("claude", "opus")), ("agy/opus", ("agy", "claude-opus-5-5"))):
            self.assertEqual(crew.pick_model(None, said)[:2], got, said)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            for agent, said in (("codex", "gpt"), ("agy", "nope"), ("agy", "neon-max")):
                with self.assertRaises(SystemExit):
                    crew.member_model(agent, said, "max" if said == "neon-max" else "high")
        self.assertIn("不止一个系列", out.getvalue())

    def test_command(self):
        path = os.path.join(self.d, "roles.json")
        with open(path, "w") as f:
            json.dump({"tasks": {"main": {"prefer": ["claude/fable"]}, "coding": {"prefer": ["claude/opus"]},
                                 "eval": {"prefer": ["codex/astra"]}, "frontend": {"prefer": ["agy/neon"]}}}, f)
        self.patch(advise, "ROLES", path)
        self.patch(advise, "quota", lambda agents, **kw: quota())
        self.patch(crew, "all_options", lambda: opts(EVERY))
        self.patch(crew, "menu_options", lambda: opts(MENU))
        want = {"main": ("claude", "fable"), "coding": ("claude", "opus"),
                "eval": ("codex", "gpt-6.3-astra"), "frontend": ("agy", "gemini-4-neon")}
        for task, pick in want.items():
            args = crew.build_parser().parse_args(["advise", "--task", task])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                args.fn(args)
            r = json.loads(buf.getvalue())
            self.assertEqual((r["pick"]["agent"], r["pick"]["model"]), pick, task)
            self.assertNotIn("rankings", r)
