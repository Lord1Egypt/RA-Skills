---
slug: "ming-doc-intel"
name: "ming-doc-intel"
version: "1.0.0"
displayName: "ming-doc-intel"
summary: "工作流程缺乏自动化。流程自动化改造，ming doc intel场景支持多场景自动化处理。"
license: "Apache-2.0"
edition: "pro"
description: |-
  ming-doc-intel 是运行在英特尔 AI PC 上的本地文档情报 Skill：把任意本地文档离线生成「事实蓝卡/解释绿卡/风险黄卡/行动红卡」四色知识报告，数据不出机。创意源自「明朝内阁」八官署协作：解析、安全审查、事实抽取、推理、风险、行动拆解，对外收敛为单一可被 Qoder 稳定调用的 Skill。采用 OpenVINO 量化的 Qwen3-4B-int4 在 Intel GP... Use when 需要Skills管理领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - Skills管理
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# ming-doc-intel

关键词：ming, doc, intel

## 适用场景

ming-doc-intel 是运行在英特尔 AI PC 上的本地文档情报 Skill：把任意本地文档离线生成「事实蓝卡/解释绿卡/风险黄卡/行动红卡」四色知识报告，数据不出机。创意源自「明朝内阁」八官署协作：解析、安全审查、事实抽取、推理、风险、行动拆解，对外收敛为单一可被 Qoder 稳定调用的 Skill。采用 OpenVINO 量化的 Qwen3-4B-int4 在 Intel GP... Use when 需要Skills管理领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# ming-doc-intel · 本地文档情报四色卡片生成

将一份本地文档，经「明朝内阁式」八官署流水线，收敛为一份结构化知识报告：
📘 事实蓝卡（核心事实） · 📗 解释绿卡（推理/背景） · 📒 风险黄卡（合规/风险） ·
📕 行动红卡（可执行下一步）。

## 为什么是单一 Skill

Qoder 只看到一个干净、稳定、可描述的 `ming-doc-intel` Skill；八官署是 Skill
**服务端内部流水线**，对外不可见。这样保证被 IDE 稳定调用、嵌入真实工作流。

## 八官署 → 内部模块

| 官署 | 角色 | 实现 |
|------|------|------|
| 指挥使 | 编排主服务 | `server.py` FastAPI |
| 锦衣卫 | 安全扫描拦截 | `offices.py:JinYiWei` 本地正则/敏感字段 |
| 密卷房 | 文档解析 | `offices.py:MiJuanFang` 多格式→纯文本 |
| 通政司 | 事实提取 | LLM 通道一 → 蓝卡 |
| 监察院 | 合规/逻辑 | LLM 通道二 → 绿卡 + 黄卡 |
| 丞相府 | 决策建议 | LLM 通道三 → 红卡 |
| 太史阁 | 检索/缓存 | 本地 SQLite + 轻量索引 |
| 军机处 | 任务拆解 | 红卡 → GTD 任务列表 |

## 调用方式

```bash
# 启动服务端（Intel AI PC，OpenVINO 加速）
bash scripts/start_server.sh

# 客户端调用
python scripts/client.py --input contract.pdf
python scripts/client.py --text "粘贴的文档内容…"
```

## 部署约束（比赛硬要求）

- 推理主路径 **OpenVINO**（Qwen3-4B-int4，Intel GPU/NPU 加速）。
- 降级路径：Intel 机不可用时回退到局域网内「知易」Genie 推理服务
  （`ZHIYI_GENIE_URL`，默认 `http://192.168.1.50:8910`，数据仍不出域）。
- **禁止任何云端 LLM / embedding 默认调用**。

详见 `README.md` 与 `REFERENCE.md`。

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | ming-doc-intel处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "ming-doc-intel处理结果",
    "metadata": {
      "skill": "ming-doc-intel",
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