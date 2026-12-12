---
name: agent-self-verify
description: 'AI 에이전트의 자기개선을 실전에서 쓰는 2개 메커니즘: (1) 잡 결과를 자기보고가 아니라 **증거**로 판정 (verify-job.sh) (2) 실제로 확인된 성공/실패 패턴을 범용 저장소에 학습·재사용 (learn-outcome.py). 잡이 조용히 실패하거나 같은 실수를 반복할 때 사용. 읽기 전용 원칙, 네트워크 없음.'
---

# 에이전트 자기검증 (Self-Verify)

## 왜

에이전트 시스템에서 가장 위험한 실패는 **조용한 실패**다.
- 잡이 `status=ok` 인데 실제로는 38시간 동안 죽어 있었다 (실측 사례)
- 같은 실수를 반복하면서 "이번엔 다르다" 는 근거 없이 믿고 있었다

이 스킬은 그 둘을 **일반화**해 어디서든 쓸 수 있게 한다. 의존성 없음(표준 라이브러리만).

---

## 1) 잡을 증거로 판정하기

### 문제
잡이 "기동 성공"까지만 확인하고 "작업이 실제로 완료됐는지" 를 검증하지 않으면,
정작 38시간 동안 죽어 있어도 `ok` 로 보고된다.

### 해결
```bash
source scripts/verify-job.sh
verify_begin "잡 이름" "예상 소요초"     # 시작 (예: 900)
...작업...
verify_end out/result.json out/artifact.txt   # 산출물 경로(복수 가능)
```

### 판정 규칙
| 상태 | 조건 |
|---|---|
| `ok` | 예상 시간 내 끝났고 **산출물이 실제로 존재** |
| `failed` | 오류로 종료 |
| `skipped` | 선점/동시제한으로 시작 자체를 못 함 |
| `timeout` | 예상 소요시간 초과 |
| `unverified` | 끝났지만 산출물 증거를 확인 못 함 (**자기보고만 있고 증거 없음**) |

**핵심**: 산출물 인자가 하나도 없으면 `ok` 가 될 수 없다 → `unverified`.
`unverified` 를 남기는 게 성공이다. 조용히 사라지면 안 된다.

기록 위치: `out/self-verify/verdicts/<날짜>.jsonl` (한 줄 = 한 판정)

---

## 2) 성공/실패를 학습해 재사용

### 문제
에이전트가 같은 문제의 해결법을 매번 다시 찾거나, 아는 방법을 쓰지 않는다.

### 사용
```bash
# 기록 (실제로 확인된 것만)
python3 scripts/learn-outcome.py add '{
  "domain": "browser",
  "condition": "탭이 멈췄을 때",
  "blocker": "렌더러 무응답",
  "success": "ping 으로 생존 확인 후 탭 재생성",
  "criteria": "새 탭에서 DOM 읽기 성공",
  "confirmedOn": "2026-12-08"
}'

# 다음에 같은 상황일 때 찾아본다
python3 scripts/learn-outcome.py find 탭
python3 scripts/learn-outcome.py list --domain browser
python3 scripts/learn-outcome.py remove <id>
```

### 규칙
- **실제로 확인된 경우만** 기록한다 (`criteria` + `confirmedOn` 필수).
- **개인정보·인증정보는 넣지 않는다** (비번/OTP/이메일/전화/주소/키/토큰) → 자동 마스커.
- 같은 (domain + condition) 키가 있으면 덮어쓴다.
- `find` 는 성공 기록을 먼저, 그다음 최근순으로 보여준다.

---

## 조합하기 — 이게 핵심

```
실패한 잡 → verify_end 가 'unverified'/'failed' 로 남김
          → learn-outcome.py add 로 원인·해결법 기록
          → 다음 시도 직전에 learn-outcome.py find 로 재사용
```

즉 **"실패 → 학습 → 재사용"** 루프가 자동으로 닫힌다.
이게 humanizer(고치기)와 다른 점이다. 기존 스킬은 문장을 고치지만,
이 스킬은 **시스템이 스스로 나아지게** 만든다.

## ⚠️ 안전 설계 (Security)

이 스킬은 공개 배포를 전제로 설계했다.

| 원칙 | 구현 |
|---|---|
| 파일 내용 불변 | 어떤 경로에서도 기억/사용자 파일 **내용을 수정하지 않는다** |
| 비밀 마스커 | 학습 저장소에 자격증명·개인정보가 들어가면 자동으로 `[REDACTED]` 로 바뀐다 |
| 자기 쓰기 격리 | 학습 저장소는 워크스페이스 `out/` 아래에만 쓴다 |

**왜 이렇게 설계했나**: 공개 스킬은 설치자의 내부 상태나 사용자의 기억 파일을 건드리지 않는다.
판정·기록만 하고, 상태를 바꾸는 일은 사람이 결정한다.

## 파일

```
skills/agent-self-verify/
├── SKILL.md
└── scripts/
    ├── verify-job.sh      # 잡 증거 기반 판정
    └── learn-outcome.py   # 범용 학습 저장소 (비밀 마스커)
```

**외부 의존성 없음.** bash + python3 표준 라이브러리만.

## 실측 기록 (2026-12-08)

이 스킬을 만든 자리에서 **자기 자신의 격리를 발견**했다.
(감지 전용 스킬은 `memory-provenance-audit` 로 분리 배포)
- untrusted 청크 326건 중 기억 파일 관련 7건(`memory/*.md`)이 실제 문제
- 수리 실행 후 재확인 → **격리 없음**
- 세션 트랜스크립트(sessions/) 319건은 기억 파일이 아니므로 기본 대상에서 제외
