---
name: sparkray
description:
  Call the SparkRay API (api.sparkray.ai) on the user's behalf - list models and read a model's input
  schema, get a free USD price quote, create and poll paid image / video / audio tasks, read and
  download outputs, retry, purge task content, upload input files, check balance and usage, call
  text models, and verify SparkRay webhooks. Load this before any request to api.sparkray.ai, any
  code that uses SPARKRAY_API_KEY, or any question about SparkRay tasks, prices, errors or webhooks.
metadata:
  short-description: Call the SparkRay API safely, with a quote before every paid task
---

# SparkRay

SparkRay runs AI models behind one HTTPS API at `https://api.sparkray.ai`, billed pay-as-you-go in
USD against the account balance. Creating or retrying a task spends the user's money. Follow this
file literally; it is short on purpose.

- [references/api-workflows.md](references/api-workflows.md) — copy-paste requests for every step,
  exact response fields, the error table, uploads, retries, text models, webhooks.
- [references/safety.md](references/safety.md) — the API key, signed URLs, webhooks, purging.
  Read it before handling a key, a webhook, or deleting content.

If the official SparkRay SDK, CLI or MCP server is already set up in the project, you may use it;
these rules apply to it unchanged.

## Spend rules (non-negotiable)

1. **No usable quote, no task.** Before every create or retry, call the free quote endpoint for the
   exact `model` and `input` you will send. The quote is usable only if `data.amountUsd` (fall back to
   `data.amount`) is present, is a plain decimal and is greater than zero. Missing, empty, zero,
   negative or unparseable means there is no price: stop and tell the user. Never treat a missing
   amount as `0`, and never use a catalog list price instead of a quote.
2. **Ask before spending.** Show the user the quoted USD amount (and `data.maxAmountUsd` when present,
   as the worst case) and get an explicit yes for this request. A quote is an estimate, not a locked
   price, and it reserves nothing. If the user gave a budget, refuse when the worst case is above it.
   If you cannot get or show the quote, do not create the task.
3. **Create with a guard.** Send `expectedCost` set to `amountUsd` exactly as quoted, and an
   `Idempotency-Key` header (a new UUID per logical request, recorded before sending).
4. **409 "review the updated price" means stop.** Nothing was created. Quote again, show the new
   amount, and ask again. Never resubmit at a higher price on your own.
5. **Never resubmit after an unclear outcome.** On a timeout, dropped connection or 5xx without a
   body, either repeat the request with the **same** `Idempotency-Key` (the server returns the
   original task, no second charge) or look the task up. Never send it again under a new key.
   A changed request (model, input, `expectedCost`, webhook URL) always needs a new key.
6. **`review_pending` is not a failure.** When a task shows `errorCode: "review_pending"` while its
   `state` is still `queued` or `running`, the task exists: keep the ID, keep polling, never resubmit.
7. **Money is a reservation until settled.** `estimatedCost` on create and `cost` while
   `settled` is `false` are amounts held, not charged. Only `cost` with `settled: true` is the charge.
8. **Terminal is not downloadable.** `succeeded`, `failed`, `expired`, `canceled` are terminal. Files
   exist only while `output` is present and `contentState` is `present`.
9. Do not loop paid requests. Retry a failed task only when the user asks, with its own quote.

## Lifecycle

1. **Connectivity check (free, read-only):** `GET /v1/models` with the key; IDs are `.data[].id`.
2. **Input schema (free):** `GET /api/v1/models/{model}`; build `input` from `.data.inputSchema`
   (examples in `.data.examples[].input`). Never invent a model ID or an input field.
3. **Quote (free):** `POST /api/v1/jobs/quote` with `{"model","input"}`; read `.data.amountUsd`.
4. **Confirm:** show the amount, get an explicit yes (rule 2).
5. **Create (paid):** `POST /v1/tasks` with `{"model","input","expectedCost"}` and `Idempotency-Key`.
   HTTP 202; the task ID is top-level `.taskId`.
6. **Poll (or use a webhook):** `GET /v1/tasks/{taskId}` progressively from 2 s up to 15–20 s with
   jitter (honoring `X-SparkRay-Poll-After-Ms` and `Retry-After` on 429/503, with no nested retry
   inside the poll loop) until `state` is terminal; prefer `webhookUrl` for long tasks when a public
   HTTPS receiver is available. If you give up waiting, report the task ID: the task keeps running
   and is billed normally; resume polling later.
