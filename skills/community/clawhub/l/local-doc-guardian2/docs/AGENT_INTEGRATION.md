# Agent 宿主接入契约

这份文件把外发密盾接入办公 Agent 的最小闭环固定下来。QwenWork、WorkBuddy、TRAE Work 和豆包办公只需要具备“调用本地 PowerShell 命令并解析 JSON”的工具能力，就可以复用同一入口。

## 宿主发现

```powershell
scripts\run.ps1 --capabilities --format json
scripts\run.ps1 --devices --format json
```

`--capabilities` 返回 `schema_version`、`input_contract`、`output_contract` 和 `downstream_actions`。宿主可以据此生成工具描述，不需要读取 Python 源码。`--devices` 只读取 OpenVINO 插件信息，不读取用户文件。

## 标准工具调用

```powershell
scripts\run.ps1 "C:\path\to\document.pdf" --redact --format json
```

宿主应把 JSON 中的 `risk.recommended_action` 作为下一步提示，把 `report_markdown` 和 `redacted_output` 作为可点击产物，把 `findings` 交给审批或摘要 Skill。敏感原文只保留在本机处理链路中；报告中的值是掩码值。

## 四类宿主的映射

| 宿主 | 工具名称建议 | 下一步 Skill |
| --- | --- | --- |
| QwenWork | `local_doc_guardian_scan` | 审批 / 归档 |
| WorkBuddy | `check_external_document` | 摘要 / 通知 |
| TRAE Work | `scan_and_redact_local_file` | 版本化交付 |
| 豆包办公 | `检查文件外发风险` | 人工复核 |

这些名称只影响宿主展示，命令和 JSON 契约保持一致。现场录屏应至少展示一次“自然语言请求 → 固定入口 → JSON → 脱敏副本 → 下游动作”。

## 现场验收脚本

```powershell
scripts\run.ps1 --capabilities --format json > .runtime\outputs\capabilities.json
scripts\run.ps1 --devices --format json > .runtime\outputs\devices.json
scripts\run.ps1 examples\sample-sensitive.pdf --redact --format json > .runtime\outputs\demo-result.json
```

验收点：`risk.level`、`risk.recommended_action`、`report_markdown`、`redacted_output`、`redacted_sha256`、`source_unchanged` 均存在；第二次调用复用常驻服务。

## Intel 设备证据采集

在参赛 Intel Core Ultra 机器上运行：

```powershell
scripts\collect-field-evidence.ps1 -Runs 3
```

脚本会把设备探测、图片基准、PDF 基准和采集清单写入 `.runtime\field-evidence`，现场直接把该目录加入演示素材。

## 下游 Skill 串联

把扫描结果交给审批/归档 Skill：

```powershell
scripts\consume-result.ps1 .runtime\outputs\demo-result.json
```

它会根据风险等级输出 `BLOCK_EXTERNAL_SEND`、`REQUIRE_HUMAN_REVIEW` 或 `ALLOW_AFTER_REVIEW`，并携带报告、脱敏副本和哈希。这是现场展示“一个 Skill 被另一个 Skill 消费”的最小可复现链路。
