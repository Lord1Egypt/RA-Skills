---
name: seedance-budget
description: Generate Seedance videos from Claude Code, Codex or another coding agent with a spending limit. Use when the user wants to make, draft, price or budget AI video clips with Seedance, compare 480p drafts with 720p finals, or see the cost per usable clip.
metadata:
  openclaw:
    requires:
      env: ["PXROUTER_API_KEY"]
      bins: ["python3"]
    primaryEnv: PXROUTER_API_KEY
    envVars:
      - name: PXROUTER_API_KEY
        required: true
        description: PxRouter API key from the Value line group. Generation is paid.
      - name: SEEDANCE_BUDGET_USD
        required: false
        description: Total spending limit in USD. Defaults to 3.
      - name: SEEDANCE_LEDGER
        required: false
        description: Path of the local spending record. Defaults to seedance-ledger.json.
      - name: PXROUTER_BASE_URL
        required: false
        description: API address. Defaults to https://pxrouter.com.
      - name: SEEDANCE_POLL
        required: false
        description: Seconds between status checks. Defaults to 10.
      - name: SEEDANCE_BACKOFF
        required: false
        description: Base wait in seconds before retrying a status check. Defaults to 2.
---

# Seedance with a budget

Makes videos through the PxRouter API and stops before a take goes over budget. The script is `scripts/seedance.py` in this skill's folder. It needs Python 3.9+ and a funded PxRouter account (minimum top-up $3). `estimate`, `plan` and `--dry-run` are free and need no key.

## Before the first paid take

1. The key must be in `PXROUTER_API_KEY`. If it is missing, tell the user to set it in their own shell. Never ask them to paste it into the chat, and never print it.
2. Agree on a total budget with the user, then set it with `--budget`. The default is $3.
3. Show the estimate and get a clear yes before spending. One yes can cover a batch if the user saw its total.

## Workflow

Price the job:

```bash
python3 scripts/seedance.py plan --shots 4 --takes 3 --seconds 5
```

`plan` says whether drafting low and finishing high is cheaper. With few takes it often is not, so follow the `cheaper` field.

Check a request without spending:

```bash
python3 scripts/seedance.py generate --prompt "..." --resolution 480p --out drafts/shot1-a.mp4 --dry-run
```

Generate, then ask the user whether the take is usable:

```bash
python3 scripts/seedance.py generate --prompt "..." --resolution 480p --out drafts/shot1-a.mp4 --budget 3
python3 scripts/seedance.py keep TASK_ID
```

Report the real number:

```bash
python3 scripts/seedance.py report
```

`usd_per_kept_clip` counts every paid take, including the rejected ones.

## Rules

- If a submit fails without a clear answer, do not run it again. The task may exist and be billed. Ask the user to check their usage log.
- If waiting times out, use `resume TASK_ID --out FILE`. Do not submit again.
- Do not raise `--max-usd` or `--budget` without the user's approval.
- A 720p rerun of a 480p draft is a new generation. Tell the user it can look different, even with the same seed.
- Frames and references must be public `https://` links. Do not upload the user's private files anywhere to get a link unless they ask.
- Reference video is billed too. Pass its total length in `--ref-seconds`.
- Download within 24 hours of completion.
- Costs are estimates from the price table in the script. Check https://pxrouter.com/en/docs/yh/ if they look out of date.

## Models

Default is `seedance-2.5-yh`. Others: `seedance-2.6-yh`, `seedance-2.6-flash-yh`, `seedance-2.5-stable-yh`, `seedance-2.5-flash-yh`, `seedance-2.0-yh`, `seedance-2.0-fast-yh`, `seedance-2.0-mini-yh`.

These are PxRouter's value line. It is a separate channel from its official Seedance line, so test quality before a large batch.
