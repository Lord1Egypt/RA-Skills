# README and developer docs
Use when: repository READMEs, test names, changelogs, migration notes and deprecation notices in a codebase. For API reference, CLI help and config reference entries, use `api-reference.md`.

## Specific checks
- Start with what it is, who it is for, how to install it, and the smallest example that runs. Compare each command and option with the repo.
- Verify every claim against the diff, code or config. If you cannot check a claim, say so or turn it into a question.
- Keep commands, identifiers, flags, versions, paths, environment variables, error codes, links and defaults unchanged. Docstring tags, types and examples that build docs or run as tests stay.
- For endpoint, SDK, CLI help and config reference entries, use `api-reference.md`; open-source READMEs still state install, the smallest runnable example and limits.
- CLI help: what the command does in the first line, then usage, flags with defaults, one example that runs. Keep exit codes and error strings that scripts match.
- Test name: the behaviour and the condition, "rejects an expired token", not "test token 1" or "works". Keep the runner's naming style; do not rename tests or fixture strings unless asked.
- Limits and "experimental" stay in. So do security warnings, prerequisites and AI-use notes.
- Changelog: what the user notices and what they must do. Breaking changes come first.
- Migration note: what changed, who is affected, what to do (with a command or example), the deadline or version, and what happens if nothing changes. Never call a breaking change "seamless".

## Avoid
- "production-ready", "blazing fast", "powerful, seamless and robust CLI that empowers developers to effortlessly manage..." without a number or test.
- The feature list with a bold label on every line, a file tree nobody needs, sections for things that do not exist.
- "Now uses the new API" history, "simply", "just", "easily".
- Template closers such as "Happy coding!", "Semoga alat ini membantu", "Gimana menurut kalian?" and "Let me know what you think" in a developer README; end at limits, licence or the next concrete step.

## Example
Before: "Tidemark is a powerful, seamless and robust CLI that empowers developers to effortlessly manage database migrations."
After: "Tidemark runs database migrations from the command line. Each migration runs in a transaction, except on MySQL."
