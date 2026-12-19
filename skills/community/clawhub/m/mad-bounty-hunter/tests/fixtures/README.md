# Fixtures — captured, not invented

All values here were read from Base mainnet (chain 8453) and madbounty.org on 2026-12-18.
No fixture is synthesised. Where a fixture is a mutation of a real one (tests do that in
code, never on disk) the test says so.

| file | what it is | source |
|---|---|---|
| `open_empty.json` | live `https://madbounty.org/open.json` (302 -> /explorer/open.json) | generatedAt `2026-12-18 10:37 UTC`, block 71999348, count 0 |
| `open_id43.json` | open.json-shaped record for id 43 at its Open state | fields copied from live `explorer/data.json` (v2 bounties[43]) and `open.json`; `spec` is the decoded spec object; `generatedAt` 2026-12-12 08:45 UTC, block 69375006 |
| `getbounty43_open.hex` | `getBounty(43)` return at block 69375006 (state Open, worker 0, hardDeadline 0, feeBps 500, openUntil 1797496365, vault 0xaf54…bdb8) | `eth_call` at block 0x4220B9E (69375006) |
| `posted_log.json` | the v2 `Posted` log for id 43 | block 69370006, tx 0x6a0714b4…9b67 |
| `rubric_P13.json` | `https://madbounty.org/rubrics/P13.json` | live fetch, 2625 bytes, bounty_id 43, chain 8453, v2_core 0x787e…848b |
| `panel43_signers.hex` / `panel43_config.hex` | `signersOf(43)` and `config(43)` on PanelVerifierV2 0xAB13…2493 | `eth_call` at head 2026-12-18 |
| `chain_meta.json` | block timestamps, gas price and ETH/USD at the Open block; measured claim() gas 79,771 (id 43, tx 0x92f0c8cf…4105) | `eth_getBlockByNumber`, `eth_gasPrice`, Chainlink ETH/USD 0x7104…Bb70, `eth_getTransactionReceipt` |

The on-chain specHash for id 43 is `0x8946fbb94cbbb5ef31c69fceb6c07e36635440a7bb5746ee5576b27d10bf0216`.
The canonical JSON of the `spec` object in `open_id43.json` hashes to it
(keccak256 of sorted-key, no-whitespace JSON); the raw `pilot_board_v2.json` `spec_json`
string does not, because it is pretty-printed. `hunter.spec_matches` accepts the
canonical-JSON hash and the exact-text hash of a string, nothing else.

`tests/replay_rpc.py` serves these over HTTP; `tests/fake_safety_mcp.py` is a stdio MCP
double for `madb_check_bounty_safety` (modes: ok, v1, unsafe, wrong_id, error).
