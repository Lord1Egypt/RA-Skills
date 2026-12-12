---
slug: "tianyan-quant-helper"
name: "tianyan-quant-helper"
version: "1.0.0"
displayName: "tianyan-quant-helper"
summary: "现有工具能力不足。增强型工具支持，tianyan quant helper场景优化工作流程效率。"
license: "Apache-2.0"
edition: "pro"
description: |-
  提供A股全息微观物理分析与大模型战术审计的开源量化Skill Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 开发工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "9.9 CNY/per_call"
pricing_tier: "L1-基础级"
pricing_model: "per_call"
---

# tianyan-quant-helper

## 适用场景

提供A股全息微观物理分析与大模型战术审计的开源量化Skill Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# 天衍五维量化助手 (TianYan Quant Helper)
提供 A 股 5,500 只标的五维物理指标（P_escape 逃逸率、CPR 锁仓刚性、W_cost 做功推土、ASR、LFS）的快速计算与战术指引。

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | tianyan-quant-helper处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "tianyan-quant-helper处理结果",
    "metadata": {
      "skill": "tianyan-quant-helper",
      "version": "1.0.0",
      "pricing_tier": "L1-基础级"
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
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://modelscope.cn/skills/bnpysse/tianyan-quant-helper |
