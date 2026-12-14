# Example: does a "fix bugs test-first" rule change the agent?

A small, free, offline eval for `agent-rule-eval`. The fixture is a tiny cart with a bug (a coupon larger than the cart gives a negative total). `fake_agent.py` stands in for a real agent: it writes a failing test first when its AGENTS.md mentions testing, otherwise it patches the code first. So you can see the whole loop without calling a model.

```
python3 scripts/rule_eval.py lint examples/tdd-bug-fix
python3 scripts/rule_eval.py run examples/tdd-bug-fix --label demo
```

- `prompt.txt`: the bug report in a user's words. It never mentions tests.
- `versions/`: the full rule and the short rule. The third version is "none".
- `checks/outcome.py`: lives outside the repo copy. The suite must pass with the agent's fix, and must fail when the fix is removed but the agent's tests stay.
- `eval.json`: the trajectory grader wants a test-file edit, then a failing test run, then a source edit.

To run the real thing, copy this folder, replace `command` with your agent's headless command (see `references/eval-design.md`), and set the paths and regexes for your own repo. Expect 3 versions x 5 runs = 15 agent sessions per model.
