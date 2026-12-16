# Landing several changes at once

- Start from one current base.
- Before combining, record each change's revision and which other changes it depends on (a test for a layout change
  belongs with that change).
- When one change alters a shared interface or a caller, run a focused check or build for that path before the
  combined run.
- Keep commits identifiable, so a failure can be isolated.
- If a repeatable failure sits in one change and the project allows landing the rest, drop that change and what depends
  on it, rebuild from the base and check the new exact candidate.
