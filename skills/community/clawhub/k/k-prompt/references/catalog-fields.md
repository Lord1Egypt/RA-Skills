# K-Prompt catalog API — field reference

Verified against the live API on **2026-12-12** (61 listings). Re-check before relying on a
detail; the platform changes.

## Three endpoints

```
GET https://k-prompt.ai.studio/api/v1/prompts            -> { success, total, prompts: [ ... ] }
GET https://k-prompt.ai.studio/api/v1/prompts/{id}       -> { success, prompt: { ... } }
GET https://k-prompt.ai.studio/api/v1/content/{id}       -> { success, content } | 403 | 404
```

All three are anonymous (no `Authorization`, no `x-api-key`), CORS-open
(`access-control-allow-origin: *`), and return `application/json`. Reading is free; there is nothing
to register.

### `/api/v1/content/{id}` — the original text

| Status | Body | Meaning |
| --- | --- | --- |
| 200 | `{success: true, content: "..."}` | Public body — every free listing whose text lives on the server. 9 of the 10 free listings today (589–9,625 chars) |
| 403 | `{error: "본문 열람 권한이 없습니다. 먼저 구매나 소장을 완료해주세요."}` | Paid or locked. The platform deliberately does not send paid bodies to the browser before purchase |
| 404 | `{error: "본문 내용을 찾을 수 없습니다."}` | No server-side body for this row — the web client falls back to Firestore, so only the page shows it. Today this is the free listing `Ppkpl4mxQAikO7i8TdCU` (여행플래너) |

Send no credentials. A 403 is a closed door, not a prompt to try tokens or other ids.

Known gaps: no `?q=` search, no `?limit=`/`?page=` paging (they are ignored and all rows come back),
and the detail payload's `prompt.id` is always `""` — use the id from the URL or the list row.

## List row fields

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | Not one format: `prompt_1796830350583_6m1bpnppc`, `Ppkpl4mxQAikO7i8TdCU`, `ap-ai-soul-portrait`, `p8`, `f1`. Always use it verbatim in URLs |
| `title` | string | Korean, up to 69 chars; often carries a `[분야]` prefix |
| `description` | string | Korean marketing copy, up to ~414 chars, may contain newlines |
| `category` | string | **Free-form, not normalized** — `System Prompt`, `Skill Set`, `Harness`, `Lifestyle` and `라이프스타일`, `IT/개발` and `개발`, `Other` and `기타` all coexist. Match loosely |
| `distributionType` | enum | `FREE` · `PROMPT_SALE` · `EXECUTION_ONLY` · `EXECUTION_AND_PROMPT_SALE` |
| `isForSale` | bool | `true` = the original is sold for KRW |
| `price` | number | KRW for the original text; `0` when not for sale. Today: 0, then 30–500원, 3,000원 ×20, 9,900 / 10,000 / 19,900 / 40,000원 |
| `executionPrice` | number | **Legacy and unreliable** — mostly `0` even where the UI charges 10P. Ignore it and use the platform rule (10P single / 20P combo) |
| `allowSingleExecution` | bool | `false` on 3 listings = no single run offered |
| `isExecutionDisabled` | bool | `true` on 3 listings (two 3,000원 packs and the 40,000원 one) |
| `executionSpec` | object? | Present on 29/61. Absent = treat as `text`, 10P |
| `executionSpec.outputType` | enum | `text` (14) · `image` (11) · `text_and_image` (4) |
| `executionSpec.textInput` | enum | `required` on all 29 today |
| `executionSpec.imageInput` | enum | `none` (28) · `optional` (1) |
| `executionSpec.useSeed` | bool | image reproducibility flag |
| `executionSpec.imageOutputMode` | enum | `image_only` · `image_with_caption` · `image_with_in_image_text` |
| `keywords` | string[] | Korean tags; useful for search. Sometimes empty |
| `authorName` / `authorRole` | string | `갈리자` appears as both `ADMIN` and `USER` |
| `sellerType` | enum | `official` · `normal` |
| `braincellTier` | enum | `master` · `cell` |
| `createdAt` / `updatedAt` | ISO 8601 | Some legacy rows carry old dates |
| `likes`, `views`, `downloads`, `rating`, `reviewCount` | number | Mostly 0 today; do not present as social proof |
| `prerequisites` | object? | 30/61: `requiresPaidApiKey`, `requiresSubscription`, `requiredModelOrService`, `estimatedExternalCost`, `requiredMcpOrTools`, `environmentNotice` — all empty/false today |
| `requiresOwnApiKey` | bool | **`false` on all 61** — the platform engine runs it |
| `isSkillSetType` | bool | 15/61 are multi-step skill packs |
| `isBlackbox` | bool | 1 listing; body never exposed |
| `exposeApi` | bool | `true` everywhere |
| `kUnit` | object? | 32/61. `{mode: creative|strict, rules:{model,license}, availability:{hasJob,hasInputs,...}}`; a few older rows use `{job,in,out,rules,steps,demo,done,fail,usage}` |
| `imageUrl` | string? | 28/61. **26 are base64 `data:` URIs** — together ~4.15 MB of the 4.26 MB response. Strip it before putting anything in context |

## Detail response additions

| Field | Notes |
| --- | --- |
| `content` | **Usually absent from the metadata endpoints.** Fetch the body from `/api/v1/content/{id}` instead; the one listing that does include it here is an outlier, not a rule |
| `id` | Always `""` — a response bug. Keep the id you asked with |

## What the numbers mean in money

- Execution is charged in platform points: **10P** single text or single image, **20P** text+image
  (both must succeed; failure or an empty response = 0P).
- 1P ≒ 30원 of service value (points are charged with VAT and fee on top when bought in the app).
- Buying the original of a paid listing is a separate one-time KRW card payment, 100–50,000원,
  and is not bought with points.

## Categories seen today (raw values, 61 rows)

`System Prompt` 25 · `Skill Set` 14 · `Lifestyle` 5 · `Harness` 2 · `Other` 2 ·
`라이프스타일` 2 · `IT/개발`, `개발`, `마케팅/크리에이터`, `영업/마케팅`, `사무/행정`, `회계/세무`,
`서비스업`, `소매업`, `음식점`, `아트 & 디자인`, `기타` 1 each.

A category-filtered human page is `https://k-prompt.ai.studio/?view=prompts&cat={category}`
(URL-encode spaces, e.g. `cat=Skill%20Set`).
