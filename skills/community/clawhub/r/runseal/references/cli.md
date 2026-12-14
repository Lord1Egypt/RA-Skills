# Runseal CLI reference (runsealtech 0.6.3)

Entry points: `python3 -m runseal` or `runseal`. Every subcommand accepts
`--help`. This reference condenses the shipped `--help` output; where they
differ, `--help` on the installed package wins.

## Commands

| Command | Purpose |
|---|---|
| `run` | Run a code file and write a receipt |
| `verify` | Independently verify a receipt |
| `replay` | Re-execute a receipt and compare output hashes |
| `regrade` | Re-grade a sealed run's outputs with a grader, without re-running the guest |
| `manifest` | Pre-register an eval run: commit to the task set and grader before anything runs |
| `evidence-pack` | Bundle receipts plus their chain proof into one evidence pack |
| `verify-pack` | Verify an evidence pack standalone |
| `publish` | Store receipts in the public registry and print their proof page URLs |
| `checkpoint` | Print the signer's signed checkpoint of the transparency log head |
| `redteam` | Run the maintained cheat corpus against your grader and reference solution |
| `migrate` | Scan a project for e2b, daytona, modal, runloop calls |
| `init` | Scaffold an example project and run it |
| `pubkey` | Print the local signer public key |
| `activate` | Install a license file into the runseal home and confirm its plan |
| `mcp` | Run the Runseal MCP server on stdio |

## run

```
runseal run [--language {python,javascript}] [--out OUT]
            [--inputs INPUTS] [--profile {standard,sealed-eval}]
            [--grader GRADER] [--grader-language {python,javascript}]
            [--timeout TIMEOUT] [--manifest MANIFEST] [--task TASK]
            [--agent AGENT] file
```

- `--inputs`: a JSON object of inputs, sealed into the receipt.
- `--profile sealed-eval`: namespaces mandatory, egress deny-all, policy
  hashed into the receipt.
- `--grader`: a grader program file; runs host-side after the guest
  finishes; implies sealed-eval.
- `--timeout`: stop the run after this many seconds (default 60, maximum
  3600); a stopped run still seals a receipt and says so.
- `--manifest` / `--task`: the run manifest JSON this run belongs to, and
  the task index in it that this run executes; the receipt is stamped
  accordingly.
- `--agent`: agent label stamped into the receipt (swarm runs: the
  manifest may assign tasks per agent, and coverage is reported per
  agent).
- Exit codes: the guest program's code passes through unchanged (with
  `--grader`, the grader's code), and a guest can exit 2 or 3 itself, so
  2 and 3 are ambiguous on their own. 3 with no task result means NO
  VERDICT (infrastructure failure). Check whether a receipt was written
  and read its outcome field.

## activate

```
runseal activate [SOURCE]
```

SOURCE is the license JSON file path, the license JSON itself, or
stdin when omitted. The license (plan, monthly allowance, expiry,
Ed25519 issuer signature) is verified offline before anything is
installed; a forged, expired or plan-inconsistent license is refused
and nothing is installed. On success it prints the plan and its
allowance (Starter 500 sealed runs a month, Pro 5,000, Eval
unlimited) and the very next `runseal run` seals: no restart, no
config edit. Sealing is metered: the free taste is your first 25
runs, sealed, in your own workflow; at run 26 `runseal run` refuses
before executing and prints the upgrade screen with the direct pay
links and the claim route.

## verify

```
runseal verify [--log LOG] [--pubkey PUBKEY] [--core] receipt
```

- Prints `VERDICT: PASS output_hash=sha256:... read_sha256=sha256:...`
  on success; output_hash commits to the sealed payload, read_sha256 is
  the sha256 of the exact file bytes read. Failures name the field that
  changed.
- `--log`: a transparency log JSONL to check the chain against.
- `--pubkey`: a pinned signer public key (hex or did:key). Without it,
  verify prints PASS with a note that no key was pinned, so the key is
  not bound to a specific operator.
- `--core`: AER-1 core only; verify any AER-1 receipt under AER-1's
  Section 6 rules, without the Runseal layer, fully offline.

## manifest

```
runseal manifest create --tasks TASKS [--agent AGENT] [--grader GRADER]
                        [--grader-language {python,javascript}]
                        [--label LABEL] [--out OUT] [--no-anchor]
runseal manifest show ...
```

