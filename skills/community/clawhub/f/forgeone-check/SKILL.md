---
name: forgeone-check
description: Finds out whether a software project really works on a machine other than this one. Copies it to an empty folder, installs it from scratch without personal environment variables, runs its build, tests and start command, and writes a report. Use before a handover, release, demo or pull request, or when the user asks whether a project "works from a clean install", why it only works on their machine, or whether "all tests pass" is true. Skip for writing new code and for one-line edits.
compatibility: Needs an agent that can edit files and run commands, and Python 3.8+. Git is recommended. Plus whatever the project itself needs, such as Node.js.
metadata:
  version: "1.0.1"
  openclaw:
    requires:
      anyBins:
        - python3
        - python
---

# ForgeOne Check: does it work from a clean copy?

A project that runs here can still fail for the next person: a package installed globally, a file git ignores, a variable set months ago, a test command that runs no tests. This skill finds those by installing the project the way a stranger would.

**The rule:** `clean_check.py` decides the result, not you. Report it in its own words, including the gaps.

## 1. Read the project

Find how it is meant to be installed, built, tested and started: README, package manifest, lock file, CI file. Use the commands the project documents. If the documented command is wrong, that is a finding, so report it instead of quietly using a better one.

## 2. Write the plan

Create `.forgeone/plan.json` in the project folder:

```json
{
  "project": "Task API",
  "setup": ["npm ci"],
  "gates": [
    {"id": "build", "run": "npm run build"},
    {"id": "tests", "run": "npm test", "kind": "test"},
    {"id": "starts", "serve": "npm start", "ready": "listening", "run": "curl -fsS http://127.0.0.1:3000/health"}
  ],
  "criteria": [
    {"id": "C1", "text": "The test suite passes", "gates": ["tests"]},
    {"id": "C2", "text": "npm start serves the API on port 3000", "gates": ["starts"]},
    {"id": "C3", "text": "Payments settle", "manual": "Needs a live payment account"}
  ]
}
```

- `criteria` are the claims worth checking: what the README, the pull request or the user says works. Use `manual` for a claim no command can check here.
- `references/gates.md` has every field and ready-made checks for Node, Python, Go, Rust, Java, browsers and databases.
- Never put a real secret in the plan. If the project cannot run without one, say so with `blocked`.

`scripts/clean_check.py` is one standard-library Python file. It opens no network connection itself and never edits source files. The project's own install command may use a package registry, and its commands run with the user's normal permissions, so only check projects the user trusts.

```
python <path>/clean_check.py check     is the plan sound?
python <path>/clean_check.py run       quick pass in the project folder
python <path>/clean_check.py prove     the real check, in a clean copy
```

## 3. Run it

`prove` takes from half a minute to several minutes. Run it in the background if the host limits command time.

- **FAILS CLEAN:** something does not work for a new user. Read the first real error in the output, or the log in `.forgeone/logs/`.
- **WORKS WITH GAPS:** every required check passed, but something is unproven or suspicious.
- **WORKS CLEAN:** every check passed from an empty folder.

If a check passes in `run` and fails in `prove`, the project depends on something it does not declare. That difference is the most useful thing this skill finds.

## 4. Fix only what was asked

If the user asked for a check, report and stop. If they asked for a fix, correct the project and not the check: declare the dependency, commit the missing file, document the variable. Never delete, skip or loosen a test to get past a failure. Then run `prove` again, because any edit makes the earlier result out of date.

## 5. Report

1. The result line from the script, word for word.
2. For each failure: what a new user would see, the cause, and the smallest fix.
3. Everything listed under "Known gaps".
4. Where the evidence is: `CLEAN_CHECK.md`.

This shows that the listed checks passed on that exact code. It does not show that the tests are good, that the code is free of bugs, or that it is secure. Say so if the user treats it as more.
