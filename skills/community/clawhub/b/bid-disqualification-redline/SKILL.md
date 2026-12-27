---
name: 30_bid_disqualification_redline
display_name: "招投标实质性条款（★/▲）偏离、三类信用记录与密封签章废标红线核验器"
version: "1.0.0"
description: "Offline bid preflight checks for clause deviations, credit evidence, packaging, signatures and bond receipt."
description_zh: "根据结构化自报数据逐项核验投标否决风险，输出中文 Markdown 或 JSON。"
examples_zh:
  - "核对★和●负偏离，计算▲累计拟扣分。"
  - "检查三类信用凭证、正副本、密封签章和保证金到账时间。"
---

# 招投标实质性条款（★/▲）偏离、三类信用记录与密封签章废标红线核验器

适用于同时要求纸质正本、电子签章和保证金的项目，在提交前逐条复核。仅供投标前辅助自检，非最终审计或废标认定。请按采购文件和原始凭证复核。全部规则、默认值和传入政策参数均为**拟议 / PENDING_POLICY_PARAM**，无通用法定阈值含义。

## 命令

在仓库根目录使用 Python 3.10+。将下方示例保存为 input.json。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径二选一。--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。正常输出到标准输出，默认退出 0。加 --strict-exit 时 CRITICAL 返回 2，WARNING 和 CLEAN 返回 0。参数、文件或输入错误写入标准错误并返回 1。演示包含严重风险和预警，以下示例返回 WARNING，拟扣 0.13 分。

## JSON 输入

```json
{
  "deadline": "2026-04-10T08:00:00Z",
  "triangle_limit": 3,
  "points_each": "0.125",
  "clauses": [
    {"id":"A-1","mark":"★","response":"met","note":"复核无负偏离"},
    {"id":"A-2","mark":"●","response":"positive"},
    {"id":"B-1","mark":"▲","response":"negative"}
  ],
  "credit": {
    "enforcement":{"listed":false,"checked_at":"2026-04-01T08:00:00Z","valid_until":"2026-04-10T08:00:00Z"},
    "tax":{"listed":false,"checked_at":"2026-04-01T08:00:00Z","valid_until":"2026-04-12T08:00:00Z"},
    "procurement":{"listed":false,"checked_at":"2026-04-02T08:00:00Z","valid_until":"2026-04-12T08:00:00Z"}
  },
  "package": {
    "required_originals":1,"originals":1,"required_copies":2,"copies":2,
    "sealed":true,"signed":true,"ca_match":true,
    "bond_received_at":"2026-04-10T07:59:59Z"
  }
}
```

UTF-8，可带 BOM。除标明可选外各层字段必填，拒绝多余键和重复键。时间统一为 UTC 字符串 YYYY-MM-DDTHH:MM:SSZ，精确到秒。数值接受 JSON 数字或十进制字符串，非负，整数部分 1 至 6 位，小数部分可省略或 1 至 4 位，拒绝布尔、指数、非有限值及空白。负零归零。除单项分值外均须为整数值。

|字段|含义与约束|
|---|---|
|deadline|投标截止时间|
|triangle_limit|可选，▲ 否决项数，正整数，默认 3，null 关闭项数否决|
|points_each|可选，每项 ▲ 负偏离拟扣分，默认 1，允许 0|
|clauses|1 至 999999 个对象。id 为唯一脱敏编号，1 至 8 个 ASCII 大写字母、短横线、1 至 6 个 ASCII 数字。mark 仅 ★、●、▲。response 为 met 满足、positive 正偏离或 negative 负偏离。可选 note 为字符串，不参与判断或输出|
|credit|对象，含 enforcement 失信被执行人、tax 重大税收违法失信主体、procurement 政府采购严重违法失信记录。每项含布尔 listed 表示命中、查询时间 checked_at、凭证有效期末 valid_until。查询晚于有效期末或投标截止为输入错误|
|package|required_originals 要求正本数须为正，required_copies 要求副本数、originals 实备正本数、copies 实备副本数可为零。sealed 密封合规、signed 签章完整、ca_match 电子 U-key 与 CA 签章匹配均为布尔值。bond_received_at 为保证金到账时间或 null 表示未确认|

## 拟议边界与告警

|检查|判定及 code|
|---|---|
|★ 或 ●|每个 negative 触发 SUBSTANTIVE，其他响应不抵消|
|▲|仅累计 negative。零项无提示，正项数低于阈值或关闭阈值时为 WARNING，代码 TRIANGLE_DEDUCTION。等于或超过阈值为 TRIANGLE_LIMIT。始终先乘项数再按 ROUND_HALF_UP 保留两位，不封顶|
|三类信用|listed 为 true 触发渠道大写名加 _LISTED。有效期末早于截止触发渠道大写名加 _EXPIRED，等于或晚于截止有效。两项独立|
|正副本|少于或多于要求分别按类别触发 ORIGINALS_CONFLICT 或 COPIES_CONFLICT，相等通过|
|密封与签章|对应值为 false 时分别触发 SEALED_FAIL、SIGNED_FAIL、CA_MATCH_FAIL|
|保证金|早于截止通过，等于或晚于截止触发 BOND_LATE，null 触发 BOND_MISSING|

除明确标注 WARNING 外，表中告警均为 CRITICAL。所有检查独立保留，不因首项严重风险停止。

## JSON 输出

顶层对象包含以下全部字段。

- title、policy、disclaimer、status、deadline 均为字符串，依次为标题、拟议标识、辅助自检声明、最高等级（无告警 CLEAN，其次 WARNING，最高 CRITICAL）、输入截止时间。
- clauses 为按原顺序保留 id、mark、response 的对象数组。triangle_limit、points_each 为实际采用的参数，triangle_count 为 ▲ 负偏离项数，deduction 为累计拟扣分。所有数值输出为普通十进制字符串，关闭阈值时 triangle_limit 为 null。
- credit 按上述三个渠道返回各自的 listed、checked_at、valid_until，另含布尔 valid 表示截止时凭证是否有效。package 返回全部同名输入字段，份数转为字符串。
- alerts 为对象数组，每项含字符串 level（WARNING 或 CRITICAL）、code、message（中文原因）。无告警时为空数组。

本工具离线运行，不查询信用库、不解析原文、不验证印章真伪或银行流水。凭证有效期由使用者提供。CLEAN 仅表示输入未触发上述规则。请仅使用脱敏信息。
