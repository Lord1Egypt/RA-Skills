# Read-only failure modes

| Signal | What it proves | Safe next check |
|---|---|---|
| The process receives no configured authentication | Local setup is incomplete for that runtime | Test propagation with a non-secret stand-in or use the official client's status check. |
| A supported identity read succeeds | That client authenticated as the expected account at that time | Check the precise repository independently to separate visibility from authentication. |
| Identity reads work but the repository is unavailable | Repository visibility or scope is unresolved | Have the authorized owner check the exact repository and access policy. Do not infer deletion. |
| An already-recorded write was denied | That write was not permitted or policy rejected it | Consult branch and organization rules. Do not probe with another write or identity. |
| A prior action timed out | Result is unknown | Reconcile by read-back before considering any authorized retry. |

Report status and scope only. If the user suspects exposure, use GitHub's official credential revocation and rotation workflow before continuing. Do not inspect or record partial credential values, send captures, or include local credential paths.
