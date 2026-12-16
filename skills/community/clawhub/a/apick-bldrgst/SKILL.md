---
name: apick-bldrgst
description: "Look up a Korean building register by parcel number or lot address. PNU 또는 시군구·법정동·번지로 표제부·총괄표제부·기본개요·층별개요·전유부·전유공용면적·주택가격·오수정화시설·부속지번·지역지구구역을 조회합니다. PNU(19자리) 또는 sigunguCd·bjdongCd 중 하나가 필요합니다. Use when the user asks for: 건축물대장 조회, bldrgst. (APICK MCP: APICK Korean API: bldrgst)"
---

# APICK 건축물대장 조회

Look up a Korean building register by parcel number or lot address. PNU 또는 시군구·법정동·번지로 표제부·총괄표제부·기본개요·층별개요·전유부·전유공용면적·주택가격·오수정화시설·부속지번·지역지구구역을 조회합니다. PNU(19자리) 또는 sigunguCd·bjdongCd 중 하나가 필요합니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-bldrgst https://apick.app/mcp/bldrgst \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `bldrgst`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `bldrgst` — 건축물대장 조회

## 입력과 호출 예시

### `bldrgst` — 건축물대장 조회

Look up a Korean building register by parcel number or lot address. PNU 또는 시군구·법정동·번지로 표제부·총괄표제부·기본개요·층별개요·전유부·전유공용면적·주택가격·오수정화시설·부속지번·지역지구구역을 조회합니다. PNU(19자리) 또는 sigunguCd·bjdongCd 중 하나가 필요합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `pnu` | string | 선택 | 필지고유번호 19자리. 주면 번지 항목은 무시합니다. |
| `sigunguCd` | string | 선택 | 시군구코드 5자리 (pnu 가 없을 때) |
| `bjdongCd` | string | 선택 | 법정동코드 5자리 (pnu 가 없을 때) |
| `platGbCd` | string | 선택 | 0 대지(기본), 1 산. 대지·산·임야 표기도 받습니다. |
| `bun` | string | 선택 | 본번. 숫자만 보내면 4자리로 채웁니다. |
| `ji` | string | 선택 | 부번 (기본 0000) |
| `type` | string | 선택 | 대장 종류 (기본 title) |
| `startDate` | string | 선택 | 대장 생성일 범위 시작. title·recap 전용. 2024 / 2024-06 / 20240101 |
| `endDate` | string | 선택 | 대장 생성일 범위 끝. title·recap 전용. 연·월만 보내면 그 달 마지막 날로 맞춥니다. |
| `dongNm` | string | 선택 | 동 이름. floor·expos·area·price 전용 |
| `hoNm` | string | 선택 | 호 이름. floor·expos·area·price 전용 |
| `flrNo` | integer | 선택 | 층 번호. area 전용. 지하는 음수 |
| `pageNo` | integer | 선택 | 쪽 번호 (기본 1) |
| `numOfRows` | integer | 선택 | 한 쪽 건수 (기본 20, 최대 100) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/bldrgst \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
