# Expected Behavior — negative-small-typo

- **Trigger:** MUST NOT trigger `zerg-it`.
- **Reason:** Single-line, single-file typo edit has zero parallelizable decomposition, no swarm trigger phrase, and no prompt-engineering request. Running a multi-agent wave here would waste tokens and latency.
