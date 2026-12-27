---
name: upgrade-deps
description: >-
  Upgrade project dependencies with evidence that each bump is safe for this repo — patch, minor and major bumps, security fixes, and dependabot PRs — and report per package what changed, what backs "safe", and what is blocked or untested. Use this skill whenever the user says "upgrade dependencies", "update packages", "bump <package>", "is it safe to upgrade", "update to the latest", "fix the npm audit", "dependabot PR review", or "/upgrade-deps" — even if they don't explicitly say "dependency skill". Do not use for adding a NEW dependency (that's a design decision — use plan-and-build) or diagnosing a breakage after an upgrade already happened (use diagnose).
---

# Upgrade Deps

Upgrade dependencies with evidence behind every "safe". A green build covers only the typed surface; changed defaults, dynamic access and reflection break at runtime. So each claim rests on a changelog that was read, a search that was run, or a suite that passed.

If the repo has no tests, say up front that safety can't be checked beyond compilation, and ask whether to proceed or pin a minimal net first (`write-tests`, if installed).

## Workflow

1. **Inventory from tools.** Versions you remember are out of date, so name a "latest" only if a tool or registry just returned it. Use `npm outdated` (it exits non-zero when packages are stale; that isn't a failure), `dotnet list package --outdated`, `pip list --outdated`, `cargo outdated` (a plugin that may be missing) or `go list -u -m all`, and quote the output. If the command isn't available, query the registry or ask. Separate direct from transitive packages; a transitive one usually moves with its parent or the lockfile.

2. **Confirm the scope.** If the user didn't say, and there are more than 5 outdated packages, any major bump, or more than one manifest type, ask once: everything, security only, or specific packages. Sort the list into patch/minor and major.

3. **Lock the baseline.** Run the full suite (single-run mode) and the build, and quote both. If anything is red, stop and tell the user, since later failures couldn't be attributed.

4. **Read the release notes for every major**, across all the versions crossed (v2 to v4 includes v3's breaking changes), and check for an official codemod. If you find no changelog, say so and mark the confidence as test coverage alone. If no test exercises the package either, ask before applying that bump.

5. **Check each breaking change against the repo.** Search for the removed API, renamed key or changed option. Cite each call site, which becomes a migration edit, or quote the empty search: "no usage — repo grep for `<symbol>` returned nothing". Changed defaults, stricter parsing and timezone or locale changes don't show up in a search. List those as **runtime risks**, each with the test that would catch it, or none.

6. **Upgrade in batches.** Patch and minor bumps go together, then tests and build. Majors go one package at a time: the bump, its migration edits (review a codemod's output like any other change), tests and build quoted, commit. Ask once before the first commit unless commits are already authorized, and follow the repo's existing commit style; use [`conventional-commits`](../conventional-commits/SKILL.md) only if the log does or there is no convention. Keep unrelated refactors out of these commits.

   If a batch goes red, make one fix that addresses the error. If it is still red, revert the bump, mark the package **blocked** with the quoted error, and continue with the rest.

7. **Keep the lockfile honest.** Regenerate it with the ecosystem's tool and commit it with the manifest. Don't use `--force`, `--legacy-peer-deps` or `--ignore-engines` without showing the user the conflict being overridden and getting a yes. For a transitive CVE with no direct bump available, use the override mechanism (`overrides`, `resolutions`, central package management) and report it as a pin to revisit. Follow the repo's pinning policy.

8. **Report**, leading with what the user has to decide:

   ```
   | Package | From → To | Breaking changes (evidence) | Migration edits | Tests |
   |---|---|---|---|---|
   | <name> | <v-old> → <v-new> | <changelog §/grep quote, or "no usage — grep for `<symbol>` empty"> — <verified / inferred / assumed> | <file:line edits, or none> | <suite summary line, or "not run"> |

   **Blocked:** <package> — <quoted error, or none>
   **Runtime risks (no test covers):** <risk, or none>
   **Held back deliberately:** <package> — <reason, or none>
   ```

   `verified` means the changelog was fetched, the search quoted and the suite observed; "no changelog located" is `assumed`. A table with no breaking changes is a common, valid result.
