---
name: apick-bank-account
description: "계좌 예금주 실명 조회, 1원 인증, 은행 코드 조회. Use when the user asks for: 계좌실명조회, 예금주조회, 1원인증, 은행코드. (APICK MCP: Korean bank account holder name check, 1-won transfer verification and bank codes)"
---

# APICK Bank Account

계좌 예금주 실명 조회, 1원 인증, 은행 코드 조회.

## 사용 방법

1. 에이픽 인증키를 환경변수 `APICK_API_KEY` 로 준비합니다(발급: https://apick.app, 가입 시 1,000포인트 무료). 키를 대화·코드·로그에 쓰지 않습니다.
2. MCP 서버를 연결합니다.

```bash
claude mcp add --transport http apick-bank-account https://apick.app/mcp/bank-account \
  --header "Authorization: Bearer $APICK_API_KEY"
```

3. 사용자의 요청에 맞는 도구를 고릅니다: `account_realname`, `transfer_1won`, `bank_code`.
4. 도구 입력은 `tools/list` 의 스키마를 따릅니다. 필수 값이 없으면 사용자에게 먼저 물어봅니다.
5. 응답이 실패하면 `error_code` 와 안내 문구를 그대로 전달하고, 같은 호출을 반복하지 않습니다(실패 요청은 차감되지 않습니다).

## 도구 목록

- `account_realname` — 계좌 예금주 실명 조회
- `transfer_1won` — 1원 인증
- `bank_code` — 은행코드 조회

## 입력과 호출 예시

### `account_realname` — 계좌 예금주 실명 조회

Look up the account holder name of a Korean bank account. 대한민국 은행 계좌의 예금주명을 조회합니다. 송금 전 예금주 확인 등에 사용합니다. bank_code 또는 bank_name 중 하나는 입력해야 합니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `account_num` | string | 필수 | 계좌번호 (숫자만, 하이픈 제외) |
| `bank_code` | string | 선택 | 은행 코드 (bank_code Tool로 조회 가능, 예: 004) |
| `bank_name` | string | 선택 | 은행명 (예: 국민). bank_code 대신 입력 가능 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/account_realname \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"account_num":"<account_num>"}'
```

### `transfer_1won` — 1원 인증

Send a 1 KRW verification deposit to a Korean bank account and return the 4-character verification code printed on the transaction. 대한민국 은행 계좌로 1원을 입금해 적요에 표시되는 인증코드를 반환합니다. 계좌 실소유 확인(1원 인증) 절차에 사용합니다. bank_code 또는 bank_name 중 하나는 입력해야 합니다. 입금통장메모는 자동 생성되며 응답의 입금통장메모 값으로 인증합니다. 응답을 받지 못해 다시 호출할 때는 같은 idempotency_key 를 넣으면 1원을 다시 보내지 않고 처음 결과를 요금 없이 돌려줍니다.

| 이름 | 형식 | 필수 | 설명 |
| --- | --- | --- | --- |
| `account_num` | string | 필수 | 계좌번호 (숫자만, 하이픈 제외) |
| `bank_code` | string | 선택 | 은행 코드 (bank_code Tool로 조회 가능, 예: 004) |
| `bank_name` | string | 선택 | 은행명 (예: 국민). bank_code 대신 입력 가능 |
| `idempotency_key` | string | 선택 | 같은 송금을 두 번 하지 않게 하는 요청 키(영문·숫자와 - _ . :, 1~80자). 인증 1건마다 새 값, 재시도 때는 같은 값 |

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/transfer_1won \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"account_num":"<account_num>"}'
```

### `bank_code` — 은행코드 조회

List Korean bank codes and names. 대한민국 은행 코드·은행명 전체 목록을 반환합니다. transfer_1won, account_realname Tool의 bank_code 입력값을 찾을 때 사용합니다. 무료입니다.

입력 값이 없습니다.

REST 로 직접 호출(MCP 없이):

```bash
curl -X POST https://apick.app/rest/bank_code \
  -H "Authorization: Bearer $APICK_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{}'
```

응답은 `{ "data": { ... }, "api": { "success": true, "cost": <차감 포인트> } }` 모양입니다. 실패하면 `data.error_code` 와 `data.error` 를 봅니다.

## 주의

- 휴대폰 승인이 필요한 `req_*` 도구는 사용자가 승인을 마친 뒤 `get_*` 도구로 결과를 받습니다.
- 개인정보가 담긴 응답은 필요한 항목만 사용자에게 보여 주고 저장하지 않습니다.
- 연동 가이드: https://apick.app/dev_guide/mcp
