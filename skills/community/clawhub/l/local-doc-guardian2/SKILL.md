---
slug: "local-doc-guardian2"
name: "local-doc-guardian2"
version: "1.0.0"
displayName: "local-doc-guardian2"
summary: "手工操作效率低易出错。智能化自动处理，local doc guardian2场景简化复杂操作步骤。"
license: "Apache-2.0"
edition: "pro"
description: |-
  基于 OpenVINO 与 PP-OCRv4 在本地识别 PDF、扫描件和图片中的敏感信息，输出可审计的风险报告，并在不覆盖原文件的前提下生成脱敏副本。所有内容只在本机处理。 Use when 需要媒体处理领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。
tags:
  - 媒体处理
  - automation
tools:
  - read
  - exec
homepage: "https://skillhub.cn/skill/"
suggested_price: "19.9 CNY/per_call"
pricing_tier: "L2-进阶级"
pricing_model: "per_call"
---

# local-doc-guardian2

## 适用场景

基于 OpenVINO 与 PP-OCRv4 在本地识别 PDF、扫描件和图片中的敏感信息，输出可审计的风险报告，并在不覆盖原文件的前提下生成脱敏副本。所有内容只在本机处理。 Use when 需要媒体处理领域自动化处理、数据分析和流程编排时使用。不适用于无明确需求的模糊场景。

# Local Doc Guardian

## Quick start

Use the fixed entry point only:

```powershell
scripts\run.ps1 "C:\path\to\document.pdf" --redact
```

Do not call `client.py`, `server.py`, or model files directly.

## Workflows

### Inspect a document

```powershell
scripts\run.ps1 "C:\path\to\document.png"
```

### Inspect and create a redacted copy

```powershell
scripts\run.ps1 "C:\path\to\document.pdf" --redact
```

### Return machine-readable JSON

```powershell
scripts\run.ps1 "C:\path\to\document.pdf" --redact --format json
```

### Check or stop the resident service

```powershell
scripts\run.ps1 --health
scripts\run.ps1 --shutdown
```

### Discover capabilities and local devices

```powershell
scripts\run.ps1 --capabilities --format json
scripts\run.ps1 --devices --format json
```

`--capabilities` is a stable, machine-readable contract for Agent hosts. `--devices`
probes the installed OpenVINO runtime without loading OCR models and reports the
available local devices (for example `CPU` or `GPU`). OCR uses `AUTO` by default and
falls back to CPU when a requested plugin is unavailable.

## Interpreting the reply

The reply contains:

- `风险等级`: high, medium, low, or none.
- `发现数量`: validated findings grouped by severity and type.
- `报告路径`: Markdown and JSON reports with masked values only.
- `脱敏副本`: present only when `--redact` is requested.
- `耗时`: local processing time in milliseconds.
- `建议`: a risk-based next action for the Agent to present to the user.
- `脱敏副本 SHA-256`: an integrity digest for the newly generated artifact.
- `源文件未改动`: a post-run integrity check that the input digest is unchanged.

## Failure handling

- Exit `1`: invalid input, unsupported file, or inference failure.
- Exit `2`: local service communication failure.
- Exit `3`: first-run setup is still in progress; rerun with `--continue`.
- Never upload the input or fall back to a cloud OCR service.
- If a result is uncertain, report it as requiring manual review; do not claim a file is safe merely because no pattern matched.

## Important

- The first call creates an isolated environment and may take several minutes.
- All environments, models, caches, logs, and outputs stay under this skill directory.
- Input files are capped at 50 MiB, policy JSON at 1 MiB, and PDFs at 100 pages with per-page and aggregate render budgets.
- Pass `--min-confidence 0.0..1.0` when a workflow needs a stricter or more permissive per-request OCR threshold.
- Reports never include complete detected secrets or identity numbers.
- Redaction creates a new file and never overwrites the source.

---

## 输入格式

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| content | string | 是 | local-doc-guardian2处理的内容输入 |
| format | string | 否 | 输入格式, 可选值: json/text/markdown |
| options | object | 否 | 高级配置参数, 如输出风格、批量大小等 |

## 输出格式

```json
{
  "success": true,
  "data": {
    "result": "local-doc-guardian2处理结果",
    "metadata": {
      "skill": "local-doc-guardian2",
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
| 数据源 | 数据 | 必需 | 来自modelscope来源: https://modelscope.cn/skills/a18976231571/local-doc-guardian2 |
