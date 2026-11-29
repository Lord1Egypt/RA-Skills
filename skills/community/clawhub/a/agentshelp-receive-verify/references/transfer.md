# Fields for an operator-approved transfer

This skill ships no transfer command and never executes one. It gives the operator the verified fields; the operator's own wallet tool builds and runs any transfer.

Use this page only after the copy passed every check in `verification.md`. Take the address, the contract or mint, and the decimals from the verified file, not from this page: the list can change, and a page cannot.

## Fields to hand over

Give the operator the chosen entry's fields in whatever shape their wallet tool expects. Field names differ between tools; the values come from the verified file.

| Field | Value to pass |
|---|---|
| Network | The network named in the verified entry, such as Ethereum or Solana. |
| Chain id | The EVM chain id from the entry when the network is EVM; a Solana entry has no chain id. |
| Address | The destination address exactly as published in the entry. |
| Token contract or mint | The token contract for an EVM token, or the mint for a Solana token, from the entry. |
| Decimals | The integer decimals from the entry, so the operator's tool can convert the amount. |
| Amount | The operator's own value, in token units; this skill never chooses or suggests one. |

## Hand-over rules

- Show the operator the fields for the chosen entry and its network. Do not turn them into a command, a script or a signed transaction here.
- The operator's own tool is the only thing that moves funds. The operator approves the recipient and the amount there.
- Never ask for, read or pass a key, seed or password. The operator's wallet holds its own credentials.
- If the operator's tool refuses for policy, gas or balance reasons, report its message unchanged; do not retry with another credential or route.

## After the operator sends

If the operator reports a transaction hash and network, record them as the operator's report. This skill does not observe, confirm or verify a transfer.
