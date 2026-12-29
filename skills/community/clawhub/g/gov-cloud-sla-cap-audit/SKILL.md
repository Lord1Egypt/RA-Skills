---
name: gov-cloud-sla-cap-audit
display_name: "政务云容量80%五日扩容/内存不复用与SLA冲突对账审计器"
version: "1.0.0"
description: "审计政务云资源池的vCPU、1:1物理内存不复用、分级存储IOPS、带宽与主机安全台数利用水位，>=80%自动签发5个自然日扩容工单并测算20%突发弹性及重保1小时五合一联动扩容方案；同时逐条比对技术SLA条款与绩效KPI条款的数值与动作边界冲突，生成从严兜底统一承诺表。"
description_zh: "覆盖政务云资源容量80%警戒5日扩容、内存1:1独占不复用红线、20%短期突发、重保1小时五合一扩容与技术SLA/绩效KPI双口径从严兜底对账。"
---
# 政务云容量 80% 五日扩容 / 内存 1:1 不复用监控与 SLA/KPI 冲突对账审计器

本技能仅基于用户提供的脱敏资源配额 JSON 与条款参数执行确定性核算，不联网、不读取任何账号凭据，也不替代正式合同法律评审或第三方测评报告。涉及标书未明确的扩张目标水位（默认 `70%`）或演练峰值，已在输出中标注为拟议参数。

## 适用场景

1. **云平台容量与红线审计**：核对 `vcpu`、`ram`、`storage_normal`、`storage_high_iops`、`bandwidth`、`host_security_agents` 配额表，拦截内存超分/跨租户复用，对 `≥80%` 资源池签发 **5 个自然日**（非工作日）扩容工单。
2. **短期突发与重保 1 小时扩容规划**：核算原有总量 `20%` 短期突发上限，并按重点保障期“vCPU + 1:1内存 + 带宽 + 基础软件 + 主机安全五项能力”输出 1 小时主动扩容闭环清单。
3. **招标技术 SLA 与绩效 KPI 冲突排雷**：自动比对同一指标在技术条款与合同绩效验收条款中的数值、动作范围和单边缺失项，按“从严兜底”（可用性/响应率取更高，时限/事件数取更低）输出统一承诺表，并精确换算年/季/月最大允许停机分钟数。

## 快速执行

在目录 `D:\AIProj\Baidu\付费技能工厂\04_gov_cloud_sla_cap_audit` 下运行：

```bash
# 运行内置脱敏演练数据（Markdown 报告）
python -X utf8 engine.py --demo --format md

# 输出结构化 JSON 供 CI/Agent 调用
python -X utf8 engine.py --demo --format json

# 审计指定 JSON 文件并固定工单基准日期
python -X utf8 engine.py --input data.json --as-of 2026-12-23 --format md

# 严格门禁模式（存在内存超分红线违规或 SLA 数值冲突时返回退出码 2）
python -X utf8 engine.py --input data.json --format json --strict-exit
```

## 输入 JSON 规范

```json
{
  "project_tag": "GOV-CLOUD-PROJ-01",
  "as_of": "2026-12-23",
  "major_event_mode": true,
  "major_event_name": "重点活动重保窗口",
  "major_event_scale_sla_minutes": 45,
  "major_event_notify_buyer_immediately": true,
  "major_event_public_ops_banned": true,
  "target_post_expansion_pct": "70",
  "pools": [
    {
      "pool_id": "POOL-RAM-01",
      "name": "x86平台云主机内存",
      "type": "ram",
      "unit": "GB",
      "total": 3088,
      "allocated": 2560,
      "physical_backed": 2560,
      "virtual_allocated": 2560,
      "overcommit_ratio": "1.0",
      "cross_tenant_reuse_enabled": false,
      "requested_burst": 500,
      "major_event_peak_needed": 2950
    }
  ],
  "technical_sla_clauses": [
    {
      "metric_key": "availability_pct",
      "label": "云服务可用性",
      "direction": "higher_is_better",
      "unit": "%",
      "value": "99.99",
      "clause_ref": "五-(一)-1.2.10.3",
      "scope": "云主机服务全年持续可用性"
    }
  ],
  "performance_kpi_clauses": [
    {
      "metric_key": "availability_pct",
      "label": "云服务可用性",
      "direction": "higher_is_better",
      "unit": "%",
      "value": "99.9",
      "clause_ref": "八-1(1)",
      "scope": "项目绩效验收可用性底线"
    }
  ]
}
```

## 核心校验规则

- **内存 1:1 不复用红线**：`ram` 资源池只要满足 `virtual_allocated > physical_backed`、`allocated > total`、`overcommit_ratio > 1` 或 `cross_tenant_reuse_enabled == true` 之一，即便利用率低于 80%，也直接判为 `CRITICAL` (`RAM_OVERCOMMIT_FORBIDDEN`)。
- **≥80% 触发 5 个自然日扩容**：原条款表述为“超过 80%”，本引擎按从严兜底口径在 `≥80%` 即生成工单并加 5 个日历日计算截止日期；`≥95%` 升级为 `CRITICAL`。
- **20% 短期突发上限**：`requested_burst > total × 20%` 时发出 `BURST_EXCEEDS_20PCT_LIMIT` 告警，提示走正式扩容变更。
- **SLA / KPI 双口径对账**：识别 `VALUE_CONFLICT`、`SCOPE_MISMATCH`、`TECH_ONLY`、`KPI_ONLY` 与 `ALIGNED`，并对“到场定位”vs“完成定位排除”出具跨条款动作边界提示。
