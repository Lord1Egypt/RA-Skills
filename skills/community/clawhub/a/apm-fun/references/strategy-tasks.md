# Strategy Tasks Reference

Supported chains: `solana`, `bsc`, `robinhood`.
Example kinds: `wallet_copy`, `snipe`, `x_callout`, `pump_callout`.

## Create and Start (Two-Step Safety)

1. Get a server-maintained template via `listStrategyTaskExamples` (always `enabled: false`):
   ```bash
   npx -y @apm-fun/cli@0.1.0 task example --chain solana --kind wallet_copy
   ```
   `task example` returns an envelope (`{ status, headers, response }`); take one example's `request` object as your draft JSON.
2. Check available wallets so the user chooses which wallet funds the task:
   ```bash
   npx -y @apm-fun/cli@0.1.0 call listWallets
   ```
3. Optional pre-flight check via `validateStrategyTask` (no DB write, no Kafka event):
   ```bash
   npx -y @apm-fun/cli@0.1.0 task validate --json @draft.json
   ```
4. Create the task via `createStrategyTask` (always created paused; prints `idempotency_key`, or pass `--idempotency-key <key>` when retrying):
   ```bash
   npx -y @apm-fun/cli@0.1.0 task create --json @draft.json
   ```
5. Read the current ETag (`headers.etag`), recap chain, wallet, target/signal, amounts, slippage, and risk limits, and only after explicit confirmation start it:
   ```bash
   npx -y @apm-fun/cli@0.1.0 task get <task_id>
   npx -y @apm-fun/cli@0.1.0 task resume <task_id> --if-match "<etag>"
   ```

## Safe Patching and State Transitions (`--if-match`)

`patch`, `pause`, `resume`, and `delete` all require `--if-match <etag>` from `task get` and never re-read automatically:

```bash
npx -y @apm-fun/cli@0.1.0 task get <task_id>
npx -y @apm-fun/cli@0.1.0 task patch <task_id> --if-match "<etag>" --json '{"name":"Updated Name"}'
npx -y @apm-fun/cli@0.1.0 task pause <task_id> --if-match "<etag>"
npx -y @apm-fun/cli@0.1.0 task delete <task_id> --if-match "<etag>"
```

- Send **only the changed fields** to `task patch` (`updateStrategyTask`; RFC 7386 Merge Patch; `null` removes a field).
- On `412 Precondition Failed`: re-run `task get`, show the diff to the user, and re-confirm before retrying with the new ETag.
- `labels` are not covered by ETag versioning. Only include `labels` when the user explicitly asks to change them, and show the full replacement first.
- Adding `--close-position` to `pause` or `delete` sends `query: { close_position: "true" }` and sells the task's holdings — this **requires a separate confirmation** from the user.

## Change, Pause or Resume Many Tasks (`patch-many`, `pause-many`, `resume-many`)

```bash
npx -y @apm-fun/cli@0.1.0 task patch-many --set <path>=<value> [--set ...] (--label <label> | --chain <chain> | --ids <id,id> | --all) [--apply]
npx -y @apm-fun/cli@0.1.0 task pause-many (--label <label> | --chain <chain> | --ids <id,id> | --all) [--apply]
npx -y @apm-fun/cli@0.1.0 task resume-many (--label <label> | --chain <chain> | --ids <id,id> | --all) [--apply]
```

`--set` takes a dotted path inside the task spec (as `task get` shows it, array positions as numbers) and a value: JSON when it parses, text otherwise. Repeat `--set` to change several fields at once.

```bash
npx -y @apm-fun/cli@0.1.0 task patch-many --label alpha --set exec.buy.fee.slippage_bps=1500
npx -y @apm-fun/cli@0.1.0 task patch-many --chain solana --set strategies.0.entries.0.do.buy.sizing.amount=0.2 --apply
```

1. Run **without `--apply`** first. Nothing changes. `tasks` shows `before` and `after` for every field of every affected task; `skipped` lists tasks that already have the values or do not have that path; `invalid` lists tasks the server would reject, with the reason.
2. Show the list to the user and get explicit confirmation. For `patch-many`, running tasks are paused, changed, then resumed, and resuming starts a new run (follow counts, loss streaks and creator counts reset). For `resume-many`, say plainly that every listed task starts automated real-money trading.
3. Rerun with `--apply`. Values are checked with the server before a task is touched, so a bad value never pauses anything. If a change is rejected after a running task was paused, the task is resumed unchanged.
4. A path that exists in only some tasks changes only those tasks. `--set` cannot change `enabled`; use `pause-many` and `resume-many`. `pause-many` never closes positions.
5. Exit code `1` means at least one task failed or was invalid; `2` means at least one outcome is unknown. `task_state` says what state a task was left in.

## Change the Execution Wallet on Many Tasks (`task swap-wallet`)

Replaces execution wallet `--from` with `--to` on every task that uses it (all task kinds, including tasks created on the web or through the legacy copy-trade and sniper configs). `--to` must be one of the user's custodial wallets on the same chain; EVM wallets exist once per EVM chain.

```bash
npx -y @apm-fun/cli@0.1.0 task swap-wallet --from <old_address> --to <new_address> [--chain <chain>] [--label <label>]
npx -y @apm-fun/cli@0.1.0 task swap-wallet --from <old_address> --to <new_address> --apply
```

1. Run it **without `--apply`** first. It changes nothing and lists each affected task with `running`, `open_positions`, `wallets_before` and `wallets_after`.
2. Show that list to the user and get explicit confirmation. Point out:
   - **Running tasks are paused, changed, then resumed.** Wallets can only be edited while a task is paused. Positions stay open during the pause. Resuming starts a new run, so follow counts, loss streaks and creator counts reset.
   - **Tokens the old wallet still holds stay there.** Take-profit, stop-loss and trailing-stop orders already placed keep working for the old wallet. Follow-sell stops for it: when the copied wallet sells later, only the new wallet sells. For tasks with `open_positions > 0`, ask the user whether to sell those positions first.
3. Rerun with `--apply`. Each task gets one result: `changed`, `changed_left_paused` (wallet changed but resume was rejected; the task stays paused), `failed` (`task_state` says whether it was left paused), `skipped`, or `unknown`.
4. Exit code `1` means at least one task failed; `2` means at least one outcome is unknown. Check those tasks with `task get <task_id>` and resume paused ones with `task resume` after the user confirms.
5. To undo a swap, run it the other way round with `--label` or `--chain` to limit the scope. Reversing `--from` and `--to` without a filter also moves tasks that used the new wallet before the swap; say so before the user confirms.

## List and Inspect Results

```bash
npx -y @apm-fun/cli@0.1.0 task list [--label <label>] [--limit <n>] [--cursor <c>] [--full]
npx -y @apm-fun/cli@0.1.0 task trades <task_id> [--page <n>] [--limit <n>] [--outcome <success|failed|filtered>] [--since <rfc3339>]
npx -y @apm-fun/cli@0.1.0 task orders <task_id> [--limit <n>] [--cursor <c>]
npx -y @apm-fun/cli@0.1.0 task positions <task_id>
npx -y @apm-fun/cli@0.1.0 task performance <task_id>
```

`task list` prints a short summary per task (`task_id`, `name`, `chain`, `status`, `version`, `run_state`, `run_reason`, `labels`, `updated_at`) plus `next_cursor`. Read one task's full spec and ETag with `task get <task_id>`; use `task list --full` only when you need every spec at once.
