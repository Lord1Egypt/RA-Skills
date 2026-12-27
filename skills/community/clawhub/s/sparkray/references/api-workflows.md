# SparkRay API workflows

Base URL `https://api.sparkray.ai`. Authenticated requests normally send `Authorization: Bearer <key>` with the key
from `SPARKRAY_API_KEY` (keys start with `sk-sr-`). Money is a decimal USD **string** with up to 9
fractional digits; never parse it into a binary float to compare amounts. Times are RFC 3339 UTC.
Task IDs look like `sr_…`, uploaded files `sparkray://f/…`, saved assets `sparkray://a/…`.

## Contents

- [Two response shapes](#two-response-shapes)
- [Lifecycle, step by step](#lifecycle-step-by-step)
- [Errors](#errors)
- [Retries and idempotency](#retries-and-idempotency)
- [Task history and purge](#task-history-and-purge)
- [Retry a finished task](#retry-a-finished-task)
- [Upload a local file](#upload-a-local-file)
- [Download an output](#download-an-output)
- [Balance and usage](#balance-and-usage)
- [Library and Cast](#library-and-cast)
- [Prompt enhancement](#prompt-enhancement)
- [Text models](#text-models)
- [Webhooks](#webhooks)

## Two response shapes

- **`/v1/*`** answers with a bare JSON object. Errors are
  `{"error":{"message","type","code","param"}}` with the real HTTP status.
- **`/api/v1/*`** wraps everything in `{"code","msg","data","request_id"}`, success and error alike.
  Success is `code: 200`. On errors read `code` (it may be a 5-digit business code such as `40201`),
  `msg`, and `data.reason` when present. The HTTP status is set too.
- Every response carries the request ID in the `X-SparkRay-Request-Id` header. Keep it for support.

The tasks you create are visible only to the same key: another key's task ID answers 404.

## Lifecycle, step by step

Each block is complete on its own and safe under `set -euo pipefail`. They need `bash`, `curl`
(7.76 or newer) and `jq`. The prelude is the same in every block: it keeps the key off the command
line and prints error bodies to stderr.

### 1. Connectivity check (free)

```bash
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}

# Model IDs the key can call. Read `.data`, not `.data.items`.
sr "$BASE/v1/models" | jq -r '.data[].id'
```

A 401 here means the key is wrong; fix that before anything else. `GET /api/v1/models` returns the
richer catalog (envelope, rows under `.data.items[]`, each with `.model`).

### 2. Read the model's input schema (free)

```bash
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
MODEL="${MODEL:?set MODEL to an ID from GET /v1/models}"

# The model ID contains "/" and is sent as path segments, not URL-encoded.
sr "$BASE/api/v1/models/$MODEL" > model.json
jq '.data.inputSchema' model.json
jq '.data.examples[0].input // empty' model.json
```

Build the task input from `.data.inputSchema` and save it as `input.json` (a JSON object). Use
only fields the schema defines. Public HTTPS media URLs can be used directly; local files must be
uploaded first ([Upload a local file](#upload-a-local-file)).

### 3. Quote (free, creates nothing)

```bash
# FREE: asks for a price. Creates nothing, reserves nothing, charges nothing.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
MODEL="${MODEL:?set MODEL to an ID from GET /v1/models}"
DECIMAL='^[0-9]+(\.[0-9]{1,9})?$'
# Decimal USD string -> integer nano-dollars, so amounts are compared without floating point.
nano() {
  local int=${1%%.*} frac=""
  if [[ $1 == *.* ]]; then frac=${1#*.}; fi
  frac="${frac}000000000"
  echo $(( 10#$int * 1000000000 + 10#${frac:0:9} ))
}

jq -e 'type == "object"' input.json > /dev/null
jq -n --arg model "$MODEL" --slurpfile input input.json '{model: $model, input: $input[0]}' > quote-request.json
sr -X POST "$BASE/api/v1/jobs/quote" -H 'Content-Type: application/json' --data-binary @quote-request.json > quote.json

AMOUNT=$(jq -r '.data.amountUsd // .data.amount // empty | strings' quote.json)
if [[ ! $AMOUNT =~ $DECIMAL ]] || (( $(nano "$AMOUNT") <= 0 )); then
  echo "No usable quote (amountUsd: ${AMOUNT:-missing}). Do not create the task." >&2
  exit 1
fi
WORST="$AMOUNT"
MAX=$(jq -r '.data.maxAmountUsd // empty | strings' quote.json)
if [[ $MAX =~ $DECIMAL ]] && (( $(nano "$MAX") > $(nano "$AMOUNT") )); then WORST="$MAX"; fi
if [[ -n ${MAX_COST_USD:-} ]]; then
  if [[ ! $MAX_COST_USD =~ $DECIMAL ]]; then echo "MAX_COST_USD is not a decimal amount." >&2; exit 1; fi
  if (( $(nano "$WORST") > $(nano "$MAX_COST_USD") )); then
    echo "Worst case $WORST USD is above the budget of $MAX_COST_USD USD. Do not create the task." >&2
    exit 1
  fi
fi
echo "Quoted $AMOUNT USD (worst case $WORST USD). Ask the user to approve before creating the task."
```

Quote fields under `.data`: `amountUsd` (the amount that would be reserved for this exact input),
`amount` (same value), `currency` (`"USD"`), `unit`, `quantity`, `priceType` (`"estimate"`), and for
some models `expectedAmountUsd` / `maxAmountUsd`. While a time-limited price applies you may also see
`regularAmountUsd`, `offerLabel`, `offerPercent`, `offerEndsAt`. There is no quote ID and nothing to
pass back except the amount itself, as `expectedCost`. Quote errors: 400 fix the input, 403 the key
may not use this model, 503 pricing is unavailable: no price means no task; try again later.

### 4. Create the task (paid)

Run this only after the user approved the quoted amount, with the same `input.json`.

```bash
# PAID: creates a task and spends the user's money. Run only after the user approved the quote.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
MODEL="${MODEL:?set MODEL to the model that was quoted}"
EXPECTED_COST="${EXPECTED_COST:?set EXPECTED_COST to amountUsd exactly as quoted and approved}"
# One key per logical request. After an unclear outcome, run this block again with the SAME key.
IDEMPOTENCY_KEY="${IDEMPOTENCY_KEY:-$(uuidgen | tr '[:upper:]' '[:lower:]')}"
echo "Idempotency-Key: $IDEMPOTENCY_KEY"

jq -n --arg model "$MODEL" --arg cost "$EXPECTED_COST" --slurpfile input input.json \
  '{model: $model, input: $input[0], expectedCost: $cost}' > task-request.json
sr -X POST "$BASE/v1/tasks" -H 'Content-Type: application/json' \
  -H "Idempotency-Key: $IDEMPOTENCY_KEY" --data-binary @task-request.json > task.json
jq -r '"taskId: \(.taskId)  state: \(.state)  reserved: \(.estimatedCost) USD"' task.json
```

The answer is HTTP 202 with a bare object: `taskId` (top level), `id` (same value), `model`,
`state` (`queued` or `running`), `estimatedCost` (the amount **reserved**, not the final charge),
`createdAt`. To be told when it finishes instead of polling, add `"webhookUrl": "https://…"` (public
HTTPS only) to the body; see [Webhooks](#webhooks).

### 5. Wait for a terminal state

```bash
# FREE: reads the task until it finishes. Never creates anything.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
TASK_ID="${TASK_ID:?set TASK_ID to the taskId from the create response}"
WAIT_SECONDS="${WAIT_SECONDS:-1260}"  # the task deadline (20 minutes) plus a 60 s grace

headers=$(mktemp)
trap 'rm -f "$headers"' EXIT

# Parse Retry-After (delta-seconds or HTTP-date) into positive seconds.
retry_after_secs() {
  local raw
  raw=$(awk '{ sub(/\r$/, ""); if (tolower($0) ~ /^retry-after:[ \t]*/) { sub(/^[^:]*:[ \t]*/, ""); print; exit } }' "$headers")
  [[ -z $raw ]] && return 0
  if [[ $raw =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
    awk -v s="$raw" 'BEGIN { if (s > 0) printf "%.3f\n", s }'
    return 0
  fi
  local target now
  target=$(LC_ALL=C date -u -d "$raw" +%s 2>/dev/null || LC_ALL=C date -j -u -f "%a, %d %b %Y %H:%M:%S %Z" "$raw" +%s 2>/dev/null || true)
  now=$(date -u +%s)
  if [[ -n $target ]] && (( target > now )); then echo $(( target - now )); fi
}

# Read optional server poll hint header X-SparkRay-Poll-After-Ms, clamped to 500..30000 ms.
poll_after_secs() {
  local raw
  raw=$(awk '{ sub(/\r$/, ""); if (tolower($0) ~ /^x-sparkray-poll-after-ms:[ \t]*/) { sub(/^[^:]*:[ \t]*/, ""); print; exit } }' "$headers")
  if [[ $raw =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
    awk -v ms="$raw" 'BEGIN {
      if (ms <= 0) exit
      if (ms < 500) ms = 500
      if (ms > 30000) ms = 30000
      printf "%.3f\n", ms / 1000.0
    }'
  fi
}

# Apply ±25% jitter after clamping, or +0..25% positive jitter for server-requested delays.
jittered_sleep() {
  local base="$1" mode="$2" left="$3" r="$RANDOM"
  awk -v base="$base" -v mode="$mode" -v left="$left" -v r="$r" 'BEGIN {
    u = r / 32767.0
    if (mode == "positive") d = base * (1.0 + u * 0.25)
    else if (mode == "hint") d = base * (1.0 + u * 0.15)
    else d = base * (0.75 + u * 0.50)
    if (d > left) d = left
    if (d < 0.05) d = 0.05
    printf "%.3f\n", d
  }'
}

delay="2.0"
max_delay="20.0"
while :; do
  : > "$headers"
  # Single attempt per poll (no inner curl --retry) so 429/503 responses are never amplified.
  code=$(curl -sS --connect-timeout 10 --max-time 30 -D "$headers" -o status.json -w '%{http_code}' \
    -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") "$BASE/v1/tasks/$TASK_ID") || code=000
  next_sleep=""
  case "$code" in
    200)
      state=$(jq -r '.state' status.json)
      case "$state" in succeeded | failed | expired | canceled) break ;; esac
      echo "state: $state $(jq -r '.errorCode // ""' status.json)"
      hint=$(poll_after_secs)
      if [[ -n $hint ]]; then
        next_sleep=$(jittered_sleep "$hint" hint $(( WAIT_SECONDS - SECONDS )))
      fi
      ;;
    000 | 429 | 5??)
      echo "temporary error ($code); still waiting" >&2
      ra=$(retry_after_secs)
      if [[ -n $ra ]]; then
        next_sleep=$(jittered_sleep "$ra" positive $(( WAIT_SECONDS - SECONDS )))
      fi
      ;;
    *) cat status.json >&2; echo >&2; exit 1 ;;
  esac
  left=$(( WAIT_SECONDS - SECONDS ))
  if (( left <= 0 )); then
    echo "Stopped waiting. Task $TASK_ID keeps running and is billed normally: poll it later, do not resubmit." >&2
    exit 3
  fi
  if [[ -z $next_sleep ]]; then
    next_sleep=$(jittered_sleep "$delay" poll "$left")
  fi
  sleep "$next_sleep"
  delay=$(awk -v d="$delay" -v cap="$max_delay" 'BEGIN { n = d * 1.5; if (n > cap) n = cap; printf "%.3f\n", n }')
done
jq '{taskId, state, settled, cost, contentState, errorCode, errorMessage, output}' status.json
```

Polling guidance:

- Start fast (`2 s → 3 s → 4.5 s` in the first ~15 s) for quick image/audio jobs, then back off
  progressively to **15–20 s** for long video tasks, applying jitter (`±25%`) **after** clamping so
  concurrent callers do not synchronize.
- Make each poll a single HTTP attempt — never run an inner retry loop (`curl --retry`, SDK
  `maxRetries`) inside a polling loop, or transient errors/429s multiply traffic by 3x.
- On `429` or `503`, honor `Retry-After` (delta-seconds or HTTP-date) with `+0..25%` positive
  jitter (bounded only by your wait deadline); never discard `Retry-After` and poll at 5 s.
- Honor the optional `X-SparkRay-Poll-After-Ms` response header (clamped to `500 ms`–`30 s` with
  small positive jitter) when present.
- For server-side workflows with a public HTTPS receiver, prefer `webhookUrl` over polling.

The task record (`GET /v1/tasks/{taskId}`, bare object): `taskId`, `model`, `state`, `cost`,
`settled`, `createdAt`, `deadlineAt`, `contentState` (`present` or `purged`), `retention`
(`outputsExpireAt`, `promptsExpireAt`), and when present `input`, `output`, `errorCode`,
`errorMessage`, `completedAt`, `sourceTaskId`, `purgedAt`.

- `state` is `queued`, `running`, `succeeded`, `failed`, `expired` or `canceled`; the last four are
  terminal; `deadlineAt` is `createdAt` plus 20 minutes.
- `errorCode: "review_pending"` with `queued` / `running`: the submission is being verified. Keep
  polling with the same task ID. Do not resubmit.
- `errorCode: "submission_rejected"` with `failed`: rejected before it ran; the reservation was
  released. Do not send the same input again unchanged.
- `cost` is the reservation while `settled` is `false`, the final charge once `settled` is `true`.

### 6. Read the outputs

`output` is model-specific JSON. Do not assume a shape: lists of results usually sit under one of
`assets`, `images`, `videos`, `audios`, `outputs`, `files`, `resultUrls`, `urls` or `data`. Files can
be fetched only while `output` is present and `contentState` is `present`; outputs expire at
`retention.outputsExpireAt`. To get a fresh link for an output use
[Download an output](#download-an-output). Save the files the user wants to keep; do not store the
links themselves.

## Errors

On the `/v1/*` shape read `error.code` and `error.message`; on `/api/v1/*` read `code`, `msg` and
`data.reason`. `POST /v1/tasks` errors always carry `error.code: "task_creation_failed"`: decide by
the HTTP status and refine with the `message` text below; when nothing matches, act on the status.

| What you see | Meaning | Do this |
| --- | --- | --- |
| 401 · `invalid_api_key` · `code` 401 | Key missing, wrong, revoked or expired | Ask the user to check `SPARKRAY_API_KEY`. Do not retry. |
| 402 · message `insufficient balance` · `code` 40201 | Balance too low | Ask the user to top up the balance. Do not retry. |
| 402 · `spend_cap_exceeded` · message `…spend cap exceeded` · `code` 40202 | A spend cap on the key or workspace is reached | Ask the user to raise the cap or use another key. Topping up does not help. |
| 403 · `forbidden` · `code` 403 | The key lacks the permission for this call | Tell the user which permission is missing: `run_models`, `read_tasks`, `read_usage`, `read_balance`, `read_assets`, `manage_assets` or `purge_tasks`. Not a balance problem. |
| 403 · message `model not allowed for this API key` · `code` 40301 | The key is limited to other models | Allow the model on the key, or use another model. |
| 403 · `code` 40302 | This client IP is not allowed for the key | Fix the key's IP allow-list. |
| 400 · `invalid_request` · `code` 400 | Bad request body | Fix the input against `.data.inputSchema`. Do not resend unchanged. |
| 400 · `code` 40004 | Unsupported parameter combination | Change the named parameter. |
| 400 · message `choose a public HTTPS URL for the webhook` | Bad `webhookUrl` | Use a public HTTPS URL. |
| 400 · `data.reason` `QUOTE_REQUIRED` | Retry sent an invalid `expectedCost` | Quote and send a positive `expectedCost`. |
| 404 · `not_found` · `model_not_found` · `code` 404 | Unknown ID, or a task created by another key | Check the ID and the key. |
| 409 · message `review the updated price` · `code` 40901 | The price is now higher than `expectedCost`; nothing was created | Quote again, show the new amount, ask again. Never resubmit on your own. |
| 409 · message `use a new idempotency key for a different request` | This `Idempotency-Key` was used for a different request | Look up what the first request created. Only a deliberately changed request gets a new key. |
| 409 · `data.reason` `RETRY_UNAVAILABLE` / `RETRY_IN_BATCH` | This task cannot be retried | Quote and create a new task instead, with the user's approval. |
| 409 · `purge_failed` | Task not finished, not settled, or being verified | Wait until it is terminal and settled, then purge. |
| 410 · `data.reason` `ASSET_UNAVAILABLE` | The output is gone | It cannot be downloaded any more. Do not retry. |
| 413 | Upload too large | Use a smaller file (`maxBytes` from the upload ticket). |
| 429 · message `too many active tasks…` · `code` 42901 | Too many tasks running | Wait for a running task to finish; do not retry right away. |
| 429 · `rate_limit_exceeded` · `code` 429 | Rate limited | Wait `Retry-After` seconds plus `+0..25%` positive jitter when the header is present (seconds or HTTP-date); it is not always sent, so otherwise back off (0.5 s doubling, up to 8 s, with jitter). Give up after a few attempts. |
| 503 on quote · message `pricing is temporarily unavailable…` | No price available | Do not create the task. Try again later. |
| 503 · message `this model is temporarily unavailable…` | Model briefly unavailable | Try again later, or choose another model with the user. |
| 500 / 502 / 503 / 504, `upstream_error`, `unavailable` | Server side, temporary | Reads: retry with backoff. Creates: retry only with the same `Idempotency-Key`, or look the task up. |
| Timeout or dropped connection on a create | Unknown whether it was created | Same `Idempotency-Key` again, or `GET /v1/tasks?id=…` / list recent tasks. Never a new key. |

## Retries and idempotency

- Send an `Idempotency-Key` (a UUID, at most 255 characters) on every create and retry. Same key and
  same request returns the original task: no duplicate, no second charge. Same key with a different
  request (model, input, `expectedCost`, webhook URL) is a 409.
- Retry automatically only reads, quotes, purges, and creates that carry an idempotency key, and only
  on network errors, 429 and 5xx: two retries, backoff from 0.5 s doubling to at most 8 s with jitter,
  `Retry-After` honoured with `+0..25%` positive jitter when present. Inside a task-polling loop,
  disable inner retries (single attempt per poll) and back off progressively up to 15–20 s with
  jitter so transient failures never amplify. Never retry 400, 401, 402, 403, 404, 409.
- Streams (`/api/v1/jobs/stream`) are never retried automatically: a retry is a second paid request.

## Task history and purge

```bash
# FREE: list recent tasks, newest first.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}

query=(--data-urlencode "limit=20")
if [[ -n ${CURSOR:-} ]]; then query+=(--data-urlencode "cursor=$CURSOR"); fi
sr --get "$BASE/v1/tasks" "${query[@]}" \
  | jq '{has_more, next_cursor, tasks: [.data[] | {taskId, model, state, cost, settled, createdAt}]}'
```

The list is `{"object":"list","data":[…],"has_more","next_cursor"}`; pass `next_cursor` as
`cursor` for the next page (`""` means there is none). Filters: `limit` (1–100, default 50),
`state` (comma-separated), `model`, `from` (inclusive) and `to` (exclusive) as RFC 3339 or
`YYYY-MM-DD`, `id` (exact task ID), `q` (exact task or request ID).

**Purge** permanently deletes a finished task's inputs and outputs:
`DELETE /v1/tasks/{taskId}/content` (needs `purge_tasks`). It answers
`{"taskId","contentState":"purged","contentRemovedBy":"user","purgedAt","billingRetained":true,…}`.
It is idempotent, cannot be undone, is not a refund (billing records stay), and is **not** a cancel:
SparkRay has no cancel. Confirm with the user and let them save what they need first. It answers 409
while the task is still queued, running, being verified or not settled.

## Retry a finished task

`POST /api/v1/jobs/retry` creates a **new paid task** from a task whose request is still retained.
Quote first: read the old task (`GET /v1/tasks/{taskId}`), write its `.input` to `input.json`, set
`MODEL` to its `.model`, run the quote block, and get approval.

```bash
# PAID: creates a new task from a retained request. Run only after the user approved the quote.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
TASK_ID="${TASK_ID:?set TASK_ID to the task to retry}"
EXPECTED_COST="${EXPECTED_COST:?set EXPECTED_COST to amountUsd exactly as quoted and approved}"
IDEMPOTENCY_KEY="${IDEMPOTENCY_KEY:-$(uuidgen | tr '[:upper:]' '[:lower:]')}"
echo "Idempotency-Key: $IDEMPOTENCY_KEY"

jq -n --arg task "$TASK_ID" --arg cost "$EXPECTED_COST" '{taskId: $task, expectedCost: $cost}' > retry-request.json
sr -X POST "$BASE/api/v1/jobs/retry" -H 'Content-Type: application/json' \
  -H "Idempotency-Key: $IDEMPOTENCY_KEY" --data-binary @retry-request.json \
  | jq '.data | {taskId, sourceTaskId, state, estimatedCost}'
```

The new task ID is `.data.taskId`; poll it like any other task.

## Upload a local file

Never put file bytes or base64 into `input`. Upload the file and use the returned `uri`
(`sparkray://f/…`) in the input field. Uploads are temporary (at most 24 hours).

```bash
# FREE: uploads a local file and prints its sparkray://f/ URI.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
FILE="${FILE:?set FILE to the local file path}"
CONTENT_TYPE="${CONTENT_TYPE:?set CONTENT_TYPE, for example image/png}"

BYTES=$(wc -c < "$FILE" | tr -d ' ')
jq -n --arg type "$CONTENT_TYPE" --argjson bytes "$BYTES" '{contentType: $type, bytes: $bytes}' > upload-request.json
sr -X POST "$BASE/api/v1/common/upload-url" -H 'Content-Type: application/json' \
  --data-binary @upload-request.json > ticket.json

# PUT the bytes with exactly the returned headers. The URL is presigned: no Authorization header.
put_headers=()
while IFS= read -r header; do put_headers+=(-H "$header"); done \
  < <(jq -r '.data.headers // {} | to_entries[] | "\(.key): \(.value)"' ticket.json)
curl -sS --fail-with-body -X PUT ${put_headers[@]+"${put_headers[@]}"} --data-binary @"$FILE" \
  "$(jq -r '.data.uploadUrl' ticket.json)" > /dev/null

FILE_ID=$(jq -r '.data.fileId' ticket.json)
sr -X POST "$BASE/api/v1/files/$FILE_ID/commit" | jq -r '.data.uri'
```

A 409 on commit means the uploaded bytes do not match the ticket: request a new ticket and upload
again, once. To import a file from a direct public URL instead, `POST /api/v1/files/import` with
`{"url": "https://…"}` returns the same shape as commit.

## Download an output

`POST /api/v1/common/download-url` with `{"taskId","key"}` (leave `key` empty for the first output)
returns `data: {key, url, expiresAt}`. The URL is short-lived: download it right away, never print it
into logs and never save it in files, commits or workflows. 410 means the output is gone.

```bash
# FREE: downloads one output of a finished task to a local file.
set -euo pipefail
: "${SPARKRAY_API_KEY:?set SPARKRAY_API_KEY in the environment}"
BASE="${SPARKRAY_BASE_URL:-https://api.sparkray.ai}"
sr() {
  local out rc=0
  out=$(mktemp)
  curl -sS --fail-with-body -H @<(printf 'Authorization: Bearer %s\n' "$SPARKRAY_API_KEY") -o "$out" "$@" || rc=$?
  if (( rc == 0 )); then cat "$out"; else cat "$out" >&2; echo >&2; fi
  rm -f "$out"
  return "$rc"
}
TASK_ID="${TASK_ID:?set TASK_ID to a finished task}"
OUT_FILE="${OUT_FILE:?set OUT_FILE to the local file to write}"

jq -n --arg task "$TASK_ID" --arg key "${OUTPUT_KEY:-}" '{taskId: $task, key: $key}' > download-request.json
url=$(sr -X POST "$BASE/api/v1/common/download-url" -H 'Content-Type: application/json' \
  --data-binary @download-request.json | jq -r '.data.url')
curl -sS --fail -o "$OUT_FILE" "$url"
echo "saved $OUT_FILE"
```

## Balance and usage

- `GET /api/v1/chat/credit` → `.data.available` (spendable USD), `.data.held` (reserved by running
  tasks), `.data.balance` (same as `available`), `.data.currency`. Needs `read_balance`.
- `GET /api/v1/usage?from=YYYY-MM-DD&to=YYYY-MM-DD` (UTC, both inclusive, default the last 30 days) →
  `.data.totalCalls`, `.data.totalSpend`, `.data.pendingCalls`, `.data.heldUsd`, and breakdowns in
  `.data.days`, `.data.models`, `.data.origins`, `.data.keys`. Needs `read_usage`.

Neither is required before a task; the server checks funds when it accepts one.

## Library and Cast

These Bearer reads require `read_assets`. Read `GET /api/v1/assets/usage` for `data.usage.bytes`,
`data.usage.count`, `data.limits`, `data.tier` and `data.full`. List characters with
`GET /api/v1/assets/entities?kind=character&limit=50`. Pass `data.nextCursor` as the URL-encoded
`cursor` until absent. Each row in `data.items` has an `id` for `GET /api/v1/assets/entities/{id}`.
Preserve the order of `data.assets[].uri` when filling the model's reference fields.
Use `previewUrl` for temporary display only. Edit Cast in the web library.

## Prompt enhancement

Read the anonymous `GET /console/v1/catalog/prompt-enhance` offer. Stop unless `data.available`
is true and `data.maxCostUsd` is a positive decimal within budget. Ask for approval of that
maximum before this paid call. Use Bearer with `run_models` and record a fresh `Idempotency-Key`.
Send `POST /api/v1/prompts/enhance` with a body such as
`{"prompt":"rain at dusk","task":"text-to-video","approach":"expand","look":"cinematic"}`.
The SDK option `taskType` maps to the wire field `task`. Only `prompt` is required (1–4000 characters).
Read `data.prompt`, `data.taskId`, `data.costUsd`, `data.settled` and `data.replayed`. Reuse the same
key after an ambiguous outcome only for the unchanged rewrite. Quote and approve generation separately.

## Text models

Anthropic clients can send `x-api-key` with the SparkRay key on `POST /v1/messages` as an
alternative to `Authorization: Bearer`. Send one authentication header and keep keys out of URLs.

Text models use registered protocol-compatible routes on the same host and key:
`POST /v1/chat/completions`, `/v1/responses`, `/v1/messages`, `/v1/embeddings`, `/v1/audio/speech`,
`/v1/images/generations`, `/v1/images/edits`, and `POST /v1/videos`, `GET /v1/videos/{id}`,
`GET /v1/videos/{id}/content`. An OpenAI-compatible client takes the base URL
`https://api.sparkray.ai/v1`. Only these routes exist; do not assume any other.

These calls are billed to the same balance. Confirm with the user before running them in bulk.
`POST /api/v1/jobs/stream` with `{"model","input"}` streams chat-completion chunks as
`text/event-stream` (`data: {…}` lines, ending with `data: [DONE]`; the task ID is in the
`X-SparkRay-Task-Id` header). Check the HTTP status and content type before parsing: a failure
before the stream starts is a normal JSON error. An `error` object inside a `data:` line, or an end
without `[DONE]`, means the answer is incomplete. Never retry a stream automatically.

## Webhooks

Add `webhookUrl` (public HTTPS) to a create request to receive `task.succeeded` or `task.failed`
(the latter also covers `expired` and `canceled`: read `state`). The body is
`{"event","taskId","model","state","settled","cost","createdAt","completedAt","output","errorCode","errorMessage"}`
(optional fields omitted when empty); a test delivery is `{"event":"webhook.test","test":true,"version":1}`.
Verify every delivery before trusting it: [safety.md](safety.md#webhooks). Answer 2xx quickly,
deduplicate on `X-SparkRay-Delivery`, and treat the webhook as a hint: read `GET /v1/tasks/{taskId}`
for the authoritative record. A redelivery never re-runs or re-bills a task.
