# Exit codes

Every command exits with one code. Use the code as the instruction; do not parse
the prose to decide what to do.

| Code | Meaning | What you do |
|---:|---|---|
| `0` | Success; for `status`, settled | Continue. |
| `1` | Bug in this tool | Stop. Show the human the message. Do not retry blindly. |
| `2` | Usage or configuration error | Fix the flags, or show the human the policy problem. |
| `3` | Denied: amount exceeds `maxPerSend` | Tell the human the exact policy key. Do not split the payment to evade the limit. |
| `4` | Denied: `spentToday + amount` exceeds `maxPerDay` | Tell the human. Wait for the UTC reset or ask for a new decision. |
| `5` | Outcome unknown; for `status`, the node has no record | Do not build a new transaction. Read `status <hash>` and follow the unknown-outcome rule. |
| `6` | Insufficient funds, including the fee | Tell the human the shortfall and the address to top up. Do not swap or top up yourself. |
| `7` | Too many open signed transactions for this network | Inspect open rows with `status`; wait for them to resolve, or clear a Base nonce manually. Do not start more sends. |
| `8` | Chain, RPC or preflight error | Report it. A rejected broadcast is not a retry signal. |
| `9` | Transaction reverted on chain | Report the hash. The budget is released; do not reuse the old approval. |
| `10` | Busy: another `agent-pocket-money` process holds the write lock | Wait briefly and retry the same command. |
| `11` | Approval required: show the human the request id and terms; nothing signed | Show the human the request id and terms. Do not retry blindly. |
| `12` | Approval request unusable: expired, unknown, used, or terms changed | For `send --request`: start over with a new request, never patch the old flags. For `cancel`: the id no longer exists or has expired; run `agent-pocket-money pending` to see what is left. |
| `13` | Too many open approval requests (limit 10); clear one or wait for expiry | Run `agent-pocket-money pending`, then `agent-pocket-money cancel <id>` for requests you no longer want, or wait for expiry. |

## Notes

`11` and `12` were added instead of renumbering `0`–`10`, so an agent that
already learned the table does not have to relearn it.

`11` is not a failure to retry. It means "show the human the id and the terms".

`12` always means "start over with a new request", never "fix the flags". A
fresh request is the only way to get a new approval.

`13` is a fixed resource bound, not a policy field. Run
`agent-pocket-money pending`, then `agent-pocket-money cancel <id>` for requests
you no longer want, or wait for expiry.

`10` is transient. A busy wallet is not a wrong command line: retry the same
command instead of re-reading argv.

`6` is separate from `3` and `4` on purpose. Policy denial says "reduce the
amount" (`3`) or "wait for the reset" (`4`); `6` says "top up or reduce the
amount because the balance cannot cover the transfer and its fee".
