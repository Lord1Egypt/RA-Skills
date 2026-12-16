---
name: fix-bugs
description: Fixes a reported bug at its root cause and proves it. Use when something is broken, wrong, slow or intermittent, a test fails for an unknown reason, a fix did not hold, or before saying "fixed".
---

# Fix bugs

Fix the cause once, where the rule lives, and prove it on the path people use.

## The work

1. **Capture the case:** the exact action, expected and actual result, version, environment and starting state (data,
   settings, time). Read earlier fixes for the area and the project's recorded decisions (design notes, issues,
   history). Keep approved behaviour unless it is the defect, and ask before removing a feature.
2. **Reproduce on the current code before editing.** Find the first wrong value or state, and explain why the failing
   input reaches it and a working input does not. Keep several causes open until each is checked; similar failures can
   have separate causes. Reproduce timing or load problems under the same load.
3. **Find everything that shares the cause:** helpers, duplicated rules, every real caller, and siblings that use the
   same rule (other endpoints, screens, jobs, commands, notebook cells). Check the original path, one sibling that
   shares the rule and one that is meant to differ. Fix the cause once, at the source.
4. **Keep the fix and its check together** (one commit, if you commit). Run the changed tests and the project's
   required checks ([run-tests](../run-tests/SKILL.md)), then verify what people actually run: the deployed service,
   the installed app, the script as invoked.
5. **Report** the cause, the paths fixed, the before and after proof, and what still needs proof.

## Traps

- The bug may be in the data, not the code. Make the code report the bad input, and ask whoever owns the data to correct
  it; do not guess the right value.
- A check that cannot fail proves nothing. It must be red on the old code, or on the defect reproduced in a fixture.
- A passing run proves only what it ran. Ask which revision it ran on, which entry point it used, and whether the same
  command failed before the fix.
- Another agent's or person's claim of "fixed" is unverified until you have checked it against the diff and a run of
  your own.

## Done when

You ran the proving command fresh, read its full output and exit status, and verified the original case, an affected
sibling, the running version and the preserved behaviour. Otherwise the bug stays open; say which part is unverified.

## Read more

- [references/examples.md](references/examples.md): when a bug keeps coming back, a timing test measures the wrong
  event, a result differs between runs, or a tool writes somewhere unexpected.

## Credit

The verify-before-claiming discipline is shaped by the verification guidance in obra/superpowers (MIT).
