# 운영 환경 지도 (env topology)

- Updated: 2026-11-18
- Audience: 백엔드·SRE. 값(secret)은 여기 적지 않는다.

## GCP

- 프로젝트: `nimbus-ledger-prod` (결제·정산), `nimbus-ledger-stg` (스테이징)
- Cloud Run 리전: **us-west1** (api, worker), web은 `asia-northeast3`
- Firestore: **named database** `nimbus-ledger-db` 사용. `(default)` 데이터베이스가 없으므로 클라이언트에서 databaseId를 반드시 넘겨야 한다. 안 넘기면 NOT_FOUND.
- BigQuery: `nimbus-ledger-prod.analytics` 로 일 1회 export (00:30 KST)
- Artifact Registry: `us-west1-docker.pkg.dev/nimbus-ledger-prod/app`

## 런타임 환경변수 (이름만)

`NODE_ENV`, `PORT`, `GCP_PROJECT_ID`, `FIRESTORE_DB_ID`, `PORTONE_API_SECRET`, `PORTONE_STORE_ID`, `WEBHOOK_SECRET`, `ALLOWED_ORIGINS`, `LOG_LEVEL`, `SENTRY_DSN`

- 비밀값은 Secret Manager에서 마운트. 평문 env는 금지(12/1 감사 지적).
- `LOG_LEVEL=info` 기본, 디버깅 시에만 `debug` (PII 로그 위험).

## 로컬 개발

- 에뮬레이터: Firestore + Pub/Sub. `FIRESTORE_EMULATOR_HOST=localhost:8080`.
- 시드 데이터는 `seed/dev-fixtures.json`. 스테이징 데이터를 로컬로 복사하지 않는다(개인정보).

## 네트워크·도메인

- `api.nimbusledger.com` → Cloud Run (LB + 관리형 인증서)
- `app.nimbusledger.com` → 정적 호스팅
- 웹훅 수신 경로: `POST /v2/webhooks/portone`

## 접근

- 운영 콘솔 접근은 IAM 그룹 `nimbus-oncall`만. 개인 계정 직접 권한 부여 금지.
- DB 백업: 일 1회 Firestore export, 보관 14일.
