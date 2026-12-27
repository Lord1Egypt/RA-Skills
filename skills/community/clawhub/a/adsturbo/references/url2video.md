# URL to Video

Script: `scripts/url2video.py`

Paste a product page link and get a 15-second short-video ad. Defaults to 9:16, 720p.

## create — Make the Ad (Async)

```bash
# A product page link: the easiest way
python3 scripts/url2video.py create --product-url https://shop.example.com/products/linen-sheet-set

# With a spoken voiceover: set ugc and the voiceover language
python3 scripts/url2video.py create --product-url https://shop.example.com/products/linen-sheet-set \
  --ad-type ugc --language English

# If the page cannot be read, use product data. The script requires --ad-type with product data.
python3 scripts/url2video.py create --title "Rose Quartz Face Roller Set" \
  --description "Cooling rose quartz roller and gua sha for a morning de-puff routine." \
  --price 24.99 --images https://shop.example.com/images/roller-set.jpg \
  --ad-type ugc --language English
```

Pass **either** `--product-url` **or** product data (`--title` / `--description` / `--price` / `--images` / `--brand`).

| Flag | Notes |
|---|---|
| `--ad-type` | Choose `ugc` for a creator speaking in the language set by `--language`. With `product_showcase`, the default is music only, without voiceover. The script requires this option with product data. With `--product-url`, you can omit it and let the system pick a style, which may have no voiceover. |
| `--language` | Voiceover language, e.g. `English`. When omitted it is inferred from the input, falling back to English. Only styles with a voiceover speak it |
| `--aspect-ratio` | `9:16` (default) / `1:1` / `16:9` |
| `--resolution` | `720p` (default) / `1080p` |
| `--idempotency-key` | 1–64 letters, digits, `_` or `-`; a UUID works well. Reuse the same value when retrying |

The duration is fixed at 15 seconds; there is nothing to set.

## Credits

- 720p: about 270 credits
- 1080p: about 675 credits

This step charges credits. **Tell the user the estimated credits and get a go-ahead before submitting.** `estimated_credits` in the response is the estimate for this run.

## Idempotency and Error Codes

Retrying with `--idempotency-key` is safe:

| Situation | Result |
|---|---|
| Same key, same content | Returns the first task as is; no duplicate task, no second charge |
| Same key, different content | `ret=60822` |
| First attempt failed and credits were refunded | `ret=60823`; retry with a new key |
| A request with the same key is still being processed | `ret=429`; retry shortly |
| Script receives product data without `--ad-type` | The script stops locally without sending a request. Specify `ugc` or `product_showcase` before submitting. |
| Direct API call with `product` | We recommend including `ad_type` to specify the video style. If omitted, the system checks whether the video requirements are clear. The request can still create a task and use credits. |
| API preflight returns `ret=60819` with `video_requirement` in `missing_fields` | No task was created and no credits were charged. Set `ad_type` to `ugc` or `product_showcase` and check for other missing fields. |

If the network times out or the script stops waiting, resume with `query --workspace-id <id>`. **Do not resubmit.**

## query — Keep Waiting on an Existing Task

```bash
python3 scripts/url2video.py query --workspace-id ws_xxx
```

---

# 商品链接出广告 / URL to Video

脚本：`scripts/url2video.py`

贴一个商品页链接，出一条 15 秒的短视频广告。默认 9:16、720p。

## create — 出广告（异步）

```bash
# 商品页链接，最省事
python3 scripts/url2video.py create --product-url https://shop.example.com/products/linen-sheet-set

# 要真人口播：指定 ugc，并给口播语言
python3 scripts/url2video.py create --product-url https://shop.example.com/products/linen-sheet-set \
  --ad-type ugc --language English

# 商品页无法读取时，改用商品数据。脚本要求同时指定 --ad-type。
python3 scripts/url2video.py create --title "Rose Quartz Face Roller Set" \
  --description "Cooling rose quartz roller and gua sha for a morning de-puff routine." \
  --price 24.99 --images https://shop.example.com/images/roller-set.jpg \
  --ad-type ugc --language English
```

`--product-url` 和商品数据（`--title` / `--description` / `--price` / `--images` / `--brand`）**二选一**。

| 参数 | 说明 |
|---|---|
| `--ad-type` | `ugc` 为真人口播，语言由 `--language` 指定。`product_showcase` 默认只有配乐，无口播。传商品数据时，脚本要求指定此参数。传 `--product-url` 时可省略，系统会自动选型，可能没有口播。 |
| `--language` | 口播语言，如 `English`。不传时按输入识别，识别不到用 English。只有带口播的类型才会念出来 |
| `--aspect-ratio` | `9:16`（默认）/ `1:1` / `16:9` |
| `--resolution` | `720p`（默认）/ `1080p` |
| `--idempotency-key` | 1–64 位字母、数字、`_`、`-`，建议用 UUID。重试时带同一个值 |

时长固定 15 秒，不用传。

## 积分

- 720p：预计 270 积分
- 1080p：预计 675 积分

这一步会扣积分。**提交前把预计积分告诉用户，确认后再提交。**返回里的 `estimated_credits` 是本次预计消耗。

## 幂等和错误码

带 `--idempotency-key` 后重试是安全的：

| 情况 | 返回 |
|---|---|
| 同键、同内容 | 原样返回第一次的任务，不重复建单、不重复扣积分 |
| 同键、内容不同 | `ret=60822` |
| 第一次建单失败，积分已退 | `ret=60823`，换一个新键重试 |
| 同键的请求还在处理 | `ret=429`，稍后重试 |
| 脚本传商品数据时漏填 `--ad-type` | 脚本在本地停止，未发送请求。补填 `ugc` 或 `product_showcase` 后再提交。 |
| 直接调用 API 传 `product` | 建议同时传 `ad_type`，以满足视频需求。省略时由系统判断，若需求完整，仍可能建任务并扣积分。 |
| API 预检返回 `ret=60819` 且 `missing_fields` 含 `video_requirement` | 本次预检未通过，未建任务、未扣积分。可补传 `ad_type`（`ugc` 或 `product_showcase`），并检查其他缺项。 |

网络超时、脚本等不到结果时，用 `query --workspace-id <id>` 接着等，**不要重新提交**。

## query — 接着等已有任务

```bash
python3 scripts/url2video.py query --workspace-id ws_xxx
```
