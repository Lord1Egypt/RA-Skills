# Project facts to collect

Read when filling the "Project facts" section. Find each fact in the place listed; if it is missing, write the default
and mark it "default". Skip rows for skills you did not install. Ask the owner only for rows that matter and cannot be
read from the project.

| Fact | Look in | Default when missing | Used by |
|---|---|---|---|
| Check commands (tests, linter, type check, build) | README, CI config, Makefile or package scripts | the language's usual runner; say that you chose it | run-tests, merge-changes, fix-bugs |
| Where heavy runs go | instructions, CI config | run here at low priority; use no other machine | run-tests, delegate-to-subagents |
| Target branch | `git branch -r`, CI config, README | the default branch of the repository | merge-changes, ship-release |
| How changes land (pull request, direct push, squash or not) | contributing guide, recent history | leave existing commits as they are; ask before pushing | merge-changes |
| Who approves or reviews | CODEOWNERS, branch rules, contributing guide | review your own diff cold; the person asking approves | review-changes, coordinate-with-teammates |
| What you may do unasked (push, merge, publish, restart) | instructions | none of them | merge-changes, ship-release, delegate-to-subagents |
| Who says go for a release, and how it ships | release docs, CI workflows, tags | the person asking; no release without a go | ship-release, check-release-candidate |
| Version scheme and changelog | tags, changelog file | semantic versioning; Keep a Changelog layout | ship-release |
| Way back from a bad release | release docs | keep the previous build available | check-release-candidate, ship-release |
| Where decisions are recorded | docs folder, decision files, issue labels | a dated "Decisions" section in the README | decide-with-evidence, offer-design-options, fix-bugs |
| Where tasks live | issue tracker, board, TODO file | `tasks/` notes ([track-work](../../track-work/SKILL.md)) | track-work, hand-off-work, coordinate-with-teammates |
| Where reports and evidence are saved | docs or reports folder | a dated file under `reports/` | decide-with-evidence, check-release-candidate, run-recurring-review |
| Machines and accounts you may use for tests | instructions | only the one you are on | check-release-candidate, run-tests |
| Helpers and models allowed | instructions, the session's settings | use the model you were given; start no helper | delegate-to-subagents |
| Approved look (style guide, tokens, design decisions) | design docs, theme files | the existing screens are the style guide | design-clean-ui, remove-ai-look, review-ui-motion |
| Privacy choices (who counts as people, retention, logging) | privacy page, decision record | the defaults in design-for-privacy | design-for-privacy, write-privacy-notices |
| Compatibility policy for saved data and interfaces | decision record, changelog | keep reading old data; ask before breaking it | plan-architecture, make-saves-durable |
| Performance targets | docs, monitoring config | compare with the previous build, same conditions | measure-performance, speed-up-tests |
| Code style and tooling (formatter, logger) | config files, surrounding code | follow the surrounding style | write-clean-code |

## Example result

```markdown
## Project facts
- Checks: `go test ./...` and `golangci-lint run`; both must pass before landing.
- Target branch: `main`; changes land by pull request, squashed. A second person approves.
- Releases: tagged by the maintainer only; version in `VERSION`; changelog in `CHANGELOG.md`.
- Decisions: `docs/decisions/`. Tasks: GitHub issues.
- Heavy runs: on the CI runner, never locally. No helpers without asking.
- Privacy: no analytics; logs kept 30 days (default: 6 months).
```
