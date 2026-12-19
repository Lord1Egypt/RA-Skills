# Reversible migration

Audit first. Choose a model with verified savings for its actual token mix and account terms. Ask for permission before editing files. Publishing a PR, testing with live data and activating a route each require separate permission.

## Start with a cost check

If you have a usage export or a recorded sample, start with the savings check. Run it from the application root.

```sh
reduce-ai-costs save --usage ai-usage.jsonl
```

Review the covered calls, pricing basis, exclusions and proposed diff. Without a reporting period these records describe a sample only. If the comparison shows a saving and you approve the change, select the exact model and one eligible file.

```sh
reduce-ai-costs save --usage ai-usage.jsonl --model gpt-5.4-mini --file src/chat.ts --apply
```

Replace the model and path with those in your preview. The command rechecks eligibility before writing. A list-price saving may disappear when you apply your negotiated rates. Verify billing before switching traffic.

## Preview and apply without a usage file

Run in the application root, or pass `--root DIR`. Confirm the patch covers only the approved files and client. Use the same `--catalog FILE` snapshot on both runs for offline pricing. Without it each run fetches the full public catalog in one anonymous request.

```sh
reduce-ai-costs migrate --model gpt-5.4-mini
reduce-ai-costs migrate --model gpt-5.4-mini --apply
```

From a checkout, use `node bin.mjs migrate`. An installed skill can also run `node "<skill-dir>/scripts/migrate.mjs"` with the same options. Preview prints a diff containing the constructor and new routing code. Only `--apply` writes source files. It leaves the existing route active by default. Use a clean working tree or save a backup first. Writes replace individual files atomically. Review any files already updated if a later write fails.

The model filter matches the ID in the application. It selects every eligible file using that ID. Without a filter, preview covers all eligible files and apply requires a single qualifying model. The command checks catalog prices and feature flags. It does not evaluate your invoice, prove compatibility, run your application, install packages or provision credentials.

## Eligible clients

The automatic patch covers direct server-side Python and Node.js SDK calls with literal models and unambiguous imports. Examples include `client = OpenAI()`, `client = AsyncAnthropic()` and `const client = new Anthropic();` after imports. Each file must have one client, one model and one supported call pattern. The tool preserves the call arguments, including tools, token limits and streaming.

The constructor may also explicitly use the provider's own environment key as its sole option on one line. The following examples use the optional usage recorder. The patch keeps that call in place and restores the original constructor when the switch is off.

```js
import OpenAI from "openai";
import { trackUsage } from "reduce-ai-costs";

const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });
trackUsage(client);
```

```python
import os
from anthropic import Anthropic
from reduce_ai_costs import track_usage

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
track_usage(client)
```

Use the direct call shown above immediately after creating the client. Custom wrappers or recorder options require manual review. The recorder skips custom hosts, including Cheaper Inference. Compare costs on a switched worker using provider billing or separate telemetry.

It skips files with suspicious credential patterns, custom routes, shared clients, unclear bindings, unsupported endpoints or features and missing token prices. Static analysis can miss runtime overrides, imports outside the scan and dynamically accessed clients. Check the installed SDK version, deployment environment, regional and retention requirements, and every place the client is used. Keep secrets on the server.

For a skipped call, isolate an eligible request behind its own client manually. Preserve the original client for all other requests. Use a dedicated key from your secret manager with the following settings.

| SDK | Python option | Node.js option | Base URL |
| --- | --- | --- | --- |
| OpenAI | `base_url` | `baseURL` | `https://api.cheaperinference.com/v1` |
| Anthropic | `base_url` | `baseURL` | `https://api.cheaperinference.com` |

Use `api_key` in Python or `apiKey` in Node.js. The Anthropic SDK adds `/v1/messages`. Review any custom headers, routing options, proxies, stored conversations or hosted tools separately.

## Verify and roll back

1. Start with `CHEAPER_INFERENCE_ENABLED` unset. Check the original host, key and requests using a mock transport. Confirm that your environment does not set the flag elsewhere.
2. Provide `CHEAPER_INFERENCE_API_KEY` through your server's secret configuration. Keep the original key scoped to its own provider. An enabled client fails at startup if the new key is missing, blank or identical to the provider key. An Anthropic canary also requires `ANTHROPIC_AUTH_TOKEN` to be unset.
3. Test both branches with mock responses. Check paths, headers, streamed events, tool calls, retries, error handling and rollback. A catalog match cannot establish quality, latency or billed cache hits.
4. With traffic approval, set `CHEAPER_INFERENCE_ENABLED=1` on **one worker** and restart it. The flag affects all patched clients in that process. Compare its bill, errors and latency with the original workers before expanding. The app makes normal billable requests when enabled.
5. To roll back, unset the flag and restart the patched workers. The original provider credentials must remain available. To remove the patch entirely, revert its commit or just its reviewed hunks, preserving other edits.

## Optional draft PR

After reviewing the preview, use the following command **instead of** the local apply command only if authorized to upload the selected changes to GitHub.

```sh
reduce-ai-costs migrate --model gpt-5.4-mini --apply --pr
```

This requires a trusted GitHub.com checkout, Git push access to `origin`, authenticated GitHub CLI (`gh`), a configured Git identity, unchanged tracked files and a clean default branch at its remote tip. PR creation uses the network even with a local catalog. Check the repository destination and its workflow triggers first.

The command builds one commit from the reviewed source changes in a temporary Git index. It pushes a new branch and opens a draft PR. Your current branch and staging area stay in place, with the patch applied locally. It does not merge or deploy. If publication fails, check for a pushed branch or existing PR and inspect the local edits before retrying.
