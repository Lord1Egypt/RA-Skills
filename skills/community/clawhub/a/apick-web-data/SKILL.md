---
name: apick-web-data
description: "한국형 Firecrawl·Jina 대체. 페이지를 Markdown·JSON 으로 정리하고, 사이트맵·여러 URL 일괄 처리·변경 감지·가격 추적을 제공합니다. Use when the user asks for: Firecrawl, Jina, sitemap, Markdown, 변경감지, 사이트맵. (APICK MCP: Firecrawl and Jina compatible page collection: markdown, site maps, batch jobs and change detection)"
---

# APICK Web Data

한국형 Firecrawl·Jina 대체. 페이지를 Markdown·JSON 으로 정리하고, 사이트맵·여러 URL 일괄 처리·변경 감지·가격 추적을 제공합니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-web-data https://apick.app/mcp/web-data \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `web_scrape`, `web_reader`, `web_map`, `web_links`, `web_metadata`, `web_sitemap` 외 21개.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `web_scrape` — 웹페이지 본문 추출(Markdown·JSON)
- `web_reader` — URL 리더(Jina 호환)
- `web_map` — 사이트 URL 지도
- `web_links` — 페이지 링크 추출
- `web_metadata` — 페이지 메타데이터
- `web_sitemap` — 사이트맵 URL 목록
- `web_parse_pdf` — PDF 텍스트 추출
- `web_diff` — 페이지 변경 감지
- `web_extract` — 구조화 데이터 추출
- `web_site_search` — 사이트 내 검색
- `web_search` — 한국형 웹 검색
- `web_crawl` — 사이트 전체 페이지 탐색
- `web_batch_scrape` — 여러 URL 한 번에
- `web_llmstxt` — llms.txt 생성
- `web_research` — 딥 리서치(근거 링크 포함 종합 답변)
- `price_watch` — 가격 변동 감지
- `naver_rank` — 네이버 검색 순위
- `job_postings` — 채용공고 검색
- `hiring_signal` — 채용 증가 신호
- `subsidy_program` — 정부 지원사업 공고
- `company_news` — 기업 뉴스 조회
- `used_car_price` — 중고차 시세
- `car_market_trend` — 차종별 시세 추이
- `apt_school` — 학교 기본정보·위치 조회
- `commercial_zone` — 상권 업종 분석
- `auction_insight` — 경매 수익성 분석
- `realestate_news` — 지역 부동산 뉴스

## 입력과 호출 예시

### `web_scrape` — 웹페이지 본문 추출(Markdown·JSON)

한 URL의 본문을 메뉴·광고를 걷어 내고 Markdown·텍스트·링크·메타데이터로 돌려줍니다. 자바스크립트로 그리는 화면은 브라우저로 렌더링합니다. 웹페이지, Markdown, 본문 추출, AI 학습, 웹 데이터 API.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 가져올 페이지 주소(http/https). |
| `formats` | array | 선택 | markdown·text·html·links·metadata·json_ld·tables·images·json·screenshot·chunks·summary·change_tracking·branding 중 선택(기본 markdown). |
| `only_main_content` | boolean | 선택 | false 면 메뉴·광고를 걷어 내지 않고 본문 전체를 돌려줍니다(기본 true). |
| `max_chars` | integer | 선택 | 본문 최대 글자 수(기본 40,000). |
| `max_age_ms` | integer | 선택 | 캐시 허용 시간(ms). 0 이면 항상 새로 가져옵니다. |
| `javascript` | boolean | 선택 | true 면 브라우저로 렌더링합니다. |
| `mobile` | boolean | 선택 | true 면 모바일 화면 크기로 렌더링합니다. |
| `wait_ms` | integer | 선택 | 브라우저 렌더링 뒤 기다릴 시간(ms). |
| `wait_for` | string | 선택 | 기다릴 CSS 선택자. |
| `actions` | array | 선택 | wait·click·write·press·scroll 동작 배열. 예: [{"type":"click","selector":"#more"}]. |
| `remove_base64_images` | boolean | 선택 | true 면 본문의 data: 이미지를 뺍니다. |
| `json_options` | object | 선택 | JSON 추출 스키마·프롬프트({ schema, prompt }). |
| `store_in_cache` | boolean | 선택 | false 면 캐시에 저장하지 않습니다. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_scrape \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_reader` — URL 리더(Jina 호환)

URL 하나를 본문 Markdown으로 바꿔 돌려줍니다. r.jina.ai 처럼 주소 앞에 붙여 쓰는 방식과 같은 결과를 JSON으로 제공합니다. Reader, Markdown, LLM, Jina 대체.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 가져올 페이지 주소(http/https). |
| `format` | string | 선택 | markdown(기본)·text·html. |
| `only_main_content` | boolean | 선택 | false 면 메뉴·광고를 걷어 내지 않고 본문 전체를 돌려줍니다(기본 true). |
| `max_chars` | integer | 선택 | 본문 최대 글자 수(기본 200,000). |
| `max_age_ms` | integer | 선택 | 캐시 허용 시간(ms). 0 이면 항상 새로 가져옵니다. |
| `timeout_ms` | integer | 선택 | 요청 제한 시간(3000~60000ms, 기본 15000). |
| `javascript` | boolean | 선택 | true 면 브라우저로 렌더링합니다. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_reader \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_map` — 사이트 URL 지도

robots.txt·sitemap을 따라 사이트의 URL 목록을 모읍니다. sitemap이 없으면 첫 화면 링크로 대체합니다. sitemap, URL 목록, 탐색 준비, 웹 데이터 API.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 사이트 첫 화면 주소. |
| `limit` | integer | 선택 | 돌려받을 URL 수(1~5000, 기본 500). |
| `search` | string | 선택 | URL 에 포함될 문자열 필터. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_map \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_links` — 페이지 링크 추출

한 페이지의 링크를 절대 주소·표시 글자와 함께 돌려줍니다. 같은 사이트만 고를 수 있습니다. 링크 추출, 내부 링크, 사이트 분석.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 가져올 페이지 주소(http/https). |
| `max_links` | integer | 선택 | 링크 수 상한(1~2000, 기본 500). |
| `same_origin` | boolean | 선택 | true 면 같은 사이트 링크만 돌려줍니다(기본 true). |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_links \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_metadata` — 페이지 메타데이터

제목·설명·OG·Twitter·canonical·JSON-LD·언어·응답 상태를 한 번에 돌려줍니다. 메타데이터, OG, JSON-LD, SEO.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 가져올 페이지 주소(http/https). |
| `max_age_ms` | integer | 선택 | 캐시 허용 시간(ms). 0 이면 항상 새로 가져옵니다. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_metadata \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_sitemap` — 사이트맵 URL 목록

robots.txt 의 Sitemap 지시와 sitemap index 를 따라 URL 만 빠르게 모읍니다. sitemap, 색인, URL.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 사이트 첫 화면 주소. |
| `limit` | integer | 선택 | 돌려받을 URL 수(1~5000, 기본 500). |
| `search` | string | 선택 | URL 에 포함될 문자열 필터. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_sitemap \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_parse_pdf` — PDF 텍스트 추출

PDF URL의 글자를 뽑아 텍스트·Markdown으로 돌려줍니다. 이미지 스캔 PDF는 OCR 없이 처리하지 않습니다. PDF, 텍스트 추출, 문서.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 가져올 페이지 주소(http/https). |
| `max_age_ms` | integer | 선택 | 캐시 허용 시간(ms). 0 이면 항상 새로 가져옵니다. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_parse_pdf \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

### `web_diff` — 페이지 변경 감지

이전 스냅샷 텍스트와 현재 URL(또는 현재 텍스트)을 비교해 바뀐 줄을 돌려줍니다. 변경 감지, diff, 모니터링, 웹 데이터 API.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `url` | string | 필수 | 현재 페이지 주소. |
| `previous_text` | string | 선택 | 이전 스냅샷 텍스트(없으면 previous_url 사용). |
| `current_text` | string | 선택 | 현재 텍스트를 직접 넘길 때(없으면 url 을 가져옵니다). |
| `previous_url` | string | 선택 | 이전 스냅샷 페이지 주소. |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_diff \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"url":"<url>"}'
```

나머지 도구의 입력은 `tools/list` 와 연동 가이드를 참고하세요.

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
