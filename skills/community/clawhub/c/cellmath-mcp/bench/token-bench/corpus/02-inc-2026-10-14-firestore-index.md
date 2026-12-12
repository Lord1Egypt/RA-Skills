# INC-2026-10-14 · 복합 색인 누락으로 정산 목록 500

- Severity: P1
- Detected: 2026-10-14 09:12 KST (alert `ledger_list_5xx > 1%`)
- Recovered: 09:54 KST — 총 42분
- Owner: mk / on-call: sy

## Incident channel log (요약)

09:12 `alert`: ledger_list_5xx 3.4%, 결제 승인 경로는 정상.
09:16 `sy`: 재현 확인. `/v2/settlements?status=open&from=...` 만 500. 단건 조회는 200.
09:23 `mk`: 응답 본문에 `FAILED_PRECONDITION: The query requires an index`. 10/13 배포에서 정렬 조건 `settled_at desc`가 추가됨.
09:31 `mk`: 필요한 composite index 3개 콘솔에서 생성 시작. 백필 8분 예상.
09:47 `sy`: 5xx 0.02%로 하락.
09:54 `mk`: 안정. 인시던트 종료.

## Root cause

10/13 릴리스에서 정산 목록 쿼리에 `status` equality + `settled_at` 정렬이 함께 들어갔다. Firestore는 이 조합에 **복합 색인(composite index)** 을 요구하는데 `firestore.indexes.json`에 항목이 없었다. 게다가 collection group 쿼리라 단일 필드 색인으로 대체되지 않았다. 서버는 FAILED_PRECONDITION을 500으로 래핑해 내보냈다.

## Fix & prevention

- 색인 3개 추가 후 배포 파이프라인에 `firestore.indexes.json` 검증 단계 삽입.
- PR 템플릿에 "쿼리 형태 변경 시 색인 확인" 체크 항목 추가.
- 스테이징에서 인덱스 없이도 실패가 보이도록 에뮬레이터 설정 변경.
- 교훈: Firestore 오류 코드를 500으로 뭉개지 말고 4xx/5xx 매핑을 명시할 것.
