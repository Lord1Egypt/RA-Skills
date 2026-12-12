---
slug: "blindbox-3d-workshop"
name: "blindbox-3d-workshop"
version: "1.0.0"
displayName: "blindbox-3d-workshop"
summary: "手工操作效率低易出错。智能化自动处理，blindbox 3d workshop场景简化复杂操作步骤。"
license: "Apache-2.0"
edition: "pro"
description: |-
  在 Intel AI PC 上纯本地运行的 3D 虚拟盲盒生成器。选择主题或上传草图，本地 Hunyuan3D-2mini 生成独一无二的 3D 角色模型（GLB），Kokoro-82M 合成角色自我介绍语音，U2Netp 预处理草图抠图。零 API 成本、断网可用、数据不出本机。 Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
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

# blindbox-3d-workshop

## 适用场景

在 Intel AI PC 上纯本地运行的 3D 虚拟盲盒生成器。选择主题或上传草图，本地 Hunyuan3D-2mini 生成独一无二的 3D 角色模型（GLB），Kokoro-82M 合成角色自我介绍语音，U2Netp 预处理草图抠图。零 API 成本、断网可用、数据不出本机。 Use when 需要其他领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

关键词：blindbox, 3d, workshop

# Blindbox 3D Workshop

Fast CLI to create unique 3D blind box characters on local Intel AI PC.

## Quick start

```powershell
& "C:\Users\john\.workbuddy\skills\blindbox-3d-workshop\run.ps1" -Command open -Theme cyberpunk
& "C:\Users\john\.workbuddy\skills\blindbox-3d-workshop\run.ps1" -Command open -Theme xianxia
& "C:\Users\john\.workbuddy\skills\blindbox-3d-workshop\run.ps1" -Command open -Theme pet -Sketch "D:\paint\cat.png"
```

## Model + setup

Download models on first run (~6.4GB total):

- Hunyuan3D-2mini (shape + texture): ~6GB
- Kokoro-82M v1.1-zh ONNX: ~350MB
- U2Netp ONNX: ~176MB

Default model dir is `models/` if none is set.

## Useful flags

- `-Command open` (open a blind box)
- `-Theme cyberpunk|xianxia|pet|space|dark|custom:<keyword>` (select theme)
- `-Sketch <path>` (image-to-3D from sketch)
- `-Preview` (character card only, no 3D model)
- `-Seed <int>` (fixed random seed)

## Config

Optional config file: `$HOME/.blindbox/config.json`

```json
{ "default_theme": "cyberpunk" }
```

Optional services:
- `BLINDBOX_MODELS_DIR` for custom model directory
- `BLINDBOX_OUTPUT_DIR` for custom output directory

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | blindbox-3d-workshop处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "blindbox-3d-workshop处理结果",
    "metadata": {
      "skill": "blindbox-3d-workshop",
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
| 数据源 | 数据 | 必需 | 由运行环境提供 |
