---
name: dr-rto-rpo-backup-audit
display_name: "政企灾备体系 RTO/RPO 达标核验、3-2-1 备份介质隔离与定时备份容量测算器"
version: "1.0.0"
description: "Audit drill RTO/RPO, backup isolation and restore success, and size retained backups offline."
description_zh: "按业务等级复核灾备演练、介质隔离与恢复通过率，估算全量和增量备份容量。"
---
# 政企灾备体系 RTO/RPO 达标核验、3-2-1 备份介质隔离与定时备份容量测算器

用于灾备方案评审、演练复盘和备份扩容测算。仅供辅助核验，不构成最终审计结论。
全部等级目标、时效、隔离及验证率阈值均为**拟议 / PENDING_POLICY_PARAM**，须按项目复核。

## 调用

在仓库根目录使用 Python 3.10+ 标准库。将下例保存为 input.json。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md` 默认 json。
`-h` 或 `--help` 显示帮助。无效参数、文件或数据返回 1，错误写入 stderr。
有效输入默认返回 0，加 `--strict-exit` 后仅 CRITICAL 返回 2，仍输出完整报告。
演示含正常、预警和严重三种系统。上面三条命令的退出码依次为 2、0、0。

## 输入示例

```json
{
  "as_of": "2026-12-31",
  "tiers": {"T1": {"rto_min": 30, "rpo_min": 5}},
  "systems": [{
    "id": "Core", "tier": "T1",
    "drill": {"date": "2026-12-01", "rto_min": 30, "rpo_min": 5},
    "copies": [
      {"id":"A","media":"disk","offsite":false,"air_gapped":false,"immutable":false},
      {"id":"B","media":"disk","offsite":false,"air_gapped":false,"immutable":false},
      {"id":"C","media":"tape","offsite":true,"air_gapped":false,"immutable":true}
    ],
    "restore_attempts": 20, "restore_passed": 19,
    "plan": {
      "base_gb": 1000, "daily_change_rate": "0.05",
      "full_cycles": 2, "incremental_cycles": 12,
      "compression_ratio": "0.6", "growth_margin": "0.2"
    }
  }]
}
```

示例返回 OK，距核验日 30 天，恢复通过率 0.950000，原始容量 2600.00 GB，总需求 1872.00 GB。

## 输入约束

UTF-8 JSON，可含 BOM。示例所列字段全部必填，禁止重复键及额外字段。
数值可用 JSON 数字或普通十进制字符串。整数部分为 1 至 9 位 ASCII 数字，可选小数点后须有 1 至 6 位数字。
通用范围为 [0, 999999999.999999]，另须满足下表各字段限制。允许零的字段也接受负零。
字符串可含前导零，计入整数位数。不接受正号、字符串内空白、指数、非有限值或布尔值。
恢复次数和保留份数须为整数值，上限为 999999999，可带全零小数部分。
数值字段超出范围或精度时，错误信息包含该字段名。
标识区分大小写，首位英文字母，后接至多 31 个英文字母、数字、下划线或短横线。

|位置|字段及含义|
|---|---|
|根|as_of 核验日，tiers 非空等级映射，systems 非空系统数组|
|tiers 的每个等级标识|rto_min 恢复时间上限、rpo_min 可容忍数据丢失时间窗，均为分钟，允许零|
|systems 每项|id 全局唯一标识，tier 引用等级标识，drill 最近演练，copies 副本数组（可空），restore_attempts 恢复尝试次数，restore_passed 通过次数不得超过尝试次数，plan 容量方案|
|drill|null 表示无记录，否则 date 为演练日，rto_min、rpo_min 为实测分钟。日期均为 YYYY-MM-DD，演练日不得晚于核验日|
|copies 每项|id 在系统内唯一，media 限 disk（磁盘）、tape（磁带）、optical（光盘）、flash（闪存）。offsite 异地、air_gapped 气隙隔离、immutable 不可变均须为 JSON 布尔值|
|plan|base_gb 正基准容量，daily_change_rate 日变化比例及 growth_margin 增长余量均在 [0,1]，compression_ratio 为压缩后大小除以原始大小，范围 (0,1]。full_cycles 为保留全量份数（至少 1），incremental_cycles 为所有周期合计保留的每日增量份数（可为 0）|

## 判定边界（拟议 / PENDING_POLICY_PARAM）

|检查|通过|WARN|CRITICAL 及告警码|
|---|---|---|---|
|RTO、RPO 分别判定|实测 ≤ 对应目标|无|超过目标分别报 RTO、RPO|
|核验日减演练日|≤180 天|181 至 365 天 STALE|超过 365 天 STALE，缺记录 NO_DRILL 并跳过实测比较|
|3-2-1 分项核验|总份数 ≥3，介质去重 ≥2，满足 immutable 且（offsite 或 air_gapped）的同一份记录 ≥1|无|各项不足分别报 COPIES、MEDIA、ISOLATION|
|恢复验证|有尝试且通过次数 ≥ 尝试次数 × 0.95|无|低于下限 RESTORE_RATE，零尝试 NO_RESTORE|

每份独立可恢复数据计一次，可含生产原件。由提交方确认物理独立性、不可变性及恢复统计窗口。
只审查结构化数据，无法验证实际介质、日志或业务连续性。过期演练仍比较实测值。

单套保留链原始 GB = base_gb × (full_cycles + daily_change_rate × incremental_cycles)。
需求 GB = 原始 GB × compression_ratio × (1 + growth_margin)。
按固定基准和日增量估算，不自动按副本数放大，未计去重、冗余及元数据开销。
Decimal 采用 ROUND_HALF_UP，容量保留两位，跨系统先合计未舍入需求再舍入。通过率展示六位，判定使用精确乘积。

## 输出

JSON 数值均为普通十进制字符串。Markdown 展示同一核验结果及风险提示。
两种格式中，计数和天数均显示为整数，目标及实测分钟数去掉小数末尾的零和多余的小数点，零统一显示为 `0`。
容量固定两位小数，实测恢复通过率固定六位小数，下限显示为 `0.95`。Markdown 用 `—` 表示缺失的实测分钟数或通过率。

|位置|字段|
|---|---|
|根|title 标题，policy 拟议标记，disclaimer 免责声明，as_of 核验日，warn_days、critical_days 时效阈值，min_copies、min_media、min_isolated 三项下限，min_restore_rate 通过率下限，status 取最高级 CRITICAL、WARN 或无告警 OK，total_required_gb 总需求，systems 按输入顺序排列|
|systems 每项|id、tier，target_rto_min、target_rpo_min 等级目标，drill，copy_count、media_count、isolated_count 三项实计，restore_attempts、restore_passed、restore_rate（零尝试为 null），raw_gb 原始容量，required_gb 需求，alerts 告警数组（无风险为空）|
|drill|null 或含 date、age_days 相距天数、rto_min 和 rpo_min 实测值的对象|
|alerts 每项|level 为 WARN 或 CRITICAL，code 见边界表，message 为中文说明|
