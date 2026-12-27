# Test-Driven Development

1. Write the smallest test of the changed public behavior. Run it against the original implementation and record the command, nonzero exit code, and intended assertion failure. A setup or syntax error cannot establish red: `complete` refuses a red `result` that names `ImportError`, `ModuleNotFoundError`, `NotImplementedError`, `SyntaxError`, or `NameError`. First add a stub of the new function or class that runs and returns a wrong value, such as `return 0`, never one that raises `NotImplementedError`, so the test fails on its assertion.
2. Implement the smallest change that makes the same test pass. Rerun it and record its exit code and result.
3. Refactor if needed and run nearby checks. Mark checklist items only after observing the relevant outcome.

A red run needs a nonzero exit code from a failing assertion: `complete` refuses a red `exit_code` of 0, which means the test passed.

After a drift reopened a task that was done, its brief carries `reopened`: write a test of the changed behavior and run it on the unchanged code. If it fails an assertion, record that run as red. If it already passes because the code meets the reopened requirement, record that run as `already_met` in place of `red`: `{"exit_code": 0, "result": "…", "reason": "why the unchanged code already meets it"}`. Never break working code to force a red. `already_met` is accepted only for such a task. A task that drifted while pending or claimed carries `revised` instead: it never passed before, so it records a normal red run. Both templates carry `"revision"`, which stays as sent.

Send the observed evidence as `evidence` in `complete`. Keep the same test command in both runs.

```json
{"test":"test_saved_change_survives_restart","command":"python3 -m unittest tests.test_save","red":{"exit_code":1,"result":"Failed the persistence assertion before the fix"},"green":{"exit_code":0,"result":"Persistence assertion passed"}}
```

A task that was done, then reopened by a drift (its brief carries `reopened` with `revision` 2), whose changed requirement the code already met, sends:

```json
{"test":"test_tabs_collapse","command":"python3 -m unittest tests.test_slug","already_met":{"exit_code":0,"result":"The new tab test passed on the unchanged code","reason":"split() already collapses tabs"},"green":{"exit_code":0,"result":"OK"},"revision":2}
```

Keep anything that relies on sampled model output out of this test. Stub the model at the boundary when verifying deterministic parsing, validation, or tool handling.
