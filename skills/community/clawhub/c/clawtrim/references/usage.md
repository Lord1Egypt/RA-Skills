# File inputs and limits

Use a quoted, user-selected local path. Never paste arbitrary strings into a shell. If the path contains shell syntax, ask for a simple local filename. Supply a single regular file without symlinks or use `-` for stdin. Append `--json` to any command for compact output. Use at most 1 MiB of UTF-8 JSON. Omit secrets, prompts, arguments, logs and customer data.

## audit --input usage.json

```json
{"granted":["issues.read","issues.write","issues.export"],"used":["issues.read"],"keep":["issues.export"]}
```

Give distinct, case-sensitive names for one workload. Each list accepts up to 512 names. A name has 1–128 ASCII letters, numbers, underscores, dots or hyphens. No wildcards. Use JSON for leading hyphens. `used` contains only successful calls. Optional `keep` pins grants that must remain available. The example flags `issues.write` for review. Check rare operations before acting. An absent name in observed calls is weak evidence.

## optimize --input trials.json

Use `optimize --recorded` for the measured example. It checks the digest of `grafana-trials.json` and replays the original exhaustive search. The 71 trials cover 64 distinct sets followed by a restore and three remove/restore pairs. The separate `grafana.json` holds the policy catalog and demo summaries and is not a trial file.

See [example-trials.json](example-trials.json) for a synthetic two-tool trace. Use 1–10 distinct `candidates` and optionally `previous` to compare against earlier permissions. Each trial has `stage`, `grants`, `status` and `outcome`. Use a stable non-sensitive outcome identifier with the same character limits as a tool name. Score one fixed task independently. All passing outcomes must match the baseline. Repeat trials must agree.

1. Start with a passing `baseline` using all candidates.
2. Record `search` trials for subsets from empty to largest, stopping on the first pass. For an exhaustive trace set `"exhaustive": true` and continue through all subsets. Skip the full set already tested. At equal size use lexicographic combinations of sorted names. With `previous`, prefer fewer new grants, then iterate retained combinations first and added combinations within each.
3. If the selected set differs from the last trial or is empty, repeat it as `restore`. For each chosen tool in sorted order supply one failing `ablation` without it, then a successful `restore` of the chosen set.

Use `FAIL` only for confirmed task failure. Use `INCONCLUSIVE` for missing telemetry, unexpected effects or timeout and stop. A bad full set yields `BASELINE_FAILED`. Missing or conflicting evidence cannot verify a minimum. Unexpected rows are invalid. A new grant relative to `previous` yields `REGRESSION`. Only `VERIFIED` exposes a minimum. The script replays the submitted measurements. It cannot certify who produced them or apply the result.

## review --candidate proposed.yaml [--baseline approved.yaml]

Only the 64 bundled Grafana lab policies qualify. Baseline defaults to the recorded minimum. Use the original ASCII lab template, at most 4096 bytes. Grant ordering, CRLF and an optional final newline are normalized. Other policy edits are unsupported. `APPROVE` reproduces a passing minimum without added access, `REVIEW` flags additions or excess and `BLOCK` indicates a required read was denied.

## Evidence

[ClawTrim source snapshot](https://github.com/MertBasar0/ClawTrim/tree/3b104a98698d5460e0e5af0f08f0dbb81b0654a0) supplies the unchanged optimizer and a compact projection in `grafana.json`. The 64-policy sweep, one operator-approved history read, two scripted network tests and the 120-session V5 evaluation are distinct experiments. `demo --json` shows their counts and run references. They describe that specific lab. This skill needs no OpenShell, Grafana or MCP server and provides no runtime enforcement.
