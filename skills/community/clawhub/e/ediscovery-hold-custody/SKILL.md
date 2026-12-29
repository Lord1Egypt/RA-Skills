---
name: ediscovery-hold-custody
display_name: "诉讼保全与证据移交核验"
version: "1.0.0"
description: "Check offline hold scopes, collection gaps, signed transfers and early releases."
description_zh: "离线核对保全范围、采集缺口、双签移交和提前解除，汇总未核清证据量。"
---
# 诉讼保全与证据移交核验

适用于保全台账复核、采集验收与整批交接对账。全部核验规则及阈值均为拟议 / PENDING_POLICY_PARAM。
仅作离线辅助工具，非最终审计或法律意见，须由专业人员复核。

## 使用示例

在技能目录使用 Python 3.10+，将下方示例保存为 input.json。

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

--demo 和 --input 路径必选其一。--format 可选 json 或 md（默认）。-h 或 --help 查看帮助。
有效输入默认退出 0，--strict-exit 下有 CRITICAL 退出 2，仅 WARNING 或无告警退出 0。输入或参数错误退出 1，错误写入标准错误流。

```json
{
  "holds": [{
    "id": "H1", "custodian": "C1", "repository": "R1",
    "start": "2026-01-01", "end": "2026-01-03",
    "opened_at": "2026-01-04T00:00:00Z",
    "release_after": "2026-02-01T00:00:00Z",
    "expected_mb": "12.5",
    "collections": [{
      "id": "B1", "start": "2026-01-01", "end": "2026-01-03",
      "collected_at": "2026-01-05T08:00:00Z", "mb": 12.5,
      "handoffs": [{
        "id": "T1", "at": "2026-01-05T09:00:00Z",
        "sender": "C1", "receiver": "V1",
        "sender_signed": true, "receiver_signed": true, "mb": "12.50"
      }]
    }]
  }]
}
```

示例 H1 生效中，采集率 100%，未核清 0 MB，无告警。内置演示未核清 78 MB，严格模式退出 2。

## 输入契约

UTF-8 JSON（可含 BOM），对象键不得重复，不接受额外字段或 null。除 released_at 外全部必填。
标识符均为区分大小写的字符串，限 1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字。各层记录 id 全局唯一。
日期 YYYY-MM-DD，时间为 UTC 秒精度 YYYY-MM-DDTHH:MM:SSZ。
量为非负 MB 数字或数字字符串，普通十进制，整数最多 30 位，小数最多 6 位，无多余前导零、空白、加号或指数。负零归零。

- 根对象 holds 为非空数组。每条保全按一个 custodian 保管人、一个 repository 存储库和一个闭区间 start 至 end 建立独立 id。
- 保全还含启动时间 opened_at、最早允许解除时间 release_after、预期量 expected_mb、采集数组 collections。可选实际解除时间 released_at，缺省表示仍生效。两种解除时间均不得早于启动，允许解除日不得早于区间末日。
- collections 可空。每批含 id、区间 start 和 end、采集时间 collected_at、采集量 mb、移交数组 handoffs。继承所在保全的保管人和库。区间不得倒置或越界，采集不得早于启动或采集区间末日。
- handoffs 可空，零量采集只允许空数组。每笔含 id、时间 at、移出方 sender、接收方 receiver、双方签署布尔值 sender_signed 和 receiver_signed、整批交接量 mb。双方须不同，时间从采集起按数组顺序非递减，同秒按录入顺序。

## 核验边界

已解除记录仍参与历史核验和合计。除注明 WARNING 外，下表命中均为 CRITICAL。

|检查|命中条件|通过条件|
|---|---|---|
|EARLY_RELEASE|实际解除早于允许时间|未解除、等于或晚于|
|DATE_GAP|区间并集漏掉至少一天|重叠或相邻区间完整覆盖，含零结果采集|
|COLLECTION_CONFLICT|采集总量小于或大于预期|相等|
|NO_HANDOFF（WARNING）|正量批次无移交|有记录或零量|
|BROKEN_CHAIN|首笔移出方与保管人不同，或后续移出方与上笔接收方不同|标识符相等|
|UNSIGNED|任一方未签|双方均签|
|VOLUME_CONFLICT|交接量低于或高于上笔量，首笔与采集量比|相等|

日期重叠仅合并覆盖范围，各批内容及各保全统计对象须由输入方确保互不重复。
连续签收量取采集量及历次移交量最小值，无移交、断链或缺签按零计。未核清量为正向采集缺口加各批采集量与连续签收量之差，超采不抵缺口。
只核对声明，无法验证签名真伪、内容身份或实际灭失，不判断解除授权，不支持拆批、合批或跨保全去重。

## JSON 输出

- 根对象 title、policy、disclaimer 为文本，holds 为逐条结果数组，unaccounted_mb 为总未核清量，alerts 为告警数组。
- holds 元素含 id、active（布尔）、custodian、repository、start、end、gaps（缺失闭区间的 [起日,末日] 字符串对数组）、batches（批次数组），以及 expected_mb、collected_mb、collected_pct、uncollected_mb、tracked_mb、unaccounted_mb，依次表示预期、已采集、采集百分比、未采集、连续签收、未核清。
- batches 元素含 id、collected_mb、tracked_mb、unaccounted_mb、last_holder（末笔记录接收方，无记录取原保管人）。
- alerts 元素含 level、code（见表）、hold_id、ref（触发记录 id）、message，均为字符串。
- 量与百分比输出十进制字符串，去掉小数末尾零。Decimal 精度 96，仅采集量除以预期量乘 100 的百分比用 ROUND_HALF_UP 保留至多两位，允许超过 100，预期为零时返回 null。告警按原值判断。

## 资源索引

- engine.py 离线命令行引擎及脱敏演示
- test_engine.py 标准库单元测试及命令行验证
- SKILL.md 输入输出及规则说明
