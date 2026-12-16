---
name: apick-business-search
description: "업종·지역·반경·규모·재무·연락처 조건으로 사업자를 찾고, 영업 리드·기업 분석·상권 분석 패키지와 통계를 받습니다. Use when the user asks for: 사업자검색, 기업검색, 영업리드, 신설법인, 상권분석, B2B. (APICK MCP: Search Korean businesses by industry, region, radius, size, finance and contact channels)"
---

# APICK Business Search

업종·지역·반경·규모·재무·연락처 조건으로 사업자를 찾고, 영업 리드·기업 분석·상권 분석 패키지와 통계를 받습니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-business-search https://apick.app/mcp/business-search \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `biz_search`, `biz_search_pro`, `biz_search_marketing`, `biz_search_mobile`, `biz_search_email`, `biz_search_seller` 외 21개.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `biz_search` — 사업자 통합 검색
- `biz_search_pro` — 사업자 통합 검색 Pro
- `biz_search_marketing` — 마케팅 채널 사업자 검색
- `biz_search_mobile` — 휴대폰 번호 보유 사업자 검색
- `biz_search_email` — 이메일 보유 사업자 검색
- `biz_search_seller` — 온라인 셀러·쇼핑몰 사업자 검색
- `biz_search_fresh` — 신설 사업자·법인 검색
- `biz_search_closed` — 휴·폐업 변동 사업자 검색
- `biz_search_food` — 외식·요식업 사업자 검색
- `biz_search_cafe` — 카페·디저트 사업자 검색
- `biz_search_medical` — 병원·약국·의료기관 검색
- `biz_search_beauty` — 뷰티·미용·헬스 사업자 검색
- `biz_search_academy` — 교육·학원·교습소 검색
- `biz_search_factory` — 전국 등록공장·제조업 검색
- `biz_search_it` — IT·소프트웨어·스타트업 검색
- `biz_search_construction` — 건설·건축·인테리어 사업자 검색
- `biz_search_realty` — 부동산·공인중개사 검색
- `biz_search_region` — 지역별 사업자 검색
- `biz_search_nearby` — 위치 반경 기반 사업자 검색
- `biz_search_scale` — 근로자수·기업 규모별 검색
- `biz_search_finance` — 기업 재무·상장사 검색
- `biz_search_venture` — 벤처기업·투자유치 기업 검색
- `biz_search_procurement` — 공공 입찰 참여 기업 검색
- `biz_search_stats` — 사업자 통계·시장 분석
- `biz_package_lead` — B2B 영업 리드 패키지
- `biz_package_company` — 기업 종합 분석 패키지
- `biz_package_region` — 상권·지역 분석 패키지

## 입력과 호출 예시

### `biz_search` — 사업자 통합 검색

Search Korean businesses by name, CEO, address, industry, phone, email, status, founding date, size and contact type. 사업자명·대표자명·주소·업종·전화·이메일·사업자상태·개업일·종업원 규모·연락처 종류 조건으로 사업자를 검색합니다. 조건을 하나 이상 보내야 하며 여러 조건은 AND 로 묶입니다. 한 페이지 10건, 최대 1000페이지. 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 회사명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호), 일부만 입력해도 됨 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `email` | string | 선택 | 이메일 |
| `phone` | string | 선택 | 전화번호 (예: 02-1234-5678) |
| `address` | string | 선택 | 주소 (예: 서울특별시 강남구 테헤란로) |
| `industry` | string | 선택 | 업종 (예: 커피숍) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `biz_type` | string | 선택 | 법인(corp)·개인사업자(individual) |
| `status` | string | 선택 | 사업자상태 |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `founded_from` | string | 선택 | 개업일 시작 (2015, 2015-03, 2015-03-01 형식) |
| `founded_to` | string | 선택 | 개업일 끝 (2020, 2020-06, 2020-06-30 형식) |
| `employees` | string | 선택 | 종업원 수 구간 |
| `contact` | string | 선택 | 보유 연락처 종류 |
| `has_homepage` | string | 선택 | 홈페이지 보유(1)·미보유(0) |
| `has_email` | string | 선택 | 이메일 보유(1)·미보유(0) |
| `has_phone` | string | 선택 | 전화번호 보유(1)·미보유(0) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_pro` — 사업자 통합 검색 Pro

All-in-one Korean business search combining every filter (industry, region, size, finance, founding date, marketing channel) with up to 100 results per page. 업종·지역·근로자수·재무·개업일·마케팅 채널 조건을 자유롭게 조합하고 페이지당 최대 100건까지 받는 올인원 사업자 검색입니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |
| `near` | string | 선택 | 반경 검색 중심 좌표 "위도,경도" (예: 37.5665,126.9780) |
| `radius` | number | 선택 | 반경 km (기본 5, 최대 50) |
| `fresh` | string | 선택 | 신규 창업 기간 |
| `founded_from` | string | 선택 | 개업일 시작 (2015, 2015-03, 2015-03-01 형식) |
| `founded_to` | string | 선택 | 개업일 끝 (2020, 2020-06, 2020-06-30 형식) |
| `biz_type` | string | 선택 | 법인(corp)·개인사업자(individual) |
| `contact` | string | 선택 | 보유 연락처 종류 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_pro \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_marketing` — 마케팅 채널 사업자 검색

