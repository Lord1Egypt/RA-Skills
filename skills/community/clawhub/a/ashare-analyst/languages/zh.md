# A股投研助手：AI选股、龙头战法与每日复盘

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

用 EchoPai 回声投研分析中国内地 A 股。用中文提问即可获得中文回复，也可指定其他输出语言。

## 安装

在项目目录运行以下命令。实时数据请在客户端单独授权，解释术语可离线完成。

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## 六种常用问法

### 盘前分析

`$ashare-analyst 从上个交易日收盘起，哪些新公告改变了预期？附原文和北京时间。`

### AI选股

`$ashare-analyst 回放 2026 年 12 月 11 日的基础趋势回踩预设，分列命中、排除和未知。`

### 实时盯盘

`$ashare-analyst 对比自选股与板块成交额，注明行情时间和休市状态。`

### 龙头战法

`$ashare-analyst 谁先带动板块？比较最高板和成交额最大的股票，列反证。`

### 情绪周期

`$ashare-analyst 结合昨日涨停溢价、样本数和市场广度判断是否退潮。`

### 每日复盘

`$ashare-analyst 根据随包样本复算一进二晋级率，解释分母。`

## 短线术语

| 中文 | 简体中文 |
|---|---|
| 涨停 | 达到当日价格上限 |
| 连板 | 连续收盘涨停 |
| 一进二 | 昨日首板今天再封板 |
| 炸板 | 触及涨停后打开 |
| 龙头 | 板块领涨股 |
| 市场广度 | 上涨与下跌的覆盖范围 |

## 历史案例

2026 年 12 月 11 日，昨日首板的 48 只中有 11 只再次收盘涨停，晋级率 22.92%。当天新首板的 42 只属于另一组。

## 证据与限制

按需刷新，不会自动交易或持续推送。历史晋级率不代表交易胜率。中文证据可以按要求翻译，保留原始编号。

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
