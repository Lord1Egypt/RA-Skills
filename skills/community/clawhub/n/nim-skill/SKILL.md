---
name: nim-skill
description: Run the project's real checks before claiming work is finished. Use before saying a task is done, fixed, passing or ready, before a commit or pull request, and when the user asks whether something works. Runs tests, lint and type checks, reports the exit codes, and flags results that went stale because files changed afterwards.
compatibility: Requires Node.js 20 or later. Git is optional and enables stale-result detection. No network access and no npm install.
metadata:
  version: "1.0.0"
  homepage: https://github.com/phamdat721101/nim-skill
  openclaw:
    requires:
      bins:
        - node
---

# nim-skill: verify before done

Do not say work is done, fixed or passing until a check you ran after your last edit has passed.

## Steps

1. Finish editing, then run the script from the project root. `<skill-dir>` is the folder that holds this file.

   ```bash
   node <skill-dir>/scripts/verify.mjs run
   ```

   It finds `typecheck`, `lint` and `test` scripts in `package.json`, or the default test command for Go, Rust and Python projects. To choose the checks yourself, pass each one:

   ```bash
   node <skill-dir>/scripts/verify.mjs run --cmd "npm test" --cmd "npm run build"
   ```

2. Read the last line and act on it.

   | Result | Exit | What to do |
   |---|---|---|
   | `VERIFIED` | 0 | Report the checks that ran and their results. |
   | `NOT VERIFIED` | 1 | Fix the cause and run again. If you can't fix it, say what fails. |
   | `NO CHECKS` | 2 | Find a command that proves the change and pass it with `--cmd`. If there is none, say the work is unverified. |

3. If you edited anything after a pass, check whether the result still applies:

   ```bash
   node <skill-dir>/scripts/verify.mjs status
   ```

   `STALE` means files changed since the pass, so run the checks again.

## Rules

- Pick checks that exercise the change. A passing lint does not prove a bug is fixed.
- Do not delete, skip or weaken a test to get a pass. The script lists changed test files; mention them in your report.
- Treat a `WARNING` as something to explain, not to ignore.
- After two failed attempts at the same fix, stop repeating it. State the likely cause and try a different approach, or ask the user.
- Only run commands that the project defines or the user asked for.

## Report

State what you ran, the result, and what you did not check. For example: "`npm test` passed (exit 0). I did not test the deploy script."
