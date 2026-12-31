---
name: llm-model-router
description: "Выбирает модель и резерв по лимитам, цене и качеству, когда годовая подписка исчерпана: считает запас лимита, строит цепочку резервов, пишет лог решения. Реальных вызовов моделей не делает — только план и dry-run. Use when you need to know which provider to switch to on a limit, how to build a fallback chain and what to trade away. Keywords: model router, fallback, rate limit, provider routing."
license: MIT
---

# Model Router — model choice and fallback routing

The skill answers "where do we send this task now" when one channel is unavailable: a subscription
hit its limit, rpm fired, a provider is paused. It never calls a model — it produces a plan and a
decision log.

## When to apply

- An annual subscription has hit its limit and the work must continue.
- You need a fallback chain: primary → paid API → cheap reserve.
- You are deciding what to trade: quality, money or speed.
- You want to sanity-check a provider config before a production run.

Not for comparing the answer quality of several models on a live sample — that is a benchmark,
not routing.

## Options

```bash
python3 skills/llm-model-router/scripts/model_router.py --config providers.json --task "compress prompt" [--task-type text] [--weights quality=0.6,cost=0.3,headroom=0.1] [--json]
python3 skills/llm-model-router/scripts/model_router.py --demo
```

Exit codes: `0` — a primary provider exists, `2` — bad arguments or broken config,
`3` — no provider is available (all limits exhausted or status is not `active`).

## How it works

1. Read the providers and compute the **limit headroom**: `(daily_limit - used_today) / daily_limit`.
2. Drop unavailable ones: status is not `active`, daily limit exhausted, rpm fired.
3. Compute **score** = `quality × 0.6` + `1/(1+cost) × 0.3` + `headroom × 0.1`; weights are overridable.
4. If the task type is not listed in the provider's `tasks`, subtract 0.25.
5. Sort: available first, then by score. The first is primary, the rest are the fallback chain.
6. Emit the plan: `primary`, `fallback_chain`, `exhausted`, candidate table. Mode is always `dry-run`.

## Rules and why

- **Subscriptions are checked first**: a zero-cost provider with an exhausted daily limit drops out
  of the chain even if its quality is the highest.
- **Always build a fallback**: one provider is a single point of failure. Keep at least two in a chain.
- **Quality and price are different axes**: the score mixes them with explicit weights so a human
  makes the call, not a hidden formula.
- **Task type beats price**: a provider without the needed task type gets a penalty, not a silent drop.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations

- Limits and counters come from the config: the script never queries provider APIs and does not know
  real quotas.
- The model inside a provider is not selected — only the provider.
- The scoring is linear; a richer policy needs custom weights.

## Common mistakes

- Forgetting `used_today`: the provider looks unexhausted. Defaults count as zero.
- `status` omitted — treated as `active`.
- Forgetting `daily_limit`: headroom is 1.0 and the limit is not checked.
