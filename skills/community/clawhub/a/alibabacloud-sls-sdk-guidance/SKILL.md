---
slug: "alibabacloud-sls-sdk-guidance"
name: "alibabacloud-sls-sdk-guidance"
version: "1.0.0"
displayName: "alibabacloud-sls-sdk"
summary: "手工操作效率低易出错。智能化自动处理，alibabacloud sls sdk guidance场景支持多场景自动化处理。"
license: "Apache-2.0"
edition: "pro"
description: |-
  Provide Alibaba Cloud SLS / Aliyun Log SDK installation, quickstart, usage guidance, and SDK selection advice across languages. Use when users ask how to install or use SLS SDKs, choose an SDK for ... Use when 需要云效工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 云效工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# alibabacloud-sls-sdk

## 适用场景

Provide Alibaba Cloud SLS / Aliyun Log SDK installation, quickstart, usage guidance, and SDK selection advice across languages. Use when users ask how to install or use SLS SDKs, choose an SDK for ... Use when 需要云效工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# Workflow

1. Read `references/route.md` first.
2. Identify the user's primary intent: install, write logs, consume logs, or query logs.
3. Pick exactly one scenario file from `references/scenarios/` unless the user explicitly asks for comparison across multiple scenarios.
4. Follow references from the scenario file to the relevant SDK `index.md`.
5. Read SDK-level `write-logs.md` or `consume-logs.md` only when the scenario points to it or the user asks for concrete code.
6. Do not scan unrelated SDK directories.
7. When recommending an SDK, explain why it fits and mention when it should not be used.
8. For version-sensitive installation commands, avoid inventing exact latest versions. Use package-manager commands that resolve latest versions, or use version placeholders for Maven/Gradle production examples.

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | alibabacloud-sls-sdk处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "alibabacloud-sls-sdk处理结果",
    "metadata": {
      "skill": "alibabacloud-sls-sdk-guidance",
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
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://github.com/aliyun/alibabacloud-aiops-skills/tree/master/skills/storage/sls/alibabacloud-sls-sdk-guidance |
