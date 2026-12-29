---
name: dist-lock-ttl-gc-fencing
display_name: "分布式锁（Redis/etcd/ZK）租约 TTL、GC 停顿安全裕度与 Fencing Token 脑裂审计器"
version: "1.0.0"
description: "Audit lease margins, watchdog renewal, ownership checks, fencing and failover offline."
description_zh: "离线核对分布式锁与选主配置，定位租约失效后旧持有者继续写入的风险。"
---
# 使用示例

适用于上线评审、长停顿复盘和主从切换演练前检查。使用 Python 3.10+ 标准库，在仓库根目录运行。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input locks.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 json。
无效输入或参数返回 1，错误写入标准错误，不输出报告。有效报告默认返回 0，加 `--strict-exit` 后仅 CRITICAL 返回 2。
演示含一条正常记录及一条有六项风险的记录。上面前两条命令依次返回 2、0。

将下列内容保存为 UTF-8（可带 BOM）的 locks.json。第三条命令返回 0，预算 1300 毫秒，裕度 1700 毫秒，安全系数 2.307692。

```json
{
  "locks": [
    {
      "id": "leader",
      "backend": "etcd",
      "topology": "consensus",
      "lock_ttl_ms": 3000,
      "critical_section_p99_ms": 800,
      "max_gc_pause_ms": 400,
      "max_network_rtt_ms": 90,
      "clock_drift_margin_ms": 10,
      "auto_renew": true,
      "renew_interval_ms": 1000,
      "max_renewals": 5,
      "release": "compare_and_delete",
      "workload": "financial",
      "non_idempotent": true,
      "monotonic_token": true,
      "storage_validates_token": true
    }
  ]
}
```

## 输入约束

顶层仅含非空数组 `locks`。每条记录字段与示例完全一致，拒绝重复键、缺项和额外字段。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 16 位，小数至多 6 位，范围 0 至 10^15。
JSON 数字与数值字符串均拒绝科学计数法（`e` 或 `E`）。不接受布尔数值、带空白的数值字符串或非有限数，负零归零。时间单位均为毫秒。

|字段|取值与语义|
|---|---|
|id|区分大小写且唯一的脱敏标识，匹配 `[A-Za-z][A-Za-z0-9_-]{0,47}`，禁用 NaN、Inf、Infinity（忽略大小写）及下述手机号段|
|backend|redis、etcd、zk|
|topology|single 单节点、async_single_master 异步复制单主、consensus 共识组，按独立申报值检查|
|lock_ttl_ms|正数，租约有效期|
|critical_section_p99_ms、max_gc_pause_ms、max_network_rtt_ms、clock_drift_margin_ms|非负，分别为临界区 P99、最长 GC 停顿、最大往返延迟、时钟漂移裕量|
|auto_renew|布尔值，是否自动续租|
|renew_interval_ms、max_renewals|开启时分别为正间隔、正整数次数上限（null 表示无限）。关闭时两项均须为 null|
|release|compare_and_delete 原子核对本次持有者令牌并删除或等效操作，del 无条件删除|
|workload|financial 资金、inventory 库存、other 其他|
|non_idempotent|布尔值，是否有非幂等写|
|monotonic_token|布尔值，每次获得同一资源的锁是否分配严格递增令牌|
|storage_validates_token|布尔值，下游是否在写入时原子比较已存令牌、拒绝旧令牌并维护最大值|

标识以 ASCII 字母开头，共 1 至 48 位，拒绝所有控制字符（含 C0、DEL、C1）。
检查手机号段时先去掉全部短横线 `-` 和下划线 `_`，任意位置出现匹配 `1[3-9][0-9]{9}` 的片段即拒绝整份输入，包括连续数字、3-4-4 分组和混合分隔的写法。唯一性检查和报告均使用原始标识。

## 规则与边界

阈值及分级均为 **拟议 / PENDING_POLICY_PARAM**。预算为上述四项非负耗时之和，裕度为 TTL 减预算。
安全系数为 TTL 除以预算，要求大于 1。预算为零时系数为 null，仍按裕度判断。所有规则独立累计。

|代码|触发条件与等级|
|---|---|
|TTL_EXHAUSTED|裕度小于或等于零为 CRITICAL，大于零通过|
|LATE_RENEWAL|自动续租间隔不超过 TTL 的三分之一通过，超过为 WARNING，达到或超过 TTL 为 CRITICAL。按三倍间隔精确比较|
|UNBOUNDED_RENEWAL|开启自动续租且上限为 null 时 WARNING|
|UNSAFE_RELEASE|del 为 CRITICAL|
|MISSING_FENCING|非幂等写缺少单调令牌或下游验证，资金与库存为 CRITICAL，其他为 WARNING|
|ASYNC_FAILOVER|async_single_master 为 CRITICAL|

## 输出与局限

JSON 顶层含 `title`、`policy`、`disclaimer` 三个文本字段、最高等级 `status`（OK、WARNING、CRITICAL）与按输入顺序排列的 `results`。
每项含规范化原记录 `config`、`budget_ms`、`margin_ms`、`safety_factor` 和 `alerts` 数组。
数值输出为普通十进制字符串，去尾零，布尔和 null 保持原类型。系数按 ROUND_HALF_UP 保留至多六位小数，判定使用未舍入裕度。
每条告警含 `level`（WARNING 或 CRITICAL）、`code`（见表）、`message`（中文建议）。无告警时数组为空。
Markdown 展示总体等级、策略、免责声明、裕度表与逐锁风险。表格和逐锁风险中的标识均用行内代码显示，保留下划线等原字符。

本辅助工具只核对申报配置，不能替代故障演练或最终审计。P99 无法覆盖所有长尾，须确认各耗时没有重复计入。
不连接后端，不验证令牌实现、产品与拓扑组合、续租执行情况或跨区域共识法定人数。通过检查不能证明互斥。

## 资源索引

- `engine.py` 提供命令行、脱敏演示及报告。
- `test_engine.py` 在进程内覆盖数值边界、配置冲突、标识脱敏、报告格式、文档示例和命令行退出码，使用内存输入。
