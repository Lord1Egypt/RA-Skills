# 롤백 런북

- Updated: 2026-11-25
- Use when: 배포 직후 5xx 급증, 결제 실패율 상승, 기능 오동작

## 1단계 — 이전 리비전 확인

```
gcloud run revisions list --service nimbus-api --region us-west1 --limit 5
```

가장 최근 정상 리비전의 이름을 확인한다. 배포 시각과 리비전 생성 시각이 다를 수 있으니 트래픽 비율을 함께 본다.

## 2단계 — 트래픽 전환

```
gcloud run services update-traffic nimbus-api --region us-west1 \
  --to-revisions nimbus-api-00xxx-yyy=100
```

`update-traffic` 명령은 즉시 반영된다. 전환 후 30초 내 5xx가 내려가는지 확인.

## 3단계 — 데이터 확인

- DB 마이그레이션이 포함된 배포라면 코드만 되돌려도 스키마가 남는다. 역방향 마이그레이션 가능 여부를 먼저 확인.
- 되돌릴 수 없으면 forward fix를 우선한다(핫픽스 절차).

## 4단계 — 사후 처리

- 인시던트 채널 개설, 타임라인 기록.
- 원인 커밋 revert PR 생성.
- 24시간 내 포스트모템 초안.

## 금지

- 콘솔에서 이미지 태그를 직접 바꾸는 행위(재현 불가). 반드시 리비전 단위로 되돌린다.
- 롤백과 동시에 다른 수정 배포를 섞지 않는다.
