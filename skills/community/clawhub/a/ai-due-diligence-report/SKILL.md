---
name: ai-due-diligence-report
displayName: AI调研分析报告生成器
displayName_en: AI Due Diligence Report Generator
description: 一键生成公司调研分析报告——输入公司名或证券标识，自动产出结构化调研分析报告初稿，覆盖企业注册信息、经营数据、股东结构、公开信息风险、行业对标、决策建议。适用于券商研究员、VC/PE 调研分析、FA、投行分析师、经营顾问。
description_zh: 一键生成公司调研分析报告——输入公司名或证券标识，自动产出结构化调研分析报告初稿，覆盖企业注册信息、经营数据、股东结构、公开信息风险、行业对标、决策建议。适用于券商研究员、VC/PE 调研分析、FA、投行分析师、经营顾问。
description_en: One-click due diligence report generation — input company name or stock code, auto-generate a structured due diligence report draft covering business registration, financials, equity structure, public opinion risks, industry benchmarking, and investment conclusions. For securities researchers, VC/PE due diligence, FA, I-bank analysts, and financial advisors.
tags: [投研, 调研分析, 经营分析, 股东结构, 行业对标, 决策建议]
icon: 📊
author: 316285964
license: MIT
schema_version: "1.0"
version: "0.1.0"
metadata:
  author: 316285964
  version: "0.1.0"
  argument-hint: <公司名或证券标识>
---

# AI 调研分析/投研 Skill

## 概述

这个 Skill 帮券商研究员、VC/PE 调研分析、FA、投行分析师、经营顾问一键产出结构化调研分析报告初稿。输入公司名或证券标识，自动覆盖企业注册信息→经营数据→股东结构→公开信息风险→行业对标→决策建议全流程，输出可交付的调研分析报告。

## 适用场景

- 券商研究员：需要做公司深度研究，但缺数据整理时间
- VC/PE 调研分析：需要快速了解标的公司基本面，但缺调研分析模板
- FA 经营顾问：需要为客户做公司分析，但缺标准化报告
- 投行分析师：需要做行业对标，但缺可比公司数据
- 经营顾问：需要为客户做配置建议，但缺结构化分析

## 核心能力

### 1. 企业注册信息采集
输入公司名，自动采集：
- 注册信息、法定代表人、注册资本
- 股东结构、对外配置、分支机构
- 变更记录、行政违规记录、司法风险

### 2. 经营数据分析
输入证券标识，自动采集：
- 三大报表（资产负债表、利润表、现金流量表）
- 关键经营指标（营收、净利润、毛利率、ROE）
- 同比/环比分析、行业对比

### 3. 股东结构穿透
自动穿透股东结构：
- 实际控制人识别
- 股东权益穿透图（多层嵌套）
- 一致行动人识别

### 4. 公开信息风险扫描
自动扫描公开信息：
- 负面新闻、法律纠纷、违规记录
- 行业风险、政策风险
- 竞争对手动态

### 5. 行业对标分析
自动做行业对标：
- 可比公司选取（同行业、同规模）
- 估值对标（PE/PB/PS）
- 经营指标对标

### 6. 决策建议输出
自动输出决策建议：
- 配置亮点
- 配置风险
- 估值建议
- 配置建议

## 工作流程

1. 读取 [references/report-template.md](references/report-template.md) 获取报告模板
2. 读取 [references/data-sources.md](references/data-sources.md) 获取数据源清单
3. 根据用户输入的公司名/证券标识，采集企业注册、经营、股东权益、公开信息数据
4. 按模板填充报告，分章节输出
5. 输出决策建议（亮点/风险/估值/建议）

## 输出格式

```markdown
# {公司名}（{证券标识}）调研分析报告

## 一、企业注册信息
{企业注册信息表格}

## 二、经营数据
{经营数据表格 + 同比分析}

## 三、股东结构
{股东权益穿透图 + 实际控制人}

## 四、公开信息风险
{负面新闻 + 法律纠纷 + 违规记录}

## 五、行业对标
{可比公司估值对标表}

## 六、决策建议
- 配置亮点：{亮点列表}
- 配置风险：{风险列表}
- 估值建议：{估值区间}
- 配置建议：{建议}
```

## 行业版扩展

本 Skill 支持行业版扩展：
- 消费品牌版：绑定消费行业调研分析模板（品牌力、渠道、供应链）
- SaaS 公司版：绑定 SaaS 行业调研分析模板（ARR、留存、增长）
- 制造业版：绑定制造业调研分析模板（产能、供应链、出口）
- 金融版：绑定金融行业调研分析模板（资产质量、资本充足率）

## 注意事项

- 本 Skill 基于公开数据，不保证数据完整性
- 经营数据以最新年报为准
- 决策建议仅供参考，不构成配置建议
- 行业版需单独配置行业调研分析模板

