# 중국 A주 투자 리서치 도우미

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

EchoPai로 중국 본토 A주를 분석합니다. 한국어로 질문하면 한국어로 답하며 다른 언어를 지정할 수도 있습니다.

## 설치

프로젝트 폴더에서 아래 명령을 실행하세요. 실시간 시세는 별도 인증이 필요합니다. 용어 설명은 오프라인에서도 가능합니다.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## 질문 예시 6개

### 장전 분석

`$ashare-analyst 직전 거래일 마감 이후 기대를 바꾼 공시를 원문과 베이징 시간으로 정리해 주세요.`

### AI 종목 선별

`$ashare-analyst 2026년 12월 11일 추세 눌림목 기본 조건을 재현해 일치, 제외, 판정 불가로 구분해 주세요.`

### 장중 시세

`$ashare-analyst 관심 종목과 업종의 거래대금을 비교하고 시세 시각과 거래 상태를 표시해 주세요.`

### 주도주 분석

`$ashare-analyst 최장 연속 상한가 종목과 거래대금 1위 중 어느 종목이 업종을 이끌었나요? 반대 근거도 제시해 주세요.`

### 투자 심리

`$ashare-analyst 전일 상한가 종목의 등락률과 표본 수, 시장 상승 폭의 분포를 보고 심리가 약해졌는지 판단해 주세요.`

### 장 마감 복기

`$ashare-analyst 첨부 표본으로 첫 상한가 종목의 이틀 연속 상한가 비율을 다시 계산하고 분모를 설명해 주세요.`

## 시장 용어

| 中文 | 한국어 |
|---|---|
| 涨停 | 상한가 |
| 连板 | 연속 상한가 마감 |
| 一进二 | 첫 상한가 다음 날에도 상한가 마감 |
| 炸板 | 상한가 이탈 |
| 龙头 | 업종 주도주 |
| 市场广度 | 상승·하락 종목 분포 |

## 과거 사례

2026년 12월 11일 전날 첫 상한가로 마감한 48종목 중 11종목이 다시 상한가로 마감했습니다(22.92%). 당일 새로 첫 상한가를 기록한 42종목은 별도입니다.

## 근거와 한계

요청 시 시세를 확인하며 자동 매매나 상시 알림은 제공하지 않습니다. 이 비율은 매매 승률이 아닙니다. 중국어 근거 자료는 출처 번호를 유지한 채 번역할 수 있습니다.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
