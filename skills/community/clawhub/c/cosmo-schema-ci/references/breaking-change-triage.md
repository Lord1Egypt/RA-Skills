# Breaking-Change Triage & Publish-Race Diagnosis

## 1. Real Breaks vs. Safe Overrides
| Change Kind | Default Risk | Safe Action |
| :--- | :--- | :--- |
| `FIELD_ADDED`, `FIELD_TYPE_CHANGED` (Nullable -> NonNull output) | Safe | Merge normally. |
| `ENUM_VALUE_ADDED` | Dangerous / often false-positive | Confirm clients handle unknown enum values; safe to override if yes. |
| `FIELD_REMOVED`, `TYPE_REMOVED`, `ENUM_VALUE_REMOVED` | Breaking | Check traffic over full retention window; deprecate first, remove only at zero usage. |
| Shared type change across 2+ subgraphs | Breaking if uncoordinated | Add with `@inaccessible` in all subgraphs -> deploy -> remove `@inaccessible`. |

## 2. Detecting Concurrent Publish Races
If a schema check reports an incompatible-type error that contradicts what is currently in Git:
1. Check whether another subgraph pipeline published while the check was running.
2. Verify the exact `--schema` path and `--cwd` passed to the check step.
3. Re-run the check against fresh registry state before changing CLI versions.
