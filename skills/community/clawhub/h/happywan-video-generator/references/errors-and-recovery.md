# Errors and recovery

Every generation consumes tokenra.io account balance and creates an asynchronous task. Finalize the parameters before submitting; once you have the task ID, follow only that one task to avoid duplicate creations and duplicate charges.

## Submit a paid request once

1. Finalize the parameters: route, prompt, media links, duration, resolution, aspect ratio, audio.
2. Show the production card and wait for the user's confirmation.
3. Submit once and record the returned `task_id` (the script prints `Task submitted: task_…`).
4. Poll or keep following the same task until `SUCCESS` or `FAILURE`; do not resubmit while queued or generating.
5. After completion, check actual usage: settled seconds = input video seconds + output video seconds; the pre-charge is settled with a refund or a top-up difference.

## Handling each kind of failure

| Situation | What to do |
|---|---|
| HTTP 401 | Key invalid or expired. Run `python scripts/happywan.py init` to configure it again, then retry with the original parameters. Do not retry automatically. |
| HTTP 403, `insufficient_user_quota` / `pre_consume_token_quota_failed` | Insufficient balance; the request was not submitted and nothing was charged. Tell the user to top up in the tokenra.io console at https://tokenra.io/; retry the same request once they confirm. Stop a whole batch when this happens. |
| HTTP 403, other causes | The key is disabled, the group lacks permission, or the account status is abnormal. Ask the user to check the key and group in the console. |
| HTTP 400 | Invalid parameters, or content blocked by the upstream. Adjust per `message` and submit again — this is new work and needs a new production card. |
| HTTP 429 | Rate limit, or the group's upstream load is saturated. Wait a moment and retry the same request. |
| HTTP 500 / 503 | The gateway or upstream is temporarily unavailable (503 may also be upstream channel balance exhaustion rewritten as 503). Retry later. |
| Network error (the script reports a network error) | When the submit request received no response, first check whether the task was already created (the user can check the console); only if it was not, resend once with exactly the same parameters. If you already have a task ID, just follow that task. |
| Query returns `task_not_exist` | The task ID is mistyped, or the key belongs to a different account. Verify the ID and the key. |
| Task `FAILURE` | Tell the user the `fail_reason` in plain language, suggest one concrete change per [Review and recovery](review-and-recovery.md), and resubmit only after the user confirms. Do not redo it automatically. |
| Wait timed out (exit code 3) | The task is still running. Continue with `status <task id> --wait --output ./out.mp4`; do not resubmit. |

## Recovering from an uncertain response

- The submit request received no response: after confirming the task was not created, resend once with **exactly the same** parameters and `--output` path.
- Any change to the prompt, media, duration, resolution, aspect ratio, or audio counts as new work and needs a new production card.
- Task ID lost: ask the user to find it in the logs/tasks pages of the tokenra.io console at https://tokenra.io/, then decide the next step.
- The task already failed: report the failure reason; new work with changed parameters is handled as a new request.

## Batch jobs

- Before the first paid call, compute the estimated total for the whole batch with live prices per [Price a whole job](price-a-whole-job.md), and tell the user.
- On the first insufficient-balance error, stop the whole batch and report which items finished and which did not.
- Only after the user says they have topped up, continue the unfinished items with unchanged parameters.

## When explaining a failure

- Do not paste the key or sensitive parts of the full prompt.
- Do not invent failure reasons, charges, or refunds; report only what the script and API actually returned.
- Do not silently redo a failed task with another model or another route.
