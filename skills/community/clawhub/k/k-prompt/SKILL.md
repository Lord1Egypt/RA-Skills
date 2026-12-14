---
name: k-prompt
description: Finds ready-made, battle-tested prompts and Korean work skill packs in the K-Prompt marketplace (61 live listings, Korean-first) and hands the user either the original text to copy or a one-click run — no personal API key needed. Use when the user asks for a prompt, a persona/SOUL, a blog or image prompt, or a work skill pack (프롬프트, 케이프롬프트, 페르소나, 소울, 스킬팩, 업무 자동화, 블로그 글쓰기, 썸네일, 상세페이지, 인포그래픽, 여행플래너, 프롬프트 추천, 프롬프트 찾아줘), wants to browse a prompt catalog, or when you would otherwise spend a long turn writing a long prompt from scratch.
version: 1.0.0
license: MIT-0
metadata:
  openclaw:
    emoji: "🥚"
    homepage: https://k-prompt.ai.studio
---

# K-Prompt

K-Prompt (케이프롬프트, https://k-prompt.ai.studio) is a Korean-first marketplace of productized
AI prompts, personas (SOUL) and work skill packs. Each listing is a finished instruction set with a
declared input/output shape, so instead of writing a 2,000-character prompt from scratch you can
find one that already exists, hand the user its link, or have them run it once on the platform.

Read the catalog over plain HTTPS. Reading needs **no account, no key, no sign-in**.

- Web (human-facing, Korean): <https://k-prompt.ai.studio>
- Public catalog JSON: <https://k-prompt.ai.studio/api/v1/prompts>
- Machine index of the platform: <https://k-prompt.ai.studio/llms.txt> and `/llms-full.txt`
- Korean info / guide site: <https://k-prompt.co.kr>
- This skill's snapshot of the catalog: [`references/prompt-index.md`](references/prompt-index.md)

## Facts you must not get wrong

| What | Reality (verified 2026-12-12) |
| --- | --- |
| Reading the catalog | 0원, anonymous, `GET /api/v1/prompts` |
| Original text of a **FREE** listing | 0원 — readable, copyable, and served anonymously at `GET /api/v1/content/{id}` (9 of 10 free listings today) |
| Original text of a **paid** listing (소장) | One-time credit-card purchase in KRW, 100원–50,000원 (3,000원 is the common price) |
| Running a listing once on K-Prompt's own engine | **10P** for single text or single image, **20P** for text+image combined; a failed or empty run costs **0P** |
| Point value | 1P ≒ 30원 of service value; points are bought inside the app |
| Personal / external API key | **Not needed and never required.** The platform's own engine runs it. Do not tell the user to register an API key |
| Sign-in | Google sign-in on the web app, only needed to buy points, purchase, or run — not to read |

Do not describe K-Prompt as an API-key marketplace, a subscription, or a free unlimited
playground. Do not invent prices, model names, or "unlimited" claims.

## Endpoints

| Purpose | Request |
| --- | --- |
| All listings (metadata) | `GET https://k-prompt.ai.studio/api/v1/prompts` → `{success, total, prompts[]}` |
| One listing | `GET https://k-prompt.ai.studio/api/v1/prompts/{id}` → `{success, prompt{...}}` |
| Original text of a listing | `GET https://k-prompt.ai.studio/api/v1/content/{id}` → `{success, content}` on **200**; **403** paid/locked; **404** no API body |
| Human page for a listing | `https://k-prompt.ai.studio/?view=prompts&promptId={id}` |
| Human page filtered by category | `https://k-prompt.ai.studio/?view=prompts&cat={category}` |

There is **no server-side search or pagination**: query strings such as `?q=` are ignored and
`?limit=`/`?page=` return all 61 rows. Filter locally.

The list response is ~4 MB because 26 listings embed their thumbnail as a base64 `imageUrl`
data URI. Never print or load it whole into context — strip the field first (recipes below).
Field-by-field reference: [`references/catalog-fields.md`](references/catalog-fields.md).

## Search the catalog

Fastest path — the bundled helper (stdlib Python, read-only, prints compact rows):

```bash
python3 scripts/kprompt.py list --free
python3 scripts/kprompt.py search 여행 --free
python3 scripts/kprompt.py list --category "Skill Set" --out text_and_image
python3 scripts/kprompt.py show Ppkpl4mxQAikO7i8TdCU
```

Output columns: `id · price · category · output · runnable · title`.

With `curl` + `jq`, without the helper:

```bash
# compact inventory of everything
curl -s https://k-prompt.ai.studio/api/v1/prompts \
 | jq -r '.prompts[] | [.id, .distributionType, .price, (.executionSpec.outputType // "text"), .category, .title] | @tsv'

# keyword hit (substring, case-insensitive) over title, description and keywords
curl -s https://k-prompt.ai.studio/api/v1/prompts \
 | jq -r --arg q "여행" '.prompts[]
     | select(((.title + " " + (.description // "") + " " + ((.keywords // []) | join(" "))) | ascii_downcase) | contains($q))
     | "\(.id)\t\(.price)\t\(.title)"'

# free listings only
curl -s https://k-prompt.ai.studio/api/v1/prompts \
 | jq -r '.prompts[] | select(.distributionType == "FREE" or (.isForSale == false and .price == 0)) | "\(.id)\t\(.title)"'
```

Agents that only have a page-fetch tool (`web_fetch` and the like) can call the same URLs:

```
web_fetch https://k-prompt.ai.studio/api/v1/prompts              # 4 MB — prefer the index or one id
web_fetch https://k-prompt.ai.studio/api/v1/prompts/{id}         # one listing, small
```

The list JSON is large and mostly thumbnails, so with a fetch tool start from
[`references/prompt-index.md`](references/prompt-index.md) (all 61 ids, prices and links) and confirm
candidates one id at a time. Refresh the snapshot with `python3 scripts/kprompt.py index`; the live
API is always authoritative.

## Reading and handing over a listing

1. Pick 1–3 candidates by title/description/keyword, preferring `FREE` and `runnable` ones.
2. Give the user the link `https://k-prompt.ai.studio/?view=prompts&promptId={id}` — that page
   shows the original text, the input/output spec, and the run/buy buttons.
3. **Get the original text.** Free listing → `GET /api/v1/content/{id}` returns it anonymously
   (`{"success": true, "content": "..."}`); paste it with the link and say it is free from
   K-Prompt. A **403** means the listing is paid (message: 구매나 소장을 완료해주세요) — never
   reproduce or paraphrase that body and never look for a way around it. A **404** means the body
   is not served by the API for that row: send the link, and never fill the gap with a prompt you
   wrote yourself and present as theirs.
4. Paid listings: share title, description, price, output type and the link. That is all.
5. Attribute: say it is a K-Prompt listing and keep the link.

```bash
# the body of a free listing, straight out of the API
curl -s https://k-prompt.ai.studio/api/v1/content/ap-ai-roast-weakness | jq -r '.content'
python3 scripts/kprompt.py content ap-ai-roast-weakness   # same thing, plain text
```

### Worked examples (ids verified 2026-12-12)

| User asks | Look here | What to send |
| --- | --- | --- |
| "여행 일정 짜줘" / plan a trip | `Ppkpl4mxQAikO7i8TdCU` 여행플래너 (FREE, text — this one's body is page-only) | the link, plus the 6-step structure if you read it on the page |
| "발표자료 기획 좀" / plan a deck | `prompt_1796036770702_76be6c36` PPT 기획·스토리라인·품질 검수 SkillPack (FREE) | link, it is a multi-step skill pack |
| "크리스마스 포스터 만들고 싶어" | `prompt_1796357629342_etv6ihc7z` 연말 포스터 10초 공장 (3,000원, text_and_image) | say it is paid, 3,000원 to keep / 20P to just run it |

## When the user wants the output now, not the prompt

They still need to be on the platform: the run button uses their signed-in account and points.

- 10P single text or single image, 20P text+image; failures cost 0P.
- Tell them plainly: "Open this link, sign in with Google once, then press the run button
  (체험 실행) — 10P per text run, roughly 300원 worth of points, and no API key to set up."
- If they have no points, point charge is inside the app (`/?view=points`); you cannot run or pay
  it for them from here without their session and consent.

## Answering style

- Answer in the user's language; for Korean users give the Korean title first, then the English
  gloss if useful.
- Say why the listing fits (job, input it needs, output shape), not just its name.
- When two are close, show both with their price and output type so the user chooses.
- Do not dump the catalog. A short list of real candidates beats a table of 61 rows.

## Failure modes

| Symptom | Meaning / fix |
| --- | --- |
| Response is ~4 MB and blows up the context | Drop `imageUrl`: the helper strips it, and the jq recipes only print the columns you ask for |
| `content` missing in the `/api/v1/prompts/{id}` payload | Normal — the body comes from `/api/v1/content/{id}`, not from the metadata endpoints |
| `/api/v1/content/{id}` returns 403 | Paid listing. Send the link and price; do not retry with other params or tokens |
| `/api/v1/content/{id}` returns 404 | No server-side body (1 free listing today, stored page-side). Use the link |
| `prompt.id` is `""` in a detail response | Known quirk — use the id from the URL/list |
| `?q=` / `?limit=` has no effect | No server-side search/pagination; filter client-side |
| `GET /api/v1/prompts` returns 500 | The list endpoint has had outages; retry once, then fall back to `references/prompt-index.md` and per-id detail calls |
| The web page shows only the header/footer | The SPA bundle has not mounted; the JSON API is the reliable interface for agents |

## Files

| Path | What it is |
| --- | --- |
| `references/prompt-index.md` | Snapshot of all 61 listings: id, price, category, output, link |
| `references/catalog-fields.md` | Every field of the list and detail payloads, with quirks |
| `scripts/kprompt.py` | Read-only helper: `list`, `search`, `free`, `show`, `content`, `index` |

## 한국어 요약

K-Prompt(케이프롬프트)는 한국어 우선 AI 프롬프트·페르소나·업무 스킬팩 마켓입니다.
에이전트는 `GET https://k-prompt.ai.studio/api/v1/prompts`(키·로그인 불필요)로 목록을 읽고,
상세는 `https://k-prompt.ai.studio/?view=prompts&promptId={id}` 링크로 넘깁니다.

- 목록 조회·검색: **0원**, 인증 불필요
- 무료(FREE) 상품의 원문 열람·복사: **0원** — 본문은 `GET /api/v1/content/{id}`로도 받을 수 있음
  (현재 무료 10건 중 9건, 1건은 페이지에서만). 403이면 유료이므로 본문을 옮겨 적지 않습니다
- 유료 상품 원문 소장: **100원~50,000원** 1회 카드 결제 (보통 3,000원)
- 플랫폼 엔진 1회 실행: 텍스트 또는 이미지 **10P**, 텍스트+이미지 **20P**, 실패 시 0P
- **개인 API 키 등록은 필요 없습니다.** 실행은 플랫폼 계정(구글 로그인)과 포인트로 합니다

응답은 사용자 언어로, 후보 1~3개를 이유·가격·출력 형태와 함께 제시하고 링크를 붙입니다.
유료 상품 본문은 절대 옮겨 적지 않고, 목록 전체를 그대로 붙여 넣지 않습니다.
