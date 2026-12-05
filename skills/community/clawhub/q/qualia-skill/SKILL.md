---
name: qualia
description: "Robot data curation before training, with Qualia. Upload LeRobot v2.1/v3 folders or ROS 2 MCAP sessions, or import a Hugging Face dataset. Qualia sorts the episodes into tasks, runs free signal checks on every one (NaN values, stuck joints, frozen streams, jerk, idle, dropped frames) and a paid VLM check that says why and when an episode failed its task. Keep or reject episodes, pin a version, download it as LeRobot v3, LeRobot v2.1 or MCAP. Drives the official qualia CLI."
version: 3.0.4
metadata:
  openclaw:
    emoji: "🤖"
    homepage: https://docs.qualia.dev
    requires:
      env:
        - QUALIA_API_KEY
      bins:
        - qualia
    primaryEnv: QUALIA_API_KEY
    envVars:
      - name: QUALIA_API_KEY
        required: true
        description: Qualia API key from app.qualia.dev (Settings > Account > API keys); it acts as the person who made it.
      - name: QUALIA_BASE_URL
        required: false
        description: "The API: https://api.qualia.dev. The skill sets it when it is missing."
      - name: HF_TOKEN
        required: false
        description: Only for private or gated Hugging Face imports; read from the environment, never passed on the command line.
    install:
      - id: uv
        kind: uv
        package: qualia-cli
        bins:
          - qualia
        label: Install the Qualia CLI (uv)
---

# Qualia

Curate robot data before training: upload it, let Qualia check every episode, keep or reject episodes, pin a version, download it.

## Setup

```bash
curl -s https://docs.qualia.dev/cli/overview.md | grep -m2 "tool install"   # the install line the platform wants today
uv tool install qualia-cli        # exactly as that line says (it may pin a version); or pip install qualia-cli
export QUALIA_API_KEY="..."       # app.qualia.dev: Settings > Account > API keys > New key (shown once)
export QUALIA_BASE_URL="https://api.qualia.dev"
qualia version && qualia auth whoami --json   # the account, workspace, role and scope the key acts as
```

- A client that does not match the platform fails only at upload, so install what the docs say, not just the newest package.
- If `QUALIA_BASE_URL` is not set, set it as above before the first command.
- In OpenClaw the key goes under `skills.entries.qualia` (`apiKey`, or `env`) in `~/.openclaw/openclaw.json`.
- The key acts as the person who made it. No command needs an account id. Never print, log or echo the key.

## Output, exit codes, waits

Most commands take `--json`: stdout is then JSON only (`auth status` has none; use `auth whoami --json`). `<dataset>` is the receipt's `.dataset_id`, or an `.items[]` `.slug` from `qualia dataset list --json`; a display name does not resolve. Every command takes `--help`. Exit 0 success; 1 failed or refused, reason on stderr; 2 wrong arguments; 3 (`dataset upload` only) the bytes are kept but no episode could be read: check the folder is LeRobot v2.1, LeRobot v3 or ROS 2 MCAP.

Wait in short polls, a minute or two apart, never one long blocking call: preparation takes 3 to 15 minutes, a VLM run a few more.

## Before you start

Before the upload, ask the user for what you can't know:

- **Where the data is:** a local folder, or a Hugging Face dataset: `qualia dataset import-hf org/name <commit> my-name --source-format lerobot_v3 --yes --json`. The commit is the 40-character `sha` field of `https://huggingface.co/api/datasets/org/name`; the format is `codebase_version` in the repo's `meta/info.json` (v3.0: `lerobot_v3`, v2.1: `lerobot_v2_1`).
- **What the robot should do, and what counts as success and failure**, in their words; if they have none, propose some from the task string. The VLM check judges episodes against exactly this.
- **What they want out:** which format, and whether only the episodes that passed.

Money and rulings:

- **The VLM check costs credits, and on the platform default Qualia starts it by itself when preparation ends,** judged against whatever Task preparation linked: a similar Task already in the account, or a draft it wrote (against a draft, failures are only notes). Before the upload, ask the user whether Qualia may do that. Unless they said yes, switch it off for the dataset as the first command after the upload or import returns: `qualia check policy-set <dataset> --graph off`; preparation takes minutes, so this comes first. Link the user's Task before preparation ends: preparation does not move episodes you linked. Then run `qualia check estimate`, tell the user the number, and start one run capped at it once they agree.
- **The estimate is a ceiling** and the only figure to quote: the run reserves it and charges only what it uses, often far less. A `--max-cost` below the estimate can leave episodes unread; for a smaller bill, estimate and check fewer episodes (`--filter` or `--max-episodes N`, on both commands).
- **Bulk rulings:** before a `keep` or `reject` with `--filter`, count the matches (`qualia dataset summary <dataset> --filter '...' --json`, `.episodeCount`), tell the user the number and why, and wait for a yes.
- **Never delete datasets** unless the user asks for exactly that.
- On your own you may upload, wait, read results, estimate, and pin and download what the user asked for.

## The path: upload to download

