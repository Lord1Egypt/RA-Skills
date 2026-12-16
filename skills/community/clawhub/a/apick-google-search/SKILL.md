---
name: apick-google-search
description: "구글 웹·이미지·뉴스·쇼핑·지도 검색, 순위 확인, 이미지 역검색. Use when the user asks for: 구글검색, 검색순위, 이미지검색, 구글뉴스, 구글지도. (APICK MCP: Google web, image, news, shopping and maps search, rank checks and reverse image search)"
---

# APICK Google Search

구글 웹·이미지·뉴스·쇼핑·지도 검색, 순위 확인, 이미지 역검색.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-google-search https://apick.app/mcp/google-search \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `google_search`, `google_image_search`, `google_news_search`, `google_shopping_search`, `google_maps_search`, `google_rank_check` 외 1개.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `google_search` — 구글 키워드 검색
- `google_image_search` — 구글 이미지 검색(키워드로 검색)
- `google_news_search` — 구글 뉴스 검색
- `google_shopping_search` — 구글 쇼핑 검색
- `google_maps_search` — 구글 지도 장소 검색
- `google_rank_check` — 구글 검색 순위 확인
- `google_lens_search` — 구글 렌즈 검색(이미지로 검색)

## 입력과 호출 예시

### `google_search` — 구글 키워드 검색

Google keyword search: return web search results (link, title, snippet) for a keyword. 특정 키워드의 구글 검색 결과(링크·제목·요약)를 조회합니다. page 로 결과 페이지를 넘겨 가며 조회할 수 있습니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 검색할 키워드 |
| `page` | string | 선택 | 검색 결과 조회 페이지 (기본값 1) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>"}'
```

### `google_image_search` — 구글 이미지 검색(키워드로 검색)

Google image search by keyword: return image results (image URL, source link, title). 특정 키워드의 구글 이미지 검색 결과(이미지 URL·게시 페이지 링크·제목)를 조회합니다. page 로 결과 페이지를 넘겨 가며 조회할 수 있습니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 검색할 키워드 |
| `page` | string | 선택 | 검색 결과 조회 페이지 1~5 (기본값 1, 페이지당 20건) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_image_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>"}'
```

### `google_news_search` — 구글 뉴스 검색

Google News search: return news results (title, publisher, published time, link) for a keyword. 키워드의 구글 뉴스 검색 결과(제목·언론사·게시 시각·링크)를 조회합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 검색어 (1~200자) |
| `page` | string | 선택 | 결과 페이지 1~10 (기본값 1) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_news_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>"}'
```

### `google_shopping_search` — 구글 쇼핑 검색

Google Shopping search: return product results (title, price, shop, rating, link) for a keyword. 키워드의 구글 쇼핑 검색 결과(상품명·가격·판매처·평점·링크)를 조회합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 검색어 (1~200자) |
| `page` | string | 선택 | 결과 페이지 1~10 (기본값 1) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_shopping_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>"}'
```

### `google_maps_search` — 구글 지도 장소 검색

Google Maps place search: return up to 20 places (name, address, phone, rating, reviews, hours, coordinates) for a keyword. 키워드의 구글 지도 장소(상호·주소·전화·평점·리뷰 수·영업시간·좌표)를 최대 20곳 조회합니다. 지도 페이지 렌더링 때문에 보통 15~25초, 최대 25초 안에 응답합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 장소 검색어 (예: 강남역 카페, 1~200자) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_maps_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>"}'
```

### `google_rank_check` — 구글 검색 순위 확인

Google rank check: find where a domain ranks (1-100) in Google results for a keyword. 키워드로 구글을 검색했을 때 지정한 도메인이 1~100위 중 몇 위에 노출되는지 확인합니다. 순위를 정하는 데 필요한 구간을 모두 확인하지 못하면 결과 없이 실패로 끝나며 과금되지 않습니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 필수 | 검색어 (1~200자) |
| `domain` | string | 필수 | 순위를 확인할 도메인 (예: apick.app). 하위 도메인도 함께 찾습니다 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_rank_check \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"<keyword>","domain":"<domain>"}'
```

### `google_lens_search` — 구글 렌즈 검색(이미지로 검색)

Reverse image search: upload an image and get visually matching web pages and labels. 이미지 파일을 업로드해 해당 이미지와 관련된 웹 페이지(링크·이미지·텍스트)와 라벨을 조회합니다. 이미지 형식 파일만 허용됩니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `image_url` | file | 필수 | 파일(multipart/form-data) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/google_lens_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -F "image_url=@./file"
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