Search Korean businesses that have at least one marketing contact channel (mobile, email, landline or website). 휴대폰·이메일·유선전화·홈페이지 중 하나 이상의 영업 접점을 가진 사업자만 검색합니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |
| `contact` | string | 선택 | 보유 연락처 종류 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_marketing \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_mobile` — 휴대폰 번호 보유 사업자 검색

Search Korean businesses whose owner or contact person has a mobile (010) number. 대표자·담당자 010 휴대폰 번호를 보유한 사업자를 검색합니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_mobile \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_email` — 이메일 보유 사업자 검색

Search Korean businesses with a verified business email address. 수신 검증된 비즈니스 이메일을 보유한 사업자를 검색합니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_email \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_seller` — 온라인 셀러·쇼핑몰 사업자 검색

Search Korean online sellers and e-commerce (mail-order) businesses. 온라인 마켓 입점 셀러와 통신판매업 신고 사업자를 검색합니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_seller \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_fresh` — 신설 사업자·법인 검색

Search newly founded Korean businesses and corporations (today, 7, 30, 90 days or 1 year). 최근 1일·7일·30일·90일·1년 안에 새로 창업·설립된 사업자와 법인을 검색합니다. fresh 로 기간을 고릅니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |
| `fresh` | string | 선택 | 신규 창업 기간 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_fresh \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

### `biz_search_closed` — 휴·폐업 변동 사업자 검색

Search Korean businesses that recently changed to suspended or closed status. 최근 휴업·폐업으로 상태가 바뀐 사업자를 검색합니다. 거래처 관리와 위험 조기 감지에 씁니다. 조건을 하나 이상 보내야 하며, 여러 조건은 모두 만족하는 사업자만 찾습니다(AND). 결과는 page·per_page·total·total_pages·items[] 로 오고, 상세 정보는 items[].biz_no 로 biz_detail 을 호출합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `keyword` | string | 선택 | 상호명·대표자명·주소·업종 통합 키워드 (예: 강남구 커피) |
| `company_name` | string | 선택 | 회사명(상호) 일부 또는 전체 |
| `ceo_name` | string | 선택 | 대표자명 |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 가능) |
| `corp_no` | string | 선택 | 법인등록번호 13자리(하이픈 가능) |
| `sido` | string | 선택 | 시·도 (예: 서울특별시, 경기도) |
| `sigungu` | string | 선택 | 시·군·구 (예: 강남구) |
| `industry` | string | 선택 | 업종명 또는 업종 분류명 (예: 소프트웨어, 요식업) |
| `employees` | string | 선택 | 근로자수 구간 |
| `status` | string | 선택 | 사업자상태 (active 영업·closed 폐업·suspended 휴업) |
| `exclude_status` | string | 선택 | 뺄 상태를 쉼표로 (예: closed,suspended) |
| `sort` | string | 선택 | 정렬 기준 (기본 relevance 관련도) |
| `page` | integer | 선택 | 페이지 번호 (기본 1, 최대 1000) |
| `size` | integer | 선택 | 한 페이지 결과 수 (기본 10, 최대 100) |
| `fresh` | string | 선택 | 신규 창업 기간 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/biz_search_closed \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

나머지 도구의 입력은 `tools/list` 와 연동 가이드를 참고하세요.

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
