# 选定历史安全状态报告（MVP3，未发布）

英文正本：[security-report.md](security-report.md)。

`vmware-harden report security` 与 MCP `get_security_posture_report` 只投影明确
选定的既有 Twin 快照、target 和资产清单。新路径以只读 DuckDB 连接执行 SELECT，
不扫描、不执行规则、不迁移数据库、不跟随报告中的文件引用、不修复系统。
既有 `report`、`report care`、scan 保留原行为。

```sh
vmware-harden report security --db /absolute/path/twin.duckdb \
  --snapshot '<已记录快照ID>' --target '<已记录target>' \
  --asset-id '<准确存储的node ID>' --format json
```

每项资产重复 `--asset-id`，从既有原件复制 ID，不从名称推断。不会自动选 latest。
`--before '<较早快照ID>'` 使用同一明确清单比较；`--evaluated-at
'2026-12-28T12:00:00Z'` 固定带时区的报告时刻，默认现在；
`--max-age-hours 168` 为正整数新鲜度阈值。输入/读取失败退出2；证据未知正常返回
报告，并非合规门。JSON 与 `--format text` 字段相同，后者多标题和缩进。

MCP 必填 `snapshot_id`、`target`、`asset_ids`，可选 `before_snapshot_id`、
`evaluated_at`、`max_age_hours`、`source_reports`、`context_evidence`。
只读服务既有配置的 Twin，无调用方文件路径参数。沿用 Policy、审计与角色门；
本地报告沿 Harden 既有 `local` Policy environment，源 target 名为生产环境亦如此。仅新报告入口以内调用范围按明确快照target核受限
角色，不要求实时AIops profile；返回/异常即恢复范围。scan/default target仍沿旧解析，
报告body继续拒绝与snapshot实际target不符。已知Policy/预算拒绝走消毒的SDK失败帧，
原单条denied/budget审计边界保留。

## 结论范围

- `scope: historical_selected_snapshot`、`current_effective: unknown`；保留报告
  UTC、记录起止时间/基准/新鲜度、来源定位和准确ID摘要。显示字段消毒并可能裁短，
  摘要取完整ID；摘要只标识所选 Twin 中的记录，不充当 vCenter/IdP 权威身份。
- `selected_coverage` 分母为显式资产清单；缺资产是未观察，非已删除、修好或不适用。
  `snapshot_coverage` 为整个快照已记录 outcomes，非完整基线规则全集。旧 helper
  从可变最新 nodes.attrs 推出的未测摘要置 null；选定资产用历史 node_state/hash。
- 单资产基线 pass/fail 要求完成采集、范围明确、历史 hash 完整、UTC 明确、唯一
  evaluated outcome、规则指纹和 judged-node 记录。拒绝/失败、缺字段、旧证据、
  错误类型和无目标各给 unknown/原因。历史基线版本/成熟度未持久化，继续未知，
  不用当前定义补历史。
- 暴露、缓解、补丁、基线四事实独立。基线通过不证明缓解生效或补丁已运行。
  持久化公告发现单列历史记录；当前目录另列日期和覆盖。无发现不能恢复未记录的
  fixed/not_affected/not_applicable 公告子类型。
- 旧 care 结论保留于 `original_care` 并标来源。新比较需提供的对象身份、规则指纹、
  有序且新鲜的 UTC 窗口同值；否则 unknown。复用 node ID、缺资产、规则变化或
  裁短ID歧义均不推出已修复。可比声明仅为 `resolved_in_provided_history`、
  `new_in_provided_history` 或 `persistent_in_provided_history`，当前仍未知。

## 可选历史来源与上下文

CLI `--sources /absolute/path/sources.json` 接 JSON 列表（最多1MiB），MCP
`source_reports` 直接接列表；重复 JSON 键、未知 schema 字段和错误类型拒绝或
记 unknown。完整合成 schema 示例见英文正本，带占位值，不能直接作为平台证据。

来源 schema_version=1、kind=security_report_evidence，含 source_id、target、
snapshot_id、observed_at_utc、assets。每资产含 asset_id、准确历史 state_hash、
identity 和 not_applicable_rules。身份为 vcenter_instance_uuid、entity_type、
entity_id；VM 另需 vm_instance_uuid，BIOS UUID 不足。identity 可为 null 表未知。
来源 UTC 要在选定已完成快照窗口内，target/快照/资产/hash 均需准确绑定。
声明的typed身份须兼容已记录collector类型：当前host→HostSystem、vm→VirtualMachine、
datastore→Datastore；矛盾或无法关联的类型保持unknown。

不适用规则含 baseline_id、rule_id、rule_fingerprint、basis、evidence_ref。
basis 仅四种：platform_outside_rule_applicability、object_kind_outside_rule_applicability、
version_outside_rule_applicability、explicit_source_applicability。指纹和来源定位必需，
与发现冲突、重复来源绑定继续未知。缺目标/数据不能推出不适用。这些声明保留
`provided_unverified_historical`，不认证提供者或生成当前生效信任。

CLI `--context /absolute/path/context.json` / MCP `context_evidence` 接 MVP1
`deployment_security_report`、MVP2 `permission_exposure_report` v1 导出列表。
只投影选定类型字段；序列化 verified/effective、进程标识或引用不恢复内存能力。
权限 target 不符为 unknown；不会将 MoID 猜配为旧 Twin node ID，资产关联仍未知。
不打开任何引用文件。

## 验证与来源缺口

本地合成回归覆盖 pass/fail、缺字段/拒绝、旧快照/无目标、明确不适用、身份/指纹/
时间不一致、四事实独立、只读摘要、CLI/MCP 及 Policy 拒绝/审计。工程回归、
独立审核与原生 Windows 验收分列。历史权威对象身份、历史基线版本/成熟度及
逐资产公告非受影响子类型的来源生产留后续缺口，本次不新增 collector/迁移。
原生/真实快照与模型解读须取得各自实际证据后再署结论。
