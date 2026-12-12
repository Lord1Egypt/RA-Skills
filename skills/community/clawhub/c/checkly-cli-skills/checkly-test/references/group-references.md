# Existing-group references in test sessions

Use `group: CheckGroupV2.fromId(123)` or `group: CheckGroupV1.fromId(123)` to reference an existing numeric group ID without managing the group (`CheckGroup` is the legacy export of `CheckGroupV1`). Both produce a `CheckGroupRef`. Do not supply the removed construct property `groupId`, replace the reference with an empty group, or set the authoring property `group: null` to repair a run error.

CLI **10.7.1+** preserves the following test-run payload distinctions:

| Authored membership | Synthesized run-job `group` | Meaning |
|---|---|---|
| `CheckGroupV2.fromId(123)` or `CheckGroupV1.fromId(123)` | `null` | Existing group; the check's `groupId` reference identifies it. |
| No group | `undefined` (omitted from JSON) | No inline group definition or group reference. |
| Locally declared group | Object with content hashes stripped | Inline group definition, including its name. |

The run-job `group` is a transport field, distinct from the construct's `group` property. `CheckGroupRef.synthesize()` returns `null`; `stripContentHashes()` spreads its argument into an object. Passing that null through the helper produces `{}`, which the API treats as a full group definition and rejects for having no name. The fixed runner bypasses the helper for null/undefined while continuing to strip check and declared-group content hashes.

If a test using an existing group fails with `checkRunJobs[0].group.name is required`, check the effective project CLI version and use **10.7.1+**. A version-qualified launcher can delegate to the project's installed CLI, so changing only the launcher may not change the executing version. Keep the valid reference and intended membership; do not create, rename, adopt or redeploy the group as a workaround. [Official failure diagnosis](https://github.com/checkly/checkly-cli/releases/tag/10.7.1); [V1 reference factory](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/constructs/check-group-v1.ts); [V2 inheritance](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/constructs/check-group-v2.ts).

## Command scope

- `checkly test` sends synthesized local checks through `TestRunner` and `testSessions.run`; this includes a selected `PlaywrightCheck` with an existing-group reference.
- `pw-test` also uses `TestRunner`, but its generated ad hoc suite has no group property. Sharing the runner does not mean ordinary `pw-test` runs use the existing-group branch, nor does it add group selection to that command.
- `trigger` uses `TriggerRunner` and `testSessions.trigger` with deployed selectors. `checks run` uses `checkSessions.trigger`. Neither sends this locally synthesized group definition.
- Deploy uses its own resource payload path; this run-payload correction does not change group ownership, deployed membership, or deployment content hashes. Recorded `test-sessions` inspection is also separate from constructing a run request.

[Run payload mapper](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/services/test-runner.ts), [hash stripping](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/services/snapshot-service.ts), [group reference](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/constructs/check-group-ref.ts), [regression assertion](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/services/__tests__/test-session-runners.spec.ts), [test command](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/commands/test.ts), [pw-test construction](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/commands/pw-test.ts), [trigger runner](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/services/trigger-runner.ts), [checks run](https://github.com/checkly/checkly-cli/blob/67cb1d226c63279986551aa82ddb1324ea37aaf2/packages/cli/src/commands/checks/run.ts).
