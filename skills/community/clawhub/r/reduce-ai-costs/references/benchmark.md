# Compare live inference

Use the local replay in [next-steps.md](next-steps.md) for free cost analysis. This separate live test measures a small synthetic streaming workload. It sends identical arithmetic questions to both services, verifies the integer answer or a mock tool's arguments, and never executes tools. It reads no application files.

## Check the plan first

Choose the exact deployed model ID. The helper covers OpenAI Chat Completions and Anthropic Messages. Skip this test for Responses, custom gateways, incompatible model revisions or unverified pricing. If your app uses tools, add `--tools` to both the preflight and approved live run.

```sh
node "<skill-dir>/scripts/benchmark.mjs" --provider openai --model gpt-5.4-mini --runs 3 --max-usd 0.25
```

Without `--live` this only fetches the public price list anonymously. The equivalent command from the package is `reduce-ai-costs benchmark` with the same flags. For Claude, choose `--provider anthropic` and an exact `claude-...` ID. Each run is a pair of calls. The default is three pairs. The range is one through ten.

## Before adding --live

- Confirm the user's approval for the named providers, model, synthetic prompt type, number of calls and combined USD limit. For a Cheaper Inference-only test, [check for a trial](next-steps.md#try-the-model-with-benchmark-credits). Its fixed probes cannot pay for this comparison. Confirm coverage on both sides before describing the comparison as free.
- Use separate, restricted inference credentials in the environment. Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` for the original provider and `CHEAPER_INFERENCE_API_KEY` for Cheaper Inference. Never paste keys in a prompt or on the command line. Check the credentials correspond to the approved hosts. The helper ignores base URL overrides.
- The combined local guard requires `--max-usd` between 0.000001 and 1. Each call reserves 2,048 input tokens at a conservative rate and requests at most 128 output tokens. Planning checks the full batch against the budget with the higher of public and maker list prices, including available standard scoped token rates. The guard cannot control provider billing changes or surcharges. For a hard dollar limit use provider-side restrictions across both accounts. If that limit is required but unavailable, use only the local replay.
- Once approved, repeat the exact preflight command with `--live`. The helper refreshes prices, alternates which service goes first and makes one request at a time. It applies a 30-second timeout per request with no redirects or retries. A failed request, incomplete usage, unknown cost or reserve breach stops the run. Reconcile any charges before retrying.

## Read the JSON

Report the number of attempted calls, successful streams, correct outputs (`valid`) and paired sample size. `--tools` checks that the model calls only `submit` once with the exact integer answer. An invalid tool call or truncated answer can still be a successful stream. The test measures a simple contract. It cannot establish production task quality or SDK compatibility.

`medianTtftMs` measures time from dispatch to the first text or tool delta. `medianLatencyMs` includes stream completion. `medianOutputTokensPerSecond` uses billed output tokens divided by full request time, including the initial wait. It excludes zero-duration samples. State the timing sample count. There are no separate warmups. Reported cache hits are excluded from timing medians. A missing cache flag does not rule out a hit.

`estimatedUsd` uses returned token counts and the public default rates or maker list. `billedUsd` reports settled Cheaper Inference ledger receipts when available for streamed Chat Completions. Missing charges are null. Reconcile them from the provider's billing records. Do not extrapolate these synthetic test costs to a monthly bill or infer a performance advantage from a handful of calls.