```sh
qualia dataset upload ./data my-data --standalone --json > receipt.json   # .dataset_id; a dataset of its own
qualia check policy-set <dataset> --graph off      # first, unless the user agreed to the automatic paid run
# for the VLM check: the user's Task, linked before preparation ends
qualia task create task.yaml --name "Pour coffee" --json   # the file below; .name is the Task
qualia task publish <task>
qualia dataset assign-task -d <dataset> --task <task> --label "<task string>" --filter 'task = "<task string>"'
# wait, then read what the checks found
qualia dataset preparation <dataset> --json        # .state: poll until SUCCEEDED (FAILED: tell the user)
qualia dataset checks list <dataset> --json        # .freeChecksPending: poll until false once preparation SUCCEEDED (it turns true again then)
qualia dataset episodes <dataset> --filter 'child_count = 0' -n 1000 --json   # .episodes[]: .index (the user's), .name (the id rulings take), .state, .openIssueCodes, .noteCodes
qualia dataset issues list <dataset> --filter 'state = OPEN' -n 1000 --json   # every problem: .episode .code .blocks .text (why) .timeSeconds (when)
qualia check estimate <dataset> --json             # .credits, the ceiling
qualia check run <dataset> --max-cost <credits> --json   # after the user agreed; poll qualia check runs --dataset <dataset> --json (.checkRuns[].state)
qualia dataset checks findings <dataset> --check graph.evaluate -n 1000 --json   # every VLM verdict, passes too: they stand once listed, even while the run reads RUNNING
# rule, freeze, download
qualia dataset keep <dataset> --filter 'state = KEPT AND judged = true' --reason "passed the check"   # the VLM passes; or name episodes
qualia dataset reject <dataset> --filter 'open_issue_codes:"graph_outcome"' --reason "failed the check"   # any .code from the issues list
qualia dataset version-preview <dataset> --json > preview.json   # .preview.name; .preview.episodeCount
qualia dataset pin <dataset> 1.0 --preview <preview-name>
qualia dataset download <dataset>:1.0 ./out --format lerobot_v3 --labels   # or lerobot_v2_1, mcap_ros2; ./out must not exist yet
```

The Task file (`task.yaml`): one sentence for the robot, and the user's success and failure in plain words.

```yaml
promptTemplate: pour the coffee into the cup
success: The coffee ends up in the cup and nothing spills
failure: Coffee spills on the table or the cup tips over
```

- One Task per task string, each linked with its own `assign-task` line; `--label` keeps the episodes' task string, which training reads. Name a Task (32 characters at most) unlike any raw task string: publishing links every unlinked episode in the workspace whose label equals its name. Settle the wording before you link: a link keeps the Task revision it was made with, and running `assign-task` again does not move it (`qualia dataset relink-task --help` does, and reruns the checks).
- The free checks run on every upload and nothing switches them off. An issue with `.blocks` true keeps its episode from being KEPT until someone rules; the rest are notes. Read `.blocks`, not the code: the same code can be either. While the checks run, episodes read `checks_pending`.
- `qualia dataset episodes <dataset> --filter 'judged = false'` lists the episodes the VLM check never read and nobody ruled on. Their state can still be KEPT: KEPT alone is not a verdict.
- A keep closes the episode's open issues and counts as a verdict. Keep only episodes with no blocking issue and, if the user wanted the VLM check, a VLM pass (a pass does not clear a stuck joint), or episodes the user chose. Leave unread episodes unruled, and tell the user.
- What a version holds: until anyone keeps or rejects an episode, every episode whose state is KEPT. After the first keep or reject, only the episodes someone kept; `--include kept` on `version-preview` adds those nobody ruled on whose state is KEPT. Read `.preview.episodeCount` before you pin.
- `--labels` adds each episode's rulings and verdicts to the download (`meta/qualia/labels.jsonl`). LeRobot video comes back AV1, encoded again; `--format original` gives the files as uploaded.
- The Python SDK, robots, grippers, trims, splits, handheld (UMI) data and daily batches: see the docs below.

## When things go wrong

| Symptom | Likely cause | Fix |
|---|---|---|
| Every call is refused as unauthenticated | The key is missing, expired (90 days by default), revoked, or from another environment | `qualia auth whoami --json`; the user makes a new key in the dashboard |
| A paid run the user did not approve is running | The policy was not switched off | `qualia status cancel <check>/<run id>` (from `qualia check runs --dataset <dataset>`), and tell the user |
| `check estimate` says no episode is linked | No Task is linked to the episodes yet | Link the user's Task with `assign-task`, or wait for preparation |
| A VLM run is refused for what it would spend | The account cannot cover the run's ceiling | Fewer episodes (`--filter`, `--max-episodes N`), or the user raises the plan or spend cap in the dashboard |
| A version preview holds 0 episodes | Someone ruled, and nobody kept any | Keep the good episodes, or preview with `--include kept` |

## What stays with the user

In the dashboard: signing in and making keys, the plan, card and spend cap, buying credits (a key can only redeem a voucher), and creating or deleting an organization. Training isn't on plans yet: to request access, write to [support@qualia.dev](mailto:support@qualia.dev).

## Docs

Start with `--help`. For more:

- Agent guide (every step and its traps): [docs.qualia.dev/global/guides/agents.md](https://docs.qualia.dev/global/guides/agents.md)
- Every page, as a list: [docs.qualia.dev/llms.txt](https://docs.qualia.dev/llms.txt)
- Dashboard: [app.qualia.dev](https://app.qualia.dev)
