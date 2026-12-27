# Errors and recovery

This page covers the script's exit codes, common errors, billing impact, and how to handle them. General rule: **never retry a failure automatically, and never submit twice**; only when the submit request received no response at all (network interruption) may exactly the same content be sent again.

## Exit codes

| Exit code | Meaning | What to do |
|---|---|---|
| 0 | Success (or `--dry-run`, or `--no-wait` submitted successfully) | Deliver the result |
| 1 | Parameter or API error, task failure, download failure, validation error | Read the error message; see the tables below |
| 2 | API key not configured (`require_api_key` exit) or argparse usage error | When no key is configured, stop first and follow First-time setup in SKILL.md: have the user sign up / sign in at https://tokenra.io/zh/ → top up on the console's Wallet page → create a key under API Keys → paste it into their own agent (WorkBuddy, Claude Code, Codex, etc.) → run `python scripts/seedance26.py init --api-key sk-...`; for usage errors, fix the arguments per the message |
| 3 | Wait timed out, or waiting was interrupted, while the task is still running | Continue with `status <task id> --wait --output ./out.mp4` |

Exit code 2 has two sources: when the script prints `Error: tokenra.io API key is not configured.` the key is missing; when it prints an argparse usage error, the command-line arguments are wrong (for example `--resolution 480p`, `--format webm`). Tell them apart by the text.

## HTTP errors (on submit or query)

The script prints HTTP errors in one format:

```text
API error (HTTP <status>[, <code>]): <message>
Hint: <suggested fix>
```

| HTTP | Common error codes / messages | Meaning | What to do |
|---|---|---|---|
| 400 | `invalid_resolution` / `invalid_size` / `invalid_duration` / `draft_not_supported` / `too_many_images` / `too_many_videos` / `too_many_audios` / `missing_video` / `task_not_exist` | Invalid parameters, content blocked, or the task does not exist | Adjust the parameters or media per the error message and show a new production card; `task_not_exist` means the task ID is wrong or the task was submitted with a different account |
| 401 | Invalid or expired key | Key problem | Have the user create a new key on the console's API Keys page (https://tokenra.io/keys) and run `python scripts/seedance26.py init --api-key sk-...` to overwrite the old key; do not keep retrying |
| 403 | `quota` / insufficient-balance related | Insufficient balance (or no top-up yet), or the key is disabled, or the group has no access to this model | When the balance is low, ask the user to top up on the **Wallet** page at https://tokenra.io/dashboard/overview (minimum $10; sign in at https://tokenra.io/zh/ first) and retry; otherwise check the key and group |
| 404 | — | Endpoint or task does not exist | Confirm the model ID is `doubao-seedance-2-6-261215` and the task ID is correct |
| 429 | Rate limit / saturated upstream load | Temporary error | Retry later; do not rerun `init` |
| 500 / 502 / 503 | Service temporarily unavailable / upstream channel error / upstream balance exhausted | Temporary error | Retry later; do not rerun `init` |

When the network is unreachable the script prints `Network error: … Check your connection and try again.` (internal status code 0). If this happens on the **submit request** and no response was received at all, you may resend exactly the same content with the same `--output` path. If it happens on a query request, the task was most likely already created — first check whether a task ID has already been returned: the script prints `Task submitted: …` only after it received a response and parsed the task ID.

## Task failure (status is FAILURE)

The script outputs something like:

```text
Task failed: task_xxxxxxxx
  Reason: <gateway fail_reason, or upstream error.message>
Hint: failed tasks are not retried automatically, and the quota pre-charged at submission is refunded. …
```

Common failure reasons (from the upstream):

- **Content moderation failed**: the prompt or media triggered the content safety policy. Rewrite the prompt or replace the media, then show a new production card.
- **Task type mismatch** (upstream error code `InvalidParameter.TaskTypeMismatch`): the prompt's intent does not match the chosen route. For example, the `reference` prompt says "replace" or "extend", or the `edit` prompt lacks an editing verb, or the `extend` prompt lacks an extension verb. Rewrite the prompt per [Prompt guide](prompt-guide.md), or switch to the right route.
- **Media cannot be downloaded or does not meet the format requirements**: the link expired, requires a login, or the format/duration/size is out of limits. Use a public direct link or a file that meets [Media requirements](media-requirements.md).
- **Upstream generation timed out or internal error**: retry later.