7. **Read outputs:** `.output` is model-specific; on `failed` / `expired` / `canceled` report
   `errorCode` and `errorMessage`, plus `cost` and `settled`.

Exact requests for each step: [references/api-workflows.md](references/api-workflows.md#lifecycle-step-by-step).
Error handling: [references/api-workflows.md](references/api-workflows.md#errors).

## Library and prompt preparation

- With `read_assets`, use `GET /api/v1/assets/usage` for quota and
  `GET /api/v1/assets/entities?kind=character` for Cast. Read
  `GET /api/v1/assets/entities/{id}` and pass the ordered `assets[].uri` references to the model.
- `POST /api/v1/prompts/enhance` is a separate paid rewrite. Read the public offer, obtain approval
  for its maximum USD cost, then send one request with a fresh idempotency key. Quote generation
  separately using the rewritten prompt.
- Anthropic clients may use `x-api-key` instead of Bearer on `POST /v1/messages` only.

## Studio, imports and local batches

- **Cinema**. Give `sparkray_cinema_shot` a `goal`. Plan camera movement, lens, lighting, color and
  duration. Put creative direction in the prompt and send only fields allowed by the live schema.
  For `sparkray_multi_shot_storyboard`, quote and approve the text-to-image keyframes first.
  Review them, then quote each image-to-video clip with its approved frame and confirm the total.
- **Cast**. Use `sparkray_cast_consistent_video` to select the character and confirm permission.
  Reuse the same `sparkray://a/` image across shots. Keep temporary previews out of saved inputs.
  `sparkray_enhance_and_generate` requires two approvals, one for the rewrite and one for generation.
- **Import**. Hosted and local MCP accept a direct public HTTPS media or LoRA URL through
  `sparkray_file_import`. The CLI equivalent is `sparkray files import <url>`.
  `POST /api/v1/files/import` returns a temporary `data.uri`. Never pass local paths or credentials
  to the remote tool. Use local `sparkray_upload_file` for files on the user's computer.
- **Compare**. Pass 2–8 model IDs and the same input to `sparkray_quotes_compare` or run
  `sparkray compare <model1> <model2> --input @input.json --json`. This is free.
  Exclude rows with errors. Recheck the chosen model's exact worst case before spending.
- **Batch**. Use one `{"model":"<id>","input":{}}` object per JSONL line or a CSV with
  `model,input` and a quoted JSON input cell. Run `sparkray batch quote shots.jsonl` first.
  Show the combined worst case and get approval. Only then use
  `sparkray batch run shots.jsonl --max-total-cost <approved-usd> --concurrency 4 --state-file shots.state.json --download out`.
  Preserve the manifest order and state file. Resume with that same command after interruption.
  Each row gets a deterministic idempotency key. Never delete state to bypass a refusal.
  A single `sparkray run` also accepts `--download out`.

## CLI transcription and webhook replay

- `sparkray audio transcribe <file> --model <id> --format text --out <new-path>` sends a paid
  request immediately. Choose a callable `/speech-to-text` model and a local recording up to
  25 MiB. This route cannot enforce `expectedCost`. For agent-initiated spending use the guarded
  task lifecycle above. On `transcription_pending`, check the existing task before any retry.
- With explicit approval and `manage_webhooks`, use
  `sparkray webhooks replay <delivery-id> --idempotency-key <key> --json` to send the event again.
  Record the returned `id`, `status`, `eventType` and `idempotencyKey`. A queued replay may still
  trigger actions at the destination. Reuse the key for the same replay if the outcome is unclear.

## Never

- Never print, echo, log or write the API key anywhere: read it from `SPARKRAY_API_KEY` only.
- Never save signed download URLs into files, logs, commits or saved workflows.
- Never call a cancel endpoint: there is none. Purging content (`DELETE /v1/tasks/{taskId}/content`)
  is permanent, works only on finished tasks, is not a cancel and not a refund. Confirm it first.
- Never invent prices, limits or capabilities; read them from the API.

## Report back

Tell the user: the model ID, the quoted amount and what they approved, the `Idempotency-Key`, the
task ID and request ID (`X-SparkRay-Request-Id` header or `request_id`), the final `state`, `cost`
with whether it is `settled`, and where the outputs are. Never claim a step succeeded without
observing it.
