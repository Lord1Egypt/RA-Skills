---
name: db-pitr-wal-repl-lag-audit
display_name: "数据库备份加密完整性、WAL/Binlog 时间点恢复（PITR）断链与跨区复制延迟审计器"
version: "1.0.0"
description: "Audit archive continuity, encryption metadata, recovery windows and standby replay lag offline."
description_zh: "用于数据库归档巡检、恢复演练复核和跨区副本 RPO 验收前自查。"
---
# 使用示例

在技能目录运行 Python 3.10+。将下方 JSON 保存为 input.json。

```text
python engine.py --input input.json --format json --strict-exit
python engine.py --demo --format md
python engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一。`--input` 只能指定一次，即使路径相同或使用
`--input=路径`，重复指定也会在读取文件前报错。其他选项中，重复指定 `--format`
以最后一次为准（可选 json 或 md，默认 md），重复的 `--demo` 或 `--strict-exit` 与指定一次等效。
有效输入默认返回 0。启用 `--strict-exit` 后，CRITICAL 返回 2，OK 和 WARNING 仍返回 0。
输入或参数错误始终返回 1，错误写入标准错误流，不输出审计报告。
示例输入预期 OK，恢复窗口为 604800 秒。演示数据预期 CRITICAL。

```json
{
  "audit_at": "2026-04-10T00:00:00Z",
  "audit_lsn": 500,
  "timeline": "T1",
  "tier": "standard",
  "last_restore_at": "2026-03-11T00:00:00Z",
  "policy": {"window_days": 7},
  "backups": [
    {"id":"B1","start_lsn":100,"end_lsn":200,"completed_at":"2026-04-03T00:00:00Z",
     "timeline":"T1","encrypted":true,"kms_key_id":"key-A","checksum_ok":true}
  ],
  "segments": [
    {"id":"W1","start_lsn":80,"end_lsn":250,"archived_at":"2026-04-04T00:00:00Z",
     "timeline":"T1","encrypted":true,"kms_key_id":"key-A","checksum_ok":true},
    {"id":"W2","start_lsn":250,"end_lsn":500,"archived_at":"2026-04-10T00:00:00Z",
     "timeline":"T1","encrypted":true,"kms_key_id":"key-A","checksum_ok":true}
  ],
  "replicas": [{"id":"R1","mode":"async","lag_seconds":60,"lag_mb":"64.0"}]
}
```

## 输入契约

UTF-8 JSON 对象（可带 BOM），除 policy 及其子项外均必填，拒绝多余或重复键。
数值接受普通十进制数或数字字符串，非负，整数部分最多 20 位，小数最多 6 位，
数字和数字字符串均拒绝指数记法，布尔值不能作为数值。LSN 的值须为无符号 64 位整数。负零归零。
标识符为 1 至 128 位 ASCII 字母、数字、下划线、点、冒号或短横线，首位限字母数字。
所有标识符（含 kms_key_id）均拒绝 C0（U+0000 至 U+001F）、DEL（U+007F）和
C1（U+0080 至 U+009F）控制字符，包括制表符、换行、U+001C 和 U+0085。即使通过 JSON 转义传入也返回 1。
各数组的 id 全局唯一，区分大小写。时间均为示例格式 UTC 整秒，不得晚于 audit_at。

- audit_at 为快照时刻，audit_lsn 为该时刻主库正数排他终点，timeline 为目标时间线标识符。
  每次只审一个流。上游将 WAL 或跨文件 Binlog 映射到同一连续字节坐标。
- last_restore_at 为最近成功验证的恢复演练时刻，未知填 null。
- backups 和 segments 为现存基备份与归档数组。共有 id、timeline、start_lsn、end_lsn、
  encrypted（静态加密当前有效）、checksum_ok（校验通过）两个布尔状态及 kms_key_id（密钥标识符）。
  kms_key_id 字段必须存在。仅 null、空字符串或完全由非控制空白字符组成的字符串触发 CRITICAL NO_KMS。
  空白按 Python `str.isspace()` 判定并排除上述控制字符，例如普通空格和全角空格均可表示缺失。
  非空白密钥标识须原样符合标识符规则，首尾空格也会导致输入错误。
  backups 另有完成时刻 completed_at，segments 另有归档时刻 archived_at。
  各数组内部时间非递减，区间按位置升序且不重叠，起点 < 终点 ≤ audit_lsn。
- replicas 为跨区观测数组，每项含 id、mode（sync 或 async）、lag_seconds（回放延迟秒）和 lag_mb（回放积压 MB）。
- tier 选择下表策略，policy 可逐项覆盖。全部阈值均为拟议 / PENDING_POLICY_PARAM。

|tier|window_days 最少天数|restore_days 最长天数|rpo_seconds 秒|最大积压 max_lag_mb|
|---|---:|---:|---:|---:|
|standard|7|30|60|64|
|core|30|14|5|8|

## 判定边界

天数须为正，复制阈值允许为零。Decimal 精确比较，ROUND_HALF_UP，一天按 86400 秒。

|检查|通过条件|违反时|
|---|---|---|
|日志区间|从最早基备份起点至审计终点的左闭右开区间无缺口，相邻端点相等|CRITICAL LSN_GAP|
|基备份链覆盖|从该基备份起点至审计终点全程由时间线一致且校验通过的日志覆盖|CRITICAL PITR_GAP|
|每份基备份和归档|时间线一致且校验通过|CRITICAL TIMELINE / CHECKSUM|
|静态加密|有效且有密钥标识|CRITICAL UNENCRYPTED / NO_KMS|
|恢复窗口|链覆盖且时间线与校验通过的最早基备份完成距今 ≥ window_days|CRITICAL WINDOW，无基备份另报 NO_BASE|
|演练|已验证且距今 ≤ restore_days|WARNING RESTORE_TEST|
|同步及异步回放|秒数和 MB 各自 ≤ 上限|分别 CRITICAL RPO / BACKLOG，空数组 WARNING NO_REPLICA|

从审计终点反向拼接有效日志，空链起点等于终点。无基备份时从位置零检查缺口。
加密独立告警，不据此推断物理日志缺口。无合格基备份时窗口为零。

## JSON 输出

- title、disclaimer、policy_tag 为标题、免责声明和策略标记。tier、policy（四项生效值）、
  audit_at、audit_lsn、timeline 为审计上下文。status 为最高等级 CRITICAL、WARNING 或 OK。
- continuous_from_lsn 为连续日志起点，window_seconds 为窗口秒数，restore_age_seconds 为演练年龄秒数或 null。
- backups 和 segments 各项均含 id、start_lsn、end_lsn、valid（时间线和校验均通过的布尔值）。
  backups 另含 age_seconds 和 chain_ok（日志链覆盖布尔值）。
- replicas 各项字段同输入。alerts 各项含 level、code、subject（对象或字段）、message。
  所有输出数值均为无指数十进制字符串。Markdown 为中文摘要。

仅为元数据审计辅助工具，不构成最终审计结论。依赖快照与校验声明，无法验证实际文件、
密钥可用性、跨时间线切换或真实恢复结果，需另行演练。

## 资源索引

- engine.py 离线 CLI 和脱敏演示
- test_engine.py 单元测试与 CLI 验证
