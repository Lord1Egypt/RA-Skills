# 中国A株の投資リサーチアシスタント

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

EchoPai で中国本土のA株を分析します。日本語で質問すると日本語で回答します。回答言語の指定も可能です。

## インストール

プロジェクトのディレクトリで次のコマンドを実行してください。リアルタイム相場には別途認証が必要です。用語の説明はオフラインでも利用できます。

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## 6つの質問例

### 寄り付き前の分析

`$ashare-analyst 前回の大引け以降、どの開示が市場の予想を変えたか、原文と北京時間を示してください。`

### AI銘柄選定

`$ashare-analyst 2026年12月11日の上昇トレンドの押し目抽出を再現し、該当、対象外、判定不能に分けてください。`

### 取引時間中の確認

`$ashare-analyst 監視銘柄と業種の売買代金を比較し、相場の時刻と取引状況を示してください。`

### 主導株の分析

`$ashare-analyst 連続ストップ高の最長銘柄と売買代金首位の銘柄では、どちらが業種を先導しましたか。反証も示してください。`

### 市場心理

`$ashare-analyst 前日ストップ高銘柄の騰落率、銘柄数、上昇の広がりから市場心理の悪化を検証してください。`

### 引け後の振り返り

`$ashare-analyst 付属データからストップ高が2日続いた割合を再計算し、分母を説明してください。`

## 用語集

| 中文 | 日本語 |
|---|---|
| 涨停 | ストップ高 |
| 连板 | 連続ストップ高引け |
| 一进二 | 初日から2日連続への移行 |
| 炸板 | ストップ高が剥がれる |
| 龙头 | 業種の主導株 |
| 市场广度 | 騰落の広がり |

## 過去の集計例

2026年12月11日、前日に初めてストップ高で引けた48銘柄のうち11銘柄が再びストップ高で引けました（22.92%）。当日新たに始まった42銘柄は別集団です。

## 根拠と注意点

照会時点の情報を表示します。自動売買や常時通知は行いません。この比率は売買の勝率を示しません。中国語の根拠資料は出典番号を残して翻訳できます。

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
