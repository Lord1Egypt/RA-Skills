---
name: apick-web-research
description: "질문 하나로 웹을 검색하고 상위 페이지를 읽은 뒤, 근거 번호를 단 종합 답변을 돌려줍니다. 딥 리서치, 요약, AI 에이전트, 웹 데이터 API. Use when the user asks for: 딥 리서치(근거 링크 포함 종합 답변), web research. (APICK MCP: APICK Korean API: web research)"
---

# APICK 딥 리서치(근거 링크 포함 종합 답변)

질문 하나로 웹을 검색하고 상위 페이지를 읽은 뒤, 근거 번호를 단 종합 답변을 돌려줍니다. 딥 리서치, 요약, AI 에이전트, 웹 데이터 API.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-web-research https://apick.app/mcp/web-research \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `web_research`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `web_research` — 딥 리서치(근거 링크 포함 종합 답변)

## 입력과 호출 예시

### `web_research` — 딥 리서치(근거 링크 포함 종합 답변)

질문 하나로 웹을 검색하고 상위 페이지를 읽은 뒤, 근거 번호를 단 종합 답변을 돌려줍니다. 딥 리서치, 요약, AI 에이전트, 웹 데이터 API.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `query` | string | 필수 | 조사할 질문(1~1000자). |
| `max_urls` | integer | 선택 | 근거로 읽을 페이지 수(1~10, 기본 5). |
| `max_depth` | integer | 선택 | 후속 검색 단계(1~3, 기본 1). |
| `analysis_prompt` | string | 선택 | 답변 형식 지시(예: 표로 비교해 줘). |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/web_research \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"query":"<query>"}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
