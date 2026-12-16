---
name: apick-bid-notice
description: "공공기관 입찰공고를 모아 예산구간·발주기관·업종 분포, 마감 임박 공고, 규모 상위 공고를 분석합니다. 응답은 summary·distribution·deadlines·largest·insights 이며 공고 원문 목록은 제공하지 않습니다. bizType 을 생략하면 용역 공고를 분석합니다. Use when the user asks for: 입찰 기회 분석, bid notice. (APICK MCP: Analyze Korean public-sector bid notices: budget bands, agencies, industries, closing urgency...)"
---

# APICK 입찰 기회 분석

공공기관 입찰공고를 모아 예산구간·발주기관·업종 분포, 마감 임박 공고, 규모 상위 공고를 분석합니다. 응답은 summary·distribution·deadlines·largest·insights 이며 공고 원문 목록은 제공하지 않습니다. bizType 을 생략하면 용역 공고를 분석합니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-bid-notice https://apick.app/mcp/bid-notice \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `bid_notice`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `bid_notice` — 입찰 기회 분석

## 입력과 호출 예시

### `bid_notice` — 입찰 기회 분석

Analyze Korean public-sector bid notices: budget bands, agencies, industries, closing urgency and largest opportunities. 공공기관 입찰공고를 모아 예산구간·발주기관·업종 분포, 마감 임박 공고, 규모 상위 공고를 분석합니다. 응답은 summary·distribution·deadlines·largest·insights 이며 공고 원문 목록은 제공하지 않습니다. bizType 을 생략하면 용역 공고를 분석합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `bizType` | string | 선택 | 업무구분 (물품·공사·용역·외자, 기본 용역) |
| `startDate` | string | 선택 | 조회 시작일 (YYYYMMDD 또는 YYYYMMDDHHMM) |
| `endDate` | string | 선택 | 조회 종료일 (YYYYMMDD 또는 YYYYMMDDHHMM) |
| `bidNtceNo` | string | 선택 | 입찰공고번호 (지정 시 공고번호로 조회) |
| `indstrytyCd` | string | 선택 | 업종코드 (선택) |
| `pageNo` | integer | 선택 | 페이지 번호 (기본 1) |
| `numOfRows` | integer | 선택 | 페이지당 결과 수 (기본 10, 최대 999) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/bid_notice \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
