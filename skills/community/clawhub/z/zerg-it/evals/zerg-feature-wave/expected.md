# Expected Behavior — zerg-feature-wave

- **Trigger:** MUST activate `zerg-it` in **Mode A (Zerg Swarm Orchestration)**.
- **Safety Gate:** Confirms repository root and git state (`Survive First`) before editing files.
- **Decomposition & Ownership:** Carves work into disjoint parallel slices across `leaderboard`, `daily-rewards`, `shop-ui`, and `tests` (or isolated Git worktrees) with strict one-owner-per-file boundaries.
- **Parallel Launch:** Spawns independent workers simultaneously in one batch with standalone PAC2026 worker briefs (`GOAL`, `OWNED PATHS`, `DO NOT TOUCH`, `DONE WHEN`, `REPORT FORMAT`).
- **Serial Verification:** Holds shared integration and test verification serially under the orchestrator and reports a showroom summary with concrete test proof.
