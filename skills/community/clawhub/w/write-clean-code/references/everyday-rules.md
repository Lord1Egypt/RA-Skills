# Everyday rules

Beyond names, visible failures, tools and leftovers, which are in SKILL.md.

- **Small units.** One job per function. Separate interface, workflow, rules and input/output in proportion to the
  project: a fifty-line script is one file of small functions. Larger structure:
  [plan-architecture](../../plan-architecture/SKILL.md).
- **Logs.** Log through the project's logger with levels (debug, info, warning, error), not prints. Include context to
  find the case (a request or job id), log an error once where it is handled, and never log secrets, personal data or
  whole payloads.
- **Documentation.** The lockfile tells which version is in use. Note deprecations. If you cannot reach the official
  documentation, say what is unverified.
- **Comments** explain why (a constraint, a trap, a decision), not what; update or delete them with the code.
- **Scale.** Where the project has them, also a version bump or changelog ([ship-release](../../ship-release/SKILL.md)),
  type annotations, coverage targets and structured log formats. A small script needs none of them.
