---
name: check-release-candidate
description: Decides whether a build may replace the installed or deployed version, or go to testers or users, in one GO / NO-GO report with evidence per check. Use before switching your own install or deployment, before sending a build to anyone, and when asked "is it ready", "can we switch" or "is this safe to install".
---

# Check a release candidate

Each check exists because a build once passed something looser: a launch worked while the installer still listed the
old product; a service came up while its version endpoint still reported the previous build. This skill decides
whether a build is ready. It installs, deploys or sends nothing unless you were asked to, and the project's own
release rules come first.

## The work

Write one read-only, dated report with a verdict: **GO**, **NO-GO** or **NEEDS-REVIEW**, and one row per check with
evidence: revision, artifact hash, system, steps, and a log or screenshot. Skip checks that do not apply to what
ships and say why.

Rows to cover, on the package bytes: every start path, a first run on empty state, an upgrade from the previous
release, run-time lookups, the version shown, and speed if the project tracks it
([the rows in detail](references/package-rows.md)). Each start path must start the new build
([start paths by kind of product](references/start-paths.md)).

Name the way back before switching: roll back, or fix forward with a new build. The project's policy decides; with
none, keep the previous build available. Widen gradually: a test setup, then you or a small group, then everyone.

## Traps

- A rebuilt "same" build is a different build. The build under test is one commit that passed the project's required
  checks, built once, with hashes matching the payload tested.
- A build can pass with the right code and still show the previous version number.
- A row without evidence has not passed.
- Say "live" only after checking that it is ([merge-changes](../merge-changes/SKILL.md)).

## Done when

The report has a verdict and evidence in every row. Generate the hand-over message from it: what is new (a few plain
highlights, each starting with a verb, no test steps), how to open or use it, what is not in it yet, and "reply with
what happened and the build version", so feedback names the build. Publishing comes after:
[ship-release](../ship-release/SKILL.md).

## Read more

- [references/package-rows.md](references/package-rows.md): when filling in the rows.
- [references/start-paths.md](references/start-paths.md): when listing the ways the product starts.
- [references/trial-install.md](references/trial-install.md): when giving someone a build to try next to their real
  install.
- [references/windows-installers.md](references/windows-installers.md): when the product ships a Windows installer.
- [references/testing-on-remote-windows.md](references/testing-on-remote-windows.md): when running installers or GUI
  checks on a remote Windows machine you were given.
