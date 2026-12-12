# ADR-001 · 정산 원장은 append-only 이벤트 로그로 둔다

- Status: Accepted
- Date: 2026-08-19
- Owner: backend guild (jq, mk)
- Related: ADR-004 (index policy), ADR-009 (batch snapshot)

## Context

7~8월 사이 정산 잔액 불일치 CS가 11건 들어왔다. 원인은 두 갈래였다. (1) 관리자 화면에 잔액을 직접 UPDATE 하는 경로가 남아 있었고, (2) 부분환불과 취소가 같은 주문에 겹칠 때 마지막 쓰기만 남는 lost update가 났다. 금융 파트너가 "이 잔액이 왜 이 값인지" 건별로 설명해 달라고 요구한 것도 결정에 영향을 줬다.

## Decision

원장을 append-only 이벤트 로그로 전환한다. `ledger_entry` 컬렉션은 추가만 허용하고, 수정·삭제는 정정 이벤트(reversal)를 새로 쌓아 표현한다. 잔액은 이벤트 replay로 계산하고, 조회 성능을 위해 15분 주기 배치가 `ledger_balance_snapshot`에 스냅샷을 기록한다.

- `ledger_entry`: { entryId, orderId, type(charge|refund|reversal|adjust), amount, currency, occurredAt, actor, idemKey }
- `ledger_balance_snapshot`: { accountId, asOf, balance, lastEntryId }

## Consequences

장점: 잔액의 모든 변화가 설명 가능하고, 감사 요구에 바로 답할 수 있다. CS 재현도 쉬워졌다(같은 이벤트 순서 재생). 단점: 저장량이 쓰기량에 비례해 늘고, 스냅샷이 어긋나면 replay 비용이 커진다. 그래서 스냅샷 배치 실패는 P2로 올리고, 실패 시 지난 스냅샷을 그대로 쓴다.

## Rejected alternatives

- 잔액 컬럼 직접 UPDATE: lost update 재발 위험, 감사 불가.
- 이벤트 소싱 전용 DB(CQRS 전면 도입): 팀 규모 대비 운영 부담이 컸다. Firestore + 배치 스냅샷으로 충분하다고 판단.
