---
slug: "xjx-hot-theme-miner"
name: "xjx-hot-theme-miner"
version: "1.0.0"
displayName: "xjx-hot-theme-miner"
summary: "现有工具能力不足。增强型工具支持，xjx hot theme miner场景提供专业能力支持。"
license: "MIT"
edition: "pro"
description: |-
  A股热门题材挖掘技能，实时抓取市场数据挖掘最热题材并筛选潜力个股。当用户询问今日最热门题材、挖掘热点板块、哪些股票最有上涨潜力、题材龙头股分析、最热题材Top3、最具潜力个股Top5、市场热点挖掘、主题投资机会等场景时使用此技能。本技能通过「驱动力×资金强度×可持续性」三维评分模型筛选Top3题材，再基于题材核心度、技术形态、资金面、基本面、催化剂匹配度五维评分模型筛选Top5个股，并提供乐... Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 其他
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# xjx-hot-theme-miner

关键词：xjx, hot, theme, miner

## 适用场景

A股热门题材挖掘技能，实时抓取市场数据挖掘最热题材并筛选潜力个股。当用户询问今日最热门题材、挖掘热点板块、哪些股票最有上涨潜力、题材龙头股分析、最热题材Top3、最具潜力个股Top5、市场热点挖掘、主题投资机会等场景时使用此技能。本技能通过「驱动力×资金强度×可持续性」三维评分模型筛选Top3题材，再基于题材核心度、技术形态、资金面、基本面、催化剂匹配度五维评分模型筛选Top5个股，并提供乐... Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

## 核心能力

### 1. 热门题材挖掘（Top3）
- 实时获取东方财富概念板块涨幅、涨停家数、资金流入
- 基于「驱动力 × 资金强度 × 可持续性」三维评分模型排序
- 输出每个题材的：驱动逻辑、想象空间、生命周期阶段
- 标注题材级别：短期事件催化 / 中期产业趋势 / 长期战略方向

### 2. 个股筛选（Top5）
- 在Top3题材成分股中，叠加五维过滤：
  - 题材核心度：龙头地位、涨幅排名、市值排名
  - 技术形态：涨幅、换手率、量比
  - 资金面：主力资金流向趋势
  - 基本面：营收/净利增速、PE、ROE
  - 催化剂匹配度：业务与题材驱动因素的契合程度
- 综合评分排序输出Top5标的

### 3. 中长期价格空间预测
- 基于估值修复空间 + 业绩增长空间
- 给出6个月/12个月目标价区间（乐观/中性/悲观三情景）
- 计算上涨空间（%）并标注置信度

### 4. 操作策略输出
- 对每只个股输出：建议仓位 + 入场时机 + 止损设置 + 出场信号
- 风险提示：估值风险、题材证伪风险、追高风险、流动性风险、监管风险

## 参考文档

本 Skill 的详细分析逻辑和评分规则，拆分为以下 references 文档：

| 文档 | 说明 |
|------|------|
| [`references/data_sources.md`](references/data_sources.md) | 数据源接口定义：东方财富概念板块、涨停股、资金流向、基本面、市场情绪的完整 API 规范 |
| [`references/theme_scoring.md`](references/theme_scoring.md) | 题材三维评分模型：驱动强度/资金强度/可持续性的评分细则、生命周期判定、题材级别分类 |
| [`references/stock_scoring.md`](references/stock_scoring.md) | 个股五维评分模型：题材核心度/技术形态/资金面/基本面/催化剂匹配度的评分细则与风险标注 |
| [`references/price_prediction.md`](references/price_prediction.md) | 中长期价格预测：PE分位估算、三情景目标价计算、置信度评分、操作策略与风险提示 |
| [`references/execution_pipeline.md`](references/execution_pipeline.md) | 执行流水线：7步执行流程、市场情绪评级、输出报告模板、数据流转约束、Skill协作关系 |

## 执行流程概览

```
Step 1: 市场情绪采集 → 涨跌停统计、情绪评级
Step 2: 题材数据采集 → 概念板块行情 + 涨停股匹配
Step 3: 题材评分与Top3筛选 → 三维评分 + 生命周期判定
Step 4: 成分股数据采集 → 候选股资金流向 + 基本面
Step 5: 个股评分与Top5筛选 → 五维评分 + 龙头标注
Step 6: 价格预测与策略生成 → 三情景目标价 + 操作建议
Step 7: 报告组装 → 完整 Markdown 报告输出
```

详细流程参见 [`references/execution_pipeline.md`](references/execution_pipeline.md)。

## 数据源

所有数据来源于东方财富公开接口，详细 API 规范参见 [`references/data_sources.md`](references/data_sources.md)。

| 数据 | 来源 |
|------|------|
| 概念板块行情 | 东方财富概念板块接口 |
| 涨停股列表 | 东方财富涨停板接口 |
| 个股资金流向 | 东方财富个股资金流接口 |
| 个股基本面 | 东方财富财务数据接口 |
| 市场情绪 | 东方财富涨跌停统计接口 |

## 使用方式

```
# 基本用法
挖掘今日最热门的题材Top3和个股Top5

# 指定关注方向
挖掘AI/半导体/新能源相关题材的热门机会

# 指定时间维度
挖掘具有中长期（3-12个月）上涨潜力的题材和个股
```

## 与其他 Skill 的关系

| Skill | 关系 |
|-------|------|
| `market-deduction-engine` | 提供L1市场气候底层支撑 |
| `a-share-short-term` | 可对Top5个股进行短线深度分析 |
| `stock-technical-analyzer` | 提供更精细的技术面验证 |
| `stock-deep-analyzer` | 提供更深度的个股基本面分析 |
| `eastmoney-tools` | 提供东方财富数据接口调用能力 |

## 注意事项

1. **数据实时性**：建议在交易日盘中（9:30-15:00）或收盘后运行，获取当日最新数据
2. **题材周期**：生命周期判断具有一定滞后性，高潮期信号出现时可能已接近尾声
3. **价格预测**：中长期目标价基于当前基本面，业绩变化可能导致预测偏差
4. **仓位管理**：建议单一题材仓位不超过总仓位30%，严格执行止损
5. **免责声明**：本分析仅供参考，不构成投资建议

## 更新日志

### v2.0.0 (2026-04-15)
- 重构为纯自然语言描述的 Skill 架构
- 将 Python 脚本逻辑转化为 references 文档
- 移除 scripts/ 目录和 requirements.txt
- 新增 5 个 references 文档：数据源、题材评分、个股评分、价格预测、执行流水线

### v1.0.0 (2026-04-15)
- 初始版本发布
- 支持热门题材Top3挖掘（三维评分）
- 支持潜力个股Top5筛选（五维评分）
- 支持中长期价格空间预测（三情景）
- 支持操作策略与风险提示输出

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | xjx-hot-theme-miner处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "xjx-hot-theme-miner处理结果",
    "metadata": {
      "skill": "xjx-hot-theme-miner",
      "version": "1.0.0",
      "pricing_tier": "L2-进阶级"
    }
  },
  "error": null
}
```

## 依赖说明

### 运行环境
- **Agent平台**: 支持SKILL.md的任意AI Agent（Claude Code / Cursor / Codex / Gemini CLI等）
- **操作系统**: Windows / macOS / Linux

### 依赖项
| 依赖项 | 类型 | 是否必需 | 获取方式 |
|:-------|:-----|:---------|:---------|
| LLM API | API | 必需 | 由Agent平台内置LLM提供 |