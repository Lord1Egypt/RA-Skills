---
name: apick-parcel-tracking
description: "택배사 30여 곳의 배송을 조회하고, 택배사를 모를 때 송장번호로 자동 판별합니다. Use when the user asks for: 택배조회, 배송조회, 송장번호, 운송장. (APICK MCP: Korean and international parcel tracking across 30+ carriers with auto carrier detection)"
---

# APICK Parcel Tracking

택배사 30여 곳의 배송을 조회하고, 택배사를 모를 때 송장번호로 자동 판별합니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-parcel-tracking https://apick.app/mcp/parcel-tracking \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `parcel_tracking`, `parcel_tracking_auto`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `parcel_tracking` — 택배 배송조회
- `parcel_tracking_auto` — 택배 배송조회(자동)

## 입력과 호출 예시

### `parcel_tracking` — 택배 배송조회

Track a Korean parcel in real time by carrier code and tracking number. 택배사 코드와 운송장번호를 지정해 실시간 배송현황을 조회합니다. carrier 코드 예: cj(CJ대한통운), hanjin(한진택배), lotte(롯데택배), logen(로젠택배), epost-domestic(우체국택배) 등 — 전체 목록은 /rest/parcel_tracking_carriers(무료)에서 확인할 수 있고, 택배사를 모르면 parcel_tracking_auto Tool로 자동판별 조회하세요.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `carrier` | string | 필수 | 택배사 코드 (예: cj, hanjin, lotte, logen, epost-domestic) |
| `trackingNumber` | string | 필수 | 운송장번호 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/parcel_tracking \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"carrier":"<carrier>","trackingNumber":"<trackingNumber>"}'
```

### `parcel_tracking_auto` — 택배 배송조회(자동)

Track a Korean parcel in real time with automatic carrier detection from the tracking number alone. 택배사 지정 없이 운송장번호만으로 택배사를 자동 판별해 실시간 배송현황을 조회합니다. 택배사를 이미 아는 경우에는 parcel_tracking Tool이 더 정확합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `trackingNumber` | string | 필수 | 운송장번호 (택배사 지정 없이 형식만으로 자동 판별) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/parcel_tracking_auto \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"trackingNumber":"<trackingNumber>"}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
