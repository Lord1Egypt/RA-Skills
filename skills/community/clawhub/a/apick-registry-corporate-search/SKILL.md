---
name: apick-registry-corporate-search
description: "법인등록번호 또는 사업자등록번호로 법인 등기 대상을 찾습니다. 개인사업자·미등록이면 결과가 없으며, 검색이 정상으로 끝났으면 결과가 없어도 40P가 차감됩니다. Use when the user asks for: 법인 등기 검색, registry corporate search. (APICK MCP: Find corporate registry targets in Korea by 13-digit corporate registration number or 10-digit..)"
---

# APICK 법인 등기 검색

법인등록번호 또는 사업자등록번호로 법인 등기 대상을 찾습니다. 개인사업자·미등록이면 결과가 없으며, 검색이 정상으로 끝났으면 결과가 없어도 40P가 차감됩니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-registry-corporate-search https://apick.app/mcp/registry-corporate-search \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `registry_corporate_search`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `registry_corporate_search` — 법인 등기 검색

## 입력과 호출 예시

### `registry_corporate_search` — 법인 등기 검색

Find corporate registry targets in Korea by 13-digit corporate registration number or 10-digit business number. 법인등록번호 또는 사업자등록번호로 법인 등기 대상을 찾습니다. 개인사업자·미등록이면 결과가 없으며, 검색이 정상으로 끝났으면 결과가 없어도 40P가 차감됩니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `corp_reg_no` | string | 선택 | 법인등록번호 13자리(하이픈 제외) |
| `biz_no` | string | 선택 | 사업자등록번호 10자리(하이픈 제외). corp_reg_no가 없을 때 사용 |
| `page` | integer | 선택 | 쪽 번호(쪽당 10건). 생략하면 전체를 한 번에 받는다. 쪽마다 검색 1건으로 과금 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/registry_corporate_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
