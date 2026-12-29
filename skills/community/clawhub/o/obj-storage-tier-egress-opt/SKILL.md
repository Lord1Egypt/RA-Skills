---
name: obj-storage-tier-egress-opt
display_name: "多云对象存储分层（Standard/IA/Archive）生命周期策略与跨区回源流量成本优化器"
version: "1.0.0"
description: "Compare single-transition lifecycle rules, retrieval charges and cross-region costs by object cohort."
description_zh: "按对象大小和访问日龄计算冷层盈亏、最优转入日与稳态节省，排查跨区复制、上传残片和历史版本。"
---
# 使用示例

在仓库根目录运行。将下方 JSON 保存为目标目录内的 input.json 即可复算。

```text
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input 168_obj_storage_tier_egress_opt/input.json --format json --strict-exit
```

--demo 与 --input 二选一，--format 为 md（默认）或 json，-h / --help 显示帮助。
输入错误返回 1，成功返回 0。启用 --strict-exit 时存在 CRITICAL 返回 2（内置演示），仅 WARNING 仍返回 0。

```json
{
  "buckets": [{
    "id": "cloud-B",
    "rates": {
      "Standard": {"storage":"0.12","put_1000":0,"retrieval":0},
      "IA": {"storage":"0.06","put_1000":"0.01","retrieval":"0.02"},
      "Archive": {"storage":"0.02","put_1000":"0.03","retrieval":"0.06"},
      "DeepArchive": {"storage":"0.01","put_1000":"0.05","retrieval":"0.12"}
    },
    "bins": [{
      "id":"logs","size_kb":1048576,"monthly_objects":1000,"life_days":365,
      "reads":[{"day":6,"per_object":4}],
      "current":{"tier":"Standard","day":0}
    }],
    "origin_gb":0,"replica_gb":0,"replicas":0,"egress_rate":0,
    "multipart_gb":0,"oldest_days":0,"versions_gb":0,"version_limit_days":null
  }]
}
```

本例第 7 日转 DeepArchive，现行月费 1460，优化后 147.38333333，年省 15751.4，退出 0。

## 输入约定

UTF-8 JSON，所有字段如例必填，不接受额外字段和重复键。费率、阈值和建议均为**拟议 / PENDING_POLICY_PARAM**，示例为虚构数据。
所有数值非负且小于 10 的 12 次方，支持 JSON 数字或普通十进制字符串，最多 12 位小数，字符串整数部分最多 12 位。
JSON 数字的 Decimal 指数须在 -12 至 12。禁止布尔、非有限值。日、份数、对象数和 KB 均为整数。
buckets、桶内 bins 均为非空数组，id 在各自数组内唯一，区分大小写。仅用脱敏代号，首位英文字母，其后字母、数字、下划线或短横线，共至多 32 位，禁用 NaN、Inf、Infinity（忽略大小写）。

- 每个云桶独立提供 rates 的四层单价，统一币种。storage 每 GB 月，put_1000 每千次转入请求，retrieval 每 GB 取回。Standard 后两项必须为 0。
- 每个 bin 是一组可单独执行策略的对象，size_kb 单体大小、monthly_objects 月新增数、life_days 寿命均为正。1 GB = 1048576 KB。
- reads 按 day 严格升序，可为空。per_object 为当日单对象预期完整读取次数，正数，可含小数。未列日无读取。
- current.tier 取 rates 中的键，day 为首次转入日。Standard 表示全程标准层，day 必须为 0。所有日龄从 0 起且小于寿命，转入当天先转后读。
- origin_gb 为月跨区回源总量，replica_gb 为每份月跨区复制量，replicas 为复制份数（有复制量时须正），egress_rate 为统一每 GB 单价。两种流量不得重复统计。
- multipart_gb 为未完成上传月均占用，oldest_days 为最老残片日龄，无残片时填 0。versions_gb 为历史版本月均占用，version_limit_days 为正整数或 null（无限期）。

## 规则与边界

按稳定月新增量推算稳态费用，每月 30 天，年按 12 月。每组最多从 Standard 转入一个冷层一次，也可不转。
设总实际容量 G，转入日 d，余寿 L，按单体计费下限补齐后的总容量 B，冷层最低天数 M。
存储费为 (G × 标准价 × d + B × 冷层价 × L) / 30，早删费为 B × 冷层价 × max(0, M − L) / 30。
转入费为对象数 × put_1000 / 1000，取回费为 G × 转入日起累计读取次数 × retrieval。
以 30 倍未舍入费用比较。分段线性区间只需检查首末日、每个访问日及次日、最低期限折点。最晚不亏日从右向左定位后在区间内二分，更早日期也可能亏损。
层内同价选最早日，全局同价优先保留当前，否则按示例层级顺序。

|拟议 / PENDING_POLICY_PARAM 条件|结果|
|---|---|
|Standard、IA、Archive、DeepArchive 最短期分别 0、30、90、180 天|不足补差，等于或超过不补。当前补差费为正触发 EARLY_DELETE|
|仅 IA 设 128 KB 下限|当前 IA 小于下限触发 IA_PADDING，容量倍数 ≥10 为 CRITICAL，其余 WARNING。10 KB 按 12.8 倍容量计费，非总价倍数|
|跨区费 = (回源量 + 每份复制量 × 份数) × 单价|大于 0 触发 CROSS_REGION|
|残片占用 >0 且日龄 ≥7|MULTIPART|
|历史版本占用 >0 且无限期|UNBOUNDED_VERSIONS|

其余告警均为 WARNING。残片和历史版本按 Standard 月费估算，与跨区费一起计入两方案，不假定可删除或节省。
未模拟串联迁移、恢复等待、阶梯折扣、目标副本存储及一次性存量改造。仅作成本测算辅助工具，不构成最终审计结论。请复核合同费率、恢复时延与保留义务。

## JSON 输出

数值均为普通十进制字符串，金额 ROUND_HALF_UP 至 8 位，倍数至 6 位，去尾零。合计独立舍入。

- 根含 title、policy、disclaimer、buckets、alerts、current_monthly、optimal_monthly、monthly_savings、annual_savings（现行月费、最优月费、月省、年省）。
- buckets[] 含 id、bins、transfer_gb、egress、multipart、versions（流量及三项月费）、current_monthly、optimal_monthly。
- bins[] 含 id、current、optimal、alternatives（四层各自最优方案数组）、monthly_savings、annual_savings。
- 方案含 tier、day、billed_kb、padding_ratio、short_days（层、转入日、单体计费量、容量倍数、欠缺天数），storage、penalty、transition、retrieval、total（四项月费与总计），vs_standard（lower/equal/higher）。仅 alternatives 元素另含 latest_nonloss_day（相对全程 Standard 最晚不亏日，无解为 null）。
- alerts[] 含 bucket、bin_id（桶级为 null）、level、code、message。

## 资源索引

- engine.py 提供离线计算、演示及中文 Markdown 报告。
- test_engine.py 提供标准库单元测试、文档复算与 CLI 进程验证。
