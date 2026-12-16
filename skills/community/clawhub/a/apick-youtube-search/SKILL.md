---
name: apick-youtube-search
description: "키워드로 유튜브 영상·쇼츠·채널·재생목록을 검색합니다. Use when the user asks for: 유튜브 검색, youtube search. (APICK MCP: Search YouTube by keyword and list videos, shorts, channels or playlists with title, channel,..)"
---

# APICK 유튜브 검색

키워드로 유튜브 영상·쇼츠·채널·재생목록을 검색합니다.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-youtube-search https://apick.app/mcp/youtube-search \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `youtube_search`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `youtube_search` — 유튜브 검색

## 입력과 호출 예시

### `youtube_search` — 유튜브 검색

Search YouTube by keyword and list videos, shorts, channels or playlists with title, channel, duration, views and thumbnail. Supports sort (relevance, date, views, rating) and filters (upload date, type, duration). 키워드로 유튜브 영상·쇼츠·채널·재생목록을 검색합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `query` | string | 필수 | 검색어 (1~200자) |
| `count` | integer | 선택 | 결과 수 1~50 (기본 10) |
| `sort` | string | 선택 | 정렬: relevance(관련도, 기본)·date(업로드일)·views(조회수)·rating(평점) |
| `type` | string | 선택 | 결과 종류 (기본 any) |
| `upload_date` | string | 선택 | 업로드 시기 (기본 any) |
| `duration` | string | 선택 | 길이: short(4분 미만)·medium(4~20분)·long(20분 초과) |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/youtube_search \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"query":"<query>"}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