How to handle: tell the user the failure reason in plain language; failures are not charged and the pre-charge is refunded; after fixing the problem, **ask the user whether to try again** — do not resubmit on your own.

## Local validation errors (before submission, no charge)

These errors exit with status code 1 and send no request:

| Message | Cause | What to do |
|---|---|---|
| `Error: tokenra.io API key is not configured.` (exit code 2) | No `--api-key`, no `TOKENRA_API_KEY`, and no `~/.tokenra/config.json` | Have the user sign up / sign in at https://tokenra.io/zh/ → top up on the console's Wallet page → create a key under API Keys → paste it into their own agent (WorkBuddy, Claude Code, Codex, etc.) → `python scripts/seedance26.py init --api-key sk-...`; the user can also run `python scripts/seedance26.py init` themselves and paste the key at the prompt |
| `--duration must be between 4 and 30 seconds, or auto` | Duration out of range | Use a whole number from 4 to 30, or `auto` |
| `--duration needs a whole number of seconds from 4 to 30, or auto` | Duration is not a whole number | Same as above |
| `needs a publicly accessible http(s) URL` | A local path or base64 was passed | Ask the user to upload the file publicly and share the link |
| `needs a scene description via --prompt` | Missing prompt | Add `--prompt` (required on every route) |
| `Image to video needs --image…` / `First and last frame video needs both --first… and --last…` / `Video editing needs --video…` / `Video extension needs --video…` | Required media argument missing | Add the missing argument |
| `Reference to video needs at least one of --images, --videos, or --audios.` | No media given on the reference route | Provide at least one kind of media |
| `Error: too many reference images: at most 30 allowed, got …` / `… reference videos …` / `… reference audio clips …` | Too many items | Remove some media |
| `Error: invalid key (HTTP 401).` (`init`) | The key passed or pasted is not usable | Make sure it was copied completely, or create a new key and rerun `init` |
| `Error: the API key cannot be empty.` (`init`) | Pressed Enter without pasting, or `--api-key` was given an empty value | Rerun `init` and paste the key |
| `Task not found…` (`task_not_exist`) | Wrong task ID or a different account | Use the task ID printed at submission and the same key |

## Special cases in `init`

- After the user pastes the key into the chat, the agent passes it non-interactively with `python scripts/seedance26.py init --api-key sk-...` to validate and save it (do not echo the full key back in the reply); without `--api-key`, the script reads the key from the terminal prompt.
- A valid key is verified and saved to `~/.tokenra/config.json`.
- The key is valid but the model list does not include `doubao-seedance-2-6-261215`: the script still saves the key and warns you to check the key's group.
- Validation returns 429: the key is still saved, with a note that it will work shortly.
- Network unreachable or any other status code: the key is still saved, with a warning to double-check.

## Recovery checklist

1. **Key missing / 401** → have the user follow First-time setup in SKILL.md: sign up / sign in at https://tokenra.io/zh/ → top up on the console's Wallet page → create or recreate a key under API Keys → paste it into their own agent → `python scripts/seedance26.py init --api-key sk-...` (at most once per turn).
2. **429 / 5xx / network error** → wait a moment and retry; do not rerun `init`, and do not resubmit with different parameters.
3. **Wait timed out (exit code 3)** → `python scripts/seedance26.py status <task id> --wait --output ./out.mp4`.
4. **Task failed** → explain the reason, fix the problem, ask the user whether to try again; use a new `--output` path.
5. **No response at all after submission (network interruption)** → this is the only case where the exact same command may be resent, keeping the same `--output` path.
6. **Want to change anything** → change the prompt/parameters first, rerun `price`, show a new production card, and submit only after the user confirms.
