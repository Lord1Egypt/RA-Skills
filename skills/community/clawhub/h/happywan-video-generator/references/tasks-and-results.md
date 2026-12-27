# Tasks and results

Submitting a video returns an asynchronous task whose ID looks like `task_` followed by 32 characters. The script saves the ID and prints it in the terminal (`Task submitted: task_…`); it then polls until completion on its own, at intervals of 2 → 5 → 10 → 15 seconds, then a fixed 15 seconds; the default wait is up to 30 minutes (adjustable with `--timeout`).

## Reading the status

`data.status` from the query API:

- `NOT_START`, `SUBMITTED`, `QUEUED`, `IN_PROGRESS`: not terminal. Keep waiting on the same task and **do not** submit again.
- `SUCCESS`: done. The result URL is `data.result_url` (the same URL is also in `data.data[0].url`).
- `FAILURE`: failed. The reason is `data.fail_reason` (a string).

`progress` is a progress string: `10%` (submitted), `20%` (queued), `30%` (generating), `100%` (done). Queued and generating are normal progress.

The gateway updates status by polling the upstream in the background, so what the script sees may lag slightly behind the real upstream progress; that is normal. Do not infer completion or billing from elapsed time — trust only the fields returned by the query.

## Results after completion

On `SUCCESS`, the script:

1. Downloads the video to the path given by `--output` (default `output.mp4` / `output.mov`) and prints `✓ Saved: {path} ({size} KB)` to standard output.
2. Prints the actual usage to standard error (`input_video_duration`, `output_video_duration`; billed seconds = their sum). When the result has no usage it prints nothing — describe the final duration instead, and never invent numbers.
3. If `--return-last-frame` was passed at submission, prints the last-frame image link to standard error (`data.data[0].last_frame_url`); with `--last-frame-output PATH` it also saves the last frame locally. A single image link is the first frame by upstream default, so the last-frame link can be passed straight to `animate --image`.

The usage printed by the script is the actual seconds reported by the upstream; charges follow the tokenra.io console's billing. When the user asks what exactly was charged, point them to the tokenra.io console at https://tokenra.io/.

## Wait timeout (exit code 3)

If the task has not finished after the default 30 minutes of waiting, the script exits with status code 3 and prints the task ID, current status, and the command to keep following it. At that point:

- Tell the user the video is still being generated and give the task ID.
- When they want to continue, run:

```text
python scripts/happywan.py status <task id> --wait --output ./out.mp4
```

Do not resubmit. The same task ID can be queried at any time until `SUCCESS` or `FAILURE`.

## Submit without waiting

With `--no-wait`, the script only submits the task, exits with status code 0, and prints `Task submitted: task_…` to standard output. Later:

```text
python scripts/happywan.py status task_xxxxxxxx
python scripts/happywan.py status task_xxxxxxxx --wait --output ./out.mp4
```

`status` without `--wait` queries once: if still in progress it prints the status and exits with code 3; if finished it prints or downloads the result (downloads when `--output` is given); if failed it prints the reason and exits with code 1.

## No response after submission

- When the submit request was interrupted by the network and received no response, resend once with **exactly the same** parameters and `--output` path.
- Once you have a task ID, follow only that task and never submit again.
- If you suspect a task was created but the ID was lost, the gateway has no public "list my tasks" endpoint; ask the user to check the logs/tasks pages of the tokenra.io console at https://tokenra.io/, then decide whether to resubmit.

## Cannot be cancelled

The tokenra.io video API has no cancel function. After submission the task runs to success or failure, and billing is settled on the actual outcome; do not promise the user that it can be cancelled or refunded.
