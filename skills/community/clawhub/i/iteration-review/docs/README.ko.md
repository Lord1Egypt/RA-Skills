<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

이터레이션이 끝난 뒤 코드를 리뷰하고 단계별로 리팩터링해 주는 Agent Skill입니다.

기본적으로 이번 이터레이션에서 바뀐 모듈과 이를 직접 호출하는 코드 및 공용 인터페이스를 점검합니다(원하면 저장소 전체도 지정할 수 있습니다). 파일을 건드리기 전에 정확한 위치와 근거가 담긴 우선순위 리포트를 먼저 보여 주고, 고칠 항목을 선택하면 한 단계씩 적용하며 새 오류가 생긴 단계만 되돌립니다.

## 워크플로

1. **Phase 1: 범위 확정 및 읽기 전용 점검**: 프로젝트 규칙과 설명 문서를 먼저 읽고, 이번 이터레이션 범위를 정한 뒤 빌드 산출물·캐시·서드파티 코드는 제외합니다. 파일은 수정하지 않고 6가지를 확인합니다: 규칙·주석·문서와의 불일치 / 비대한 파일이나 순환 참조 같은 구조 문제 / 중복 로직과 모듈화 여지 / 데드 코드와 남은 흔적 / 동시성·데이터 정합성·보안 위험 / 핵심 경로의 테스트 누락.
2. **Phase 2: 우선순위 리포트 및 확인**: P0 / P1 / P2로 나누어 전체 번호를 붙이고, 각 항목의 위치·원인·수정 방안·위험을 정리합니다. 자동으로 고치기 어려운 항목은 번호 없는 수동 확인 섹션으로 분리합니다. 고칠 번호를 고르기 전에는 파일을 수정하지 않습니다(고칠 문제가 없으면 결과를 요약하고 바로 마칩니다).
3. **Phase 3: 단계별 리팩터링 및 재확인**: 승인 후 수정 전 검사 상태를 기록해 두고 "테스트 보강 → P0 수정 → 분리 및 결합 완화 → 정리 및 문서 업데이트" 순서로 한 단계씩 진행하며(필요할 때 [`references/phase3-refactoring.md`](../references/phase3-refactoring.md)와 [`references/stop-loss.md`](../references/stop-loss.md)를 로드합니다), 새 실패가 난 단계만 롤백합니다. 모두 끝나면 고친 문제가 해결되었고 같은 종류의 문제가 새로 생기지 않았는지 확인한 뒤 프로젝트의 린트·테스트·빌드를 재실행합니다.

전체 에이전트 지침은 [SKILL.md](../SKILL.md)를 참고하세요.

## 빠른 시작

[Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill)로 단일 프로젝트에 설치하거나 `-g`를 추가해 전역 설치할 수 있습니다:

```sh
# 프로젝트 범위
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# 전역 범위
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

설치 후 새 세션에서 이렇게 요청해 보세요:

> 이번 이터레이션 변경 사항을 리뷰해서 프로젝트 규칙 위반, 과한 결합, 중복 코드가 있는지 확인해 줘. 먼저 리포트만 보여 주고 파일은 수정하지 마.

> iteration-review로 전체 저장소를 리뷰하고 P0/P1/P2로 문제를 정리해 줘.

리포트를 본 뒤 고칠 번호만 바로 알려 주면 됩니다:

> 1-3번이랑 5번 고쳐 줘.

### 수동 설치

전체 `iteration-review` 디렉터리(`SKILL.md`, `references/`, `LICENSE`)를 사용 중인 클라이언트가 지원하는 프로젝트 또는 전역 스킬 디렉터리에 복사하세요. 이 스킬은 [Agent Skills 명세](https://agentskills.io/specification)를 따릅니다.

| 클라이언트 | 프로젝트 스킬 디렉터리 |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| VS Code용 GitHub Copilot | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | 에이전트 워크스페이스 내 `skills/iteration-review/` |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

기타 클라이언트 및 전역 디렉터리는 공식 문서를 참고하세요: [클라이언트 디렉터리 참조](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 스킬 위치](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## 라이선스

[MIT](../LICENSE)
