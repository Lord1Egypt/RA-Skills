# 示例报告（占位数据，非真实发现）

> 本文件仅展示输出结构。所有路径、分数、指纹均为占位符，不代表任何真实环境。

## 表格输出示例

```text
🔐 OpenClaw Security Guard v1.2.2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 Security Score: 72/100 ⚠️

🔴 CRITICAL
  • Gateway exposed to all network interfaces
    Recommendation: Change bind to 'loopback' ...

⚠️  MEDIUM
  • 配置文件权限过宽
    Recommendation: chmod 600 ~/.openclaw/openclaw.json

📈 Summary
  Critical: 1  High: 0  Medium: 1  Low: 0  Info: 5  Incomplete: 0
```

## JSON 输出示例

```json
{
  "version": "1.2.2",
  "score": 72,
  "rating": "warning",
  "summary": {
    "critical": 1, "high": 0, "medium": 1, "low": 0,
    "info": 5, "incomplete": 0
  },
  "findings": [
    {
      "id": "CFG001",
      "severity": "critical",
      "title": "Gateway exposed to all network interfaces",
      "recommendation": "Change bind to 'loopback' ...",
      "incomplete": false
    }
  ],
  "timestamp": "2026-01-01T00:00:00"
}
```

## 密钥扫描条目示例

```json
{
  "id": "SEC011",
  "name": "阿里云 AccessKey ID",
  "file": "<示例路径>",
  "line": 12,
  "severity": "critical",
  "matched": "LTAI********************",
  "fingerprint": "sha256:<12位占位指纹>",
  "matched_length": 24
}
```

注意输出中没有完整密钥值；`fingerprint` 仅用于在多次扫描间定位同一条目。
