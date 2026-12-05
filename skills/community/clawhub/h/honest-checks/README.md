# Honest Checks

An OpenClaw skill for writing and auditing health checks, deploy gates, monitors and drift detectors —
the scripts whose *silence* is supposed to mean "all clear".

The central idea: **a check that cannot run and does not say so is indistinguishable from "nothing to
report".** Collapsing states is invisible unless you look for it deliberately, and a correct-looking
output is not evidence of correctness.

Covers three states with distinct exit codes, `CANNOT_RUN` on unknown shape, fail-closed branches,
failure classification by signature, self-testing the parser *and* the self-test itself, identity-keyed
waits, and read-back proof for any claim about completed work.

## Install

```bash
clawhub install @UID-2/honest-checks
```

Or copy `SKILL.md` into your skills directory.

## Licence

MIT.
