# Tasks and results

Every submission creates an asynchronous task. After submitting, the script polls automatically until the task completes, fails, or the wait times out.

## Status flow

The submit response returns the task ID (`task_id`) and the initial status `queued` right away. When you query the task later, `status` is one of these uppercase values:

| Status | Meaning | Finished? |
|---|---|---|
| `NOT_START` | Not started yet | No |
| `SUBMITTED` | Submitted to the queue | No |
| `QUEUED` | Waiting in the queue | No |
| `IN_PROGRESS` | Generating | No |
| `SUCCESS` | Completed | Yes (success) |
| `FAILURE` | Failed | Yes (failure) |
| `UNKNOWN` | Unknown | No (keep polling until timeout) |

The script also prints the progress percentage (for example `Status: IN_PROGRESS (60)`). Queueing and a progress stall for a while are normal; do not resubmit just because it is slow.

## Polling rhythm and wait limit

- Poll interval: 2 → 5 → 10 → 15 seconds, then a fixed 15 seconds.
- Default maximum wait: 1800 seconds (30 minutes), adjustable with `--timeout`.
- A 5-second video usually finishes in a few minutes; a 30-second video can take ten to twenty minutes. Tell the user the rough timing once at submission; that is enough.
- Pressing Ctrl+C while waiting stops the wait; the script exits with status code 3 and prints the command to keep following the task. The task itself keeps running in the background.

## What to do when the wait limit is reached

When the wait times out (or you interrupt it manually), the script prints the task ID and a command like the one below, and exits with **status code 3**:

```text
python scripts/seedance26.py status task_xxxxxxxx --wait --output ./out.mp4
```

Run that command as-is to keep waiting for the same task; the video is downloaded automatically when it completes. Do not switch to a new generation command — that would be another paid call.

## Submit without waiting

Add `--no-wait` when you want to follow up elsewhere or later:

```text
python scripts/seedance26.py generate --prompt "…" --no-wait
```

The script prints the task ID and the command to continue, then exits immediately (status code 0). No file is downloaded at this point, and `--output` has no effect yet.

## Query once

```text
python scripts/seedance26.py status task_xxxxxxxx
```

- Completed: prints the result and downloads as requested (same completion path as `--wait`), status code 0.
- Failed: prints the failure reason, status code 1.
- Still running: prints the status and hints that `--wait` can be added, status code 3.

`status` needs the API key: it can only query tasks submitted with the same account (the same key); otherwise it returns `task_not_exist`.

## What the script prints on completion

```text
✓ Task complete: task_xxxxxxxx
  Actual usage: 87,300 tokens
  Last-frame image: https://…            ← only when the request included --return-last-frame
✓ Saved: ./out.mp4 (1,234 KB)    ← when --output was given
```

- **Video URL**: takes the gateway's `result_url` first; when absent, falls back to `result.videos[0].url[0]` in the raw upstream result (`url` may be an array or a string).
- **Actual usage**: the upstream-settled `usage.completion_tokens` (falls back to `total_tokens` when absent). Use this number when reporting actual usage on delivery; if the script did not print it, describe it by the finished duration instead — do not make up a number.
- **Last-frame image**: only present when the request included `--return-last-frame`; if `--last-frame-output` was also given, the script downloads and saves it. When no last-frame image was returned, the script prints "Hint: the task result has no last-frame image (pass --return-last-frame at submission)."
- Without `--output`, the script prints `✓ Done: <video URL>`.

## Result links are temporary

The video download address (`result_url` and the upstream `result.videos[0].url`) has an expiry and cannot be retrieved after it lapses. Download it with `--output` as soon as the task completes (or save it manually right away). Downloads use a `.part` temporary file plus an atomic replace, so a failed download never leaves a half-written file; the script also prints the original link so you can retry manually.

## Checking the finished video before delivery

Once you have the file, check before handing it over:

- The file exists and is non-empty, and its extension matches `--format`;
- Duration, aspect ratio, and resolution match the spec on the production card; for tasks with sound, confirm there is an audio track;
- The picture matches the prompt and the source media (were the reference materials used correctly, did the edit change only the requested part, does the extension join naturally);
- If a last frame was requested, is it saved so it can be used directly as `--image` for the next segment.

After checking, hand the video to the user and say in plain words the duration, aspect ratio, resolution, and actual usage; suggest at most one next step (for example "Want to change anything else?" or "Shall we continue with the last frame for the next clip?").

## Failed tasks

When a task's status becomes `FAILURE`, the script prints the task ID and the failure reason (the gateway's `fail_reason`, falling back to the upstream `error.message` when empty), and notes that the pre-charged quota is refunded. Failures are not retried automatically: read the reason, explain it to the user in plain words, and after fixing the issue, let the user decide whether to resubmit.

## Cancellation

The tokenra.io video API has no task-cancellation feature. A task cannot be cancelled once submitted; a wait timeout only stops waiting locally, and the task keeps running and is billed when it completes. So always complete the production-card confirmation before submitting.