- `--tasks`: a JSON file holding a list of tasks, each `{"code": ...}` or
  `{"code_file": path}`, with optional `inputs`, `language`, `id` and
  `agent` (the swarm member this task belongs to; coverage is then
  reported per agent).
- `--grader`: the grader program file every task will be scored by. The
  manifest carries it; runs against the manifest apply it by default, and
  an explicit different `--grader` is flagged as a mismatch.
- `--no-anchor`: do not anchor the manifest into the local transparency
  log (the hash commitment still stands, but nothing proves when it was
  made).
- Legacy hash-only manifests are refused with exit 2 and seal nothing.

## evidence-pack and verify-pack

```
runseal evidence-pack [--log LOG] [--out OUT] [--manifest MANIFEST]
                      [--all] [--range RANGE] receipts...
runseal verify-pack pack
```

- `--manifest`: the pack must cover exactly the manifest's tasks, no gaps
  and no extras, or packing refuses.
- `--all`: require the receipts to cover the whole transparency log
  (every index from 0 to the head), so the pack provably omits nothing
  the log sealed.
- `--range A:B`: state a log range for the pack; every receipt must sit
  inside it; the pack states the range and verification enforces it.
- `verify-pack` re-verifies every receipt in the pack and prints the
  pack's merkle root.
- `verify-pack --tally`: also print the per-receipt grade tally: one
  line per receipt naming its manifest task, its agent and the grade
  sealed inside it, then the counts. Without --tally the output is
  unchanged.

## init

```
runseal init --example {cheat-check} [--dir DIR] [--no-run]
```

cheat-check scaffolds an honest candidate and a cheating candidate
against one host-side grader, and (unless `--no-run`) runs both: the
honest grade is PASS, the cheat's grade is FAIL, and both receipts
verify offline.

## Environment

Receipts and the transparency log live under the local Runseal home
(the signer's key and log). Keep the log with the receipts: chain checks
and `--all` packs read it.

## publish

```
runseal publish [--registry REGISTRY] [--timeout TIMEOUT] files...
```

- Takes receipt files and evidence pack files; a pack publishes every
  receipt inside it. Each receipt is verified locally first (one that
  does not verify is never sent), then stored in the registry; the
  proof page URL is printed per receipt.
- Storing costs nothing and needs no account. First write
  wins: different bytes under an id that is already stored answer a
  conflict and the first receipt stays; re-storing identical bytes is
  idempotent. Exit 0 when every receipt was stored, 1 when any was not.
- `--registry`: the registry base URL (default the public registry,
  https://runseal-registry.netlify.app).

## replay, regrade, checkpoint, redteam, pubkey, mcp

- `runseal replay RECEIPT`: re-execute a receipt and compare output hashes. Exit 0 on MATCH, 1 on DIVERGED or FAIL, 3 on NO_VERDICT. Replay re-executes under the standard 60 second limit and takes no --timeout flag.
- `runseal regrade TARGET --grader FILE [--grader-language {python,javascript}] [--timeout TIMEOUT]`: re-grade a sealed run's outputs without re-running the guest. TARGET is a receipt file or an evidence pack (every receipt inside is re-graded). The grader runs host-side against the outputs sealed in the receipt (guest_result.json and outputs/, the shape the original grading used) and the recomputed grade is compared with the sealed one. Exit 0 on MATCH or GRADED (the receipt sealed no grade), 1 on DIVERGED or FAIL, 3 on NO VERDICT. A receipt that does not verify is never graded.
- `runseal checkpoint [--out FILE]`: print the signer-signed checkpoint of the local transparency log ({log_id, count, head_hash, at}).
- `runseal redteam --grader FILE --reference FILE [--inputs inputs.json] [--out redteam-report.json]`: run the maintained corpus of 12 known cheats against your grader and a reference solution that should pass it. Note: redteam --inputs takes the path to a JSON file, while run --inputs takes the JSON object itself. It exits 0 when the report verdict is PASS and 1 otherwise.
- `runseal pubkey`: print the local signer public key.
- `runseal mcp`: run the MCP server on stdio.

## Environment variable

RUNSEAL_HOME sets the Runseal home directory. It holds the signer key (keys.json), the transparency log (transparency.jsonl) and the signer socket. The default is ~/.runseal. Every run in one home seals with the same key and chains into the same log; set a fresh RUNSEAL_HOME for a run set you will pack with --all.
