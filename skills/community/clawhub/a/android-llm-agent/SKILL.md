---
slug: "android-llm-agent"
name: "android-llm-agent"
version: "1.0.0"
displayName: "android-llm-agent"
summary: "手工操作效率低易出错。智能化自动处理，android llm agent场景提供专业能力支持。"
license: "Apache-2.0"
edition: "pro"
description: |-
  AMap Android LLM 代理 SDK 技能是一套专为 AI IDE 设计的 AI 编程技能包。它将 AMap LLM Agent SDK for Android 的官方文档、最佳实践和代码模板集成到结构化技能文件中，使 Cursor、Claude 和 Cline 等 AI 编码工具能够使用。 Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 开发工具
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# android-llm-agent

## 适用场景

AMap Android LLM 代理 SDK 技能是一套专为 AI IDE 设计的 AI 编程技能包。它将 AMap LLM Agent SDK for Android 的官方文档、最佳实践和代码模板集成到结构化技能文件中，使 Cursor、Claude 和 Cline 等 AI 编码工具能够使用。 Use when 需要开发工具领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# AMap LLM Agent SDK Skills

AMap LLM Agent SDK 是高德地图 AI 智能助手 SDK，支持自然语言交互的地图导航服务。

## 触发词

- "接入LLM Agent SDK"、"集成AI助手"、"接入Agent"
- "连接高德APP"、"配置LinkClient"

## 目录结构

```
amap-llm-agent/
├── SKILL.md                    # 本文件 - 入口索引
├── api/                        # API 使用指南
│   ├── quick-start.md          # 快速接入（3步完成）
│   ├── agent-query.md          # 发送 AI 查询
│   ├── query-result.md         # 处理查询结果
│   ├── link-client.md          # LinkClient 与高德APP通信
│   ├── transport-mode.md       # 切换导航模式
│   ├── logger.md               # 日志配置
│   └── lifecycle.md            # 生命周期管理
└── references/                 # 参考资料
    ├── voice-commands.md       # 支持的语音指令
    ├── troubleshooting.md      # 常见问题诊断
    └── core-classes.md         # 核心类说明
```

## 快速导航

| 需求 | 参考文档 |
|-----|---------|
| 首次接入 SDK | [api/quick-start.md](api/quick-start.md) |
| 发送语音/文字查询 | [api/agent-query.md](api/agent-query.md) |
| 处理 AI 返回结果 | [api/query-result.md](api/query-result.md) |
| 与高德 APP 联动 | [api/link-client.md](api/link-client.md) |
| 切换驾车/骑行/步行 | [api/transport-mode.md](api/transport-mode.md) |
| 查看支持的语音指令 | [references/voice-commands.md](references/voice-commands.md) |
| 排查问题 | [references/troubleshooting.md](references/troubleshooting.md) |

## 依赖版本

```gradle
// LLM Agent SDK
implementation 'com.amap.lbs.client:amap-agent:1.1.41'

// 导航 SDK（必须）
implementation 'com.amap.api:navi-3dmap:latest.integration'

// 定位 SDK（必须，用于实时位置更新）
implementation 'com.amap.api:location:latest.integration'
```

> ⚠️ **注意**：如果 Agent SDK 或导航 SDK 依赖有问题（如无法下载、版本冲突等），请联系高德相关同学获取依赖包。

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | android-llm-agent处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "android-llm-agent处理结果",
    "metadata": {
      "skill": "android-llm-agent",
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
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://github.com/amap-demo/amap-sdk-skills/tree/main/android-llm-agent |
