# Pricing

Prices come from the tokenra.io live API. **Never quote numbers from memory**: run the `price` command before every production card and use its output.

## Look up the live price (free, no key needed)

```text
python scripts/seedance26.py price --resolution 720p --ratio 16:9 --duration 5
```

`price` reads `https://tokenra.io/api/pricing` and `https://tokenra.io/api/status` and prints:

1. The three unit prices for the model `doubao-seedance-2-6-261215` in the current group (per 1M tokens, USD plus a CNY conversion):
   - one line each for `720p`, `1080p`, `4k`;
2. The estimate for this job: the estimated tokens and cost for the chosen resolution, aspect ratio, and duration;
3. The amount pre-charged at submission by resolution (does not vary with duration);
4. How the charge is settled after completion: on the tokens returned by the upstream, refunding any excess and charging any shortfall.

`--duration auto` is estimated at the 30-second cap. With `--ratio adaptive` the pixel count depends on the media, so the script gives no usage estimate — only the unit prices and the pre-charge.

The values accepted by `--resolution`, `--ratio`, and `--duration` match the video routes (see [Parameters and limits](parameters.md)). The price lookup covers the current group shown by `price`; if the account's group has a different ratio, trust the command output (it reads the group from the model's `enable_groups`).

## How the price is calculated

The gateway's billing rules (the script applies the same formula):

```text
unit price (USD / 1M tokens) = model_ratio × group ratio × (tier price ÷ 720p price) × (1,000,000 ÷ quota_per_unit)
pre-charge at submit (USD)   = model_ratio ÷ 2 × group ratio × (tier price ÷ 720p price)
```

Where:

- `model_ratio`, `video_resolution_prices` (the tier prices for `720p` / `1080p` / `4k`), and `enable_groups` come from the model entry in the live pricing table;
- `group ratio` comes from `group_ratio` at the top of the pricing table (the `default` group is 1);
- `quota_per_unit` and `usd_exchange_rate` come from the status endpoint (`usd_exchange_rate` is only used to show the CNY conversion).

**The pre-charge is a one-time charge by resolution and does not vary with duration** — this differs from the "pre-charge by the second" described in some upstream documentation; the measured TokenRa behavior is authoritative. At completion the charge is settled on actual tokens, refunding any excess or charging any shortfall; a failed task's pre-charge is refunded.

## How tokens are estimated

For the 16:9 aspect ratio, the measured tokens relate to the output pixel count and duration as follows:

```text
tokens ≈ round(width × height ÷ 1024 × (24 × seconds + 1))
```

Pixel counts: 720p = 1280×720, 1080p = 1920×1080, 4k = 3840×2160.

| Spec (16:9) | Measured tokens for 4 seconds | Settled cost for 4 seconds (USD) | Pre-charge at submit (USD) |
|---|---|---|---|
| 720p | 87,300 | $1.33 | $3.80 |
| 1080p | 196,425 | $3.27 | $4.16 |
| 4k | 785,700 | $5.31 | $1.69 |

> The settled cost and pre-charge in this table are examples calculated in December 2026 with the formula above and the live prices at that time (720p $15.21 / 1M, 1080p $16.64 / 1M, 4k $6.76 / 1M), only to show the order of magnitude. **When preparing a production card, always use the live output of the `price` command.**

Other aspect ratios (`21:9`, `9:16`, etc.) are converted by the script from the short side to a pixel area and use the same formula; they are only estimates — actual usage varies with content and aspect ratio, and the bill is authoritative. `adaptive` (first frame, first and last frame, editing, extension) cannot be estimated in advance; quote only the unit prices and the pre-charge.

The longer the duration and the higher the resolution, the more tokens. For example, 720p 16:9 at 5 seconds is about 108,900 tokens and at 30 seconds about 648,900 tokens (calculated from the formula).

## How to write the cost on the production card

1. Run `price` first (add `--ratio` for a different aspect ratio, change `--resolution` for a different resolution, change `--duration` for a different duration);
2. Put the three unit prices, the estimated usage, and the estimated cost (USD, optionally with CNY) from the command output on the production card;
3. State that submission pre-charges $X by resolution (does not vary with duration) and that the final charge is settled on actual tokens, refunding any excess or charging any shortfall;
4. When the user finds it expensive, offer the options: shorten the duration, drop to 720p, switch 4k to 1080p — each changes the price, so rerun `price` and show a new card.

## Other billing facts

- **Count**: one paid call generates one video; several videos mean several calls, and each card lists the whole job.
- **Actual usage**: after completion the script prints `Actual usage: N tokens` (from the upstream `usage.completion_tokens`); use it when delivering.
- **Failures**: failed tasks are not billed and the pre-charge is refunded; the script does not retry automatically.
- **Changes**: changing the prompt, media, order, duration, resolution, aspect ratio, or audio is a new paid call and needs a new production card.
- **Balance**: when the user asks about balance or charge details, point them to the console at https://tokenra.io/dashboard/overview (the **Wallet** page), signing in at https://tokenra.io/zh/ first; the script does not look up balances.
