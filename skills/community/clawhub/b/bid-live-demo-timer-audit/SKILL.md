---
name: bid-live-demo-timer-audit
display_name: 招投标现场演示控时排程、评分项覆盖率与盲评缺陷检出核验器
version: "1.0.0"
description: Audit a bid rehearsal against time, live feature and blind detection requirements.
description_zh: 对照独立评分清单审核现场演示排程、实机覆盖、盲评证据和加权得分，生成逐分钟执行单和应急清单。
examples_zh:
  - 检查三十分钟内能否完成实机演示和答疑
  - 核验盲评缺陷定位和风险等级，估算彩排分数
---

# 招投标现场演示控时排程、评分项覆盖率与盲评缺陷检出核验器

适用于投标彩排、评前漏项核对和现场切换预演。仅供彩排辅助筛查，非最终审计或评标结论。全部项目参数、默认值和评分规则均为**拟议 / PENDING_POLICY_PARAM**，请按项目文件人工复核。只输入脱敏数据。工具无法验证操作真实性、证据内容或原始评分清单的完整性，也不执行实时计时或自动裁剪。

## 命令

在仓库根目录使用 Python 3.10+，仅依赖标准库。选择 --demo 或 --input PATH 之一，--format 可选 json 或 md（默认 md），--strict-exit 可选。-h 或 --help 查看帮助。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input rehearsal.json --format json --strict-exit
```

正常输出到标准输出，默认返回 0。严格模式下有 CRITICAL 返回 2，只有 WARNING 或无风险返回 0。参数、文件或数据无效时向标准错误输出诊断并返回 1。内置模拟含超时、实机替代、可选漏排和盲评证据不足。

## 输入示例 rehearsal.json

```json
{
  "limit": 30, "qa": 3, "minimum": 2, "blind_weight": 20,
  "items": [
    {"id":"A","name":"公式互转","mark":"●","live_required":true,"weight":50},
    {"id":"B","name":"学习统计","mark":"optional","live_required":false,"weight":30}
  ],
  "plan": [
    {"id":"A","mode":"live","duration":15,"transition":0},
    {"id":"B","mode":"ppt","duration":8,"transition":"0.5"}
  ],
  "injected": ["D1","D2"],
  "findings": [
    {"id":"D1","locator":"公式预览第2页","risk":"high"},
    {"id":"D2","locator":"统计表第4行","risk":"medium"}
  ]
}
```

示例总时长 26.5 分钟，剩余 3.5 分钟，覆盖率 100.00%，有效检出 2，估分 100.00，严格模式返回 0。

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝未知字段、重复键。数值可用 JSON 数或普通十进制字符串，整数和小数部分各最多四位 ASCII 数字，允许负零，禁止指数、布尔值和非有限数。下表以分钟和分为单位。每个数组最多 500 条，各自内部 ID 唯一，区分大小写，匹配 `[A-Za-z][A-Za-z0-9_-]{0,39}`。文本最多 120 字符，去首尾空白，禁止控制符、格式符、代理码和行段分隔符。

|根字段|类型与限制|
|---|---|
|limit|可选，上限 (0,1440]，默认 30|
|qa|可选，答疑 [0,1440]，默认 3|
|minimum|可选，最低有效检出数，整数 [1,500]，默认 2|
|blind_weight|可选，盲评权重 (0,100]，默认 20|
|items|必填非空评分项数组，每项必填 id、name（非空文本）、mark（●、★ 或 optional）、live_required（布尔值）、weight（权重 (0,100]）|
|plan|必填数组，可空。按执行顺序，每项必填 id（引用 items）、mode（live 实机或 ppt）、duration（演示 (0,1440]）、transition（该项之前的转场 [0,1440]，含首项准备）。排程含答疑合计最多 1440 分钟，超出处理范围视为无效输入|
|injected|必填非空数组，元素为预置缺陷 ID 字符串|
|findings|必填数组，可空。每项必填 id，可选 locator（证据定位文本）、risk（low、medium、high 或空串），两者缺省均为空串|

## 判定与边界

|检查|规则|
|---|---|
|总时长|逐项相加转场和演示，末尾加答疑。小于上限通过，等于报 WARNING NO_SLACK，大于报 CRITICAL OVERTIME|
|覆盖|● 和 ★ 一律必演且须实机，即使 live_required 为假。未排报 CRITICAL MISSING_ITEM，可选未排同码 WARNING。实机要求含 live_required 为真的可选项，排 ppt 报 CRITICAL LIVE_REQUIRED。只看结构化字段|
|盲评|ID 匹配且定位和等级均非空才有效，否则 WARNING UNVERIFIED。有效数小于 minimum 报 CRITICAL LOW_DETECTION，等于或超过均满分。minimum 大于预置数另报 CRITICAL MINIMUM_CONFLICT|
|权重|所有评分项权重加盲评权重必须恰为 100，偏低或偏高均报 CRITICAL WEIGHT_CONFLICT，合计为 null|
|估分|覆盖率为合格项数除以全部项数乘 100。合格项得全部权重，其余零分。盲评分为盲评权重乘 min(有效数, minimum) 再除以 minimum。两部分未舍入值相加后独立舍入。除权重冲突外仍显示估分，红线独立判定|

## JSON 输出

所有数值均为普通十进制字符串，零无负号。覆盖率和展示分值使用 Decimal ROUND_HALF_UP 保留两位。Markdown 按同一结果展示，须实机列合并标记与显式要求。

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议标记、辅助筛查声明|
|timing|limit、demo、transition、qa、total、remaining 分别为上限、演示合计、转场合计、答疑、总计、剩余，负剩余表示超时|
|items|输入评分项字段 id、name、mark、live_required、weight，加 mode（未排为 null）、covered（布尔值）|
|coverage_pct|按项数计算的百分数|
|injected、findings|预置 ID 数组和检出记录数组，记录含 id、locator、risk、matched（是否匹配）、valid（是否计入），后两者为布尔值|
|hits、minimum|有效数和门槛|
|score|item_points、blind_weight、blind_points、total_weight、total 分别为演示分、盲评权重、盲评分、总权重、估分合计或 null|
|cues|逐分钟片段数组。minute 从 1 起，start、end 为从 0 起算的绝对分钟，左闭右开，kind 为 transition、demo 或 qa，id 为评分项编号，答疑为 null。忽略零时长|
|alerts|风险数组，每条含 level（WARNING 或 CRITICAL）、code、message|
|fallback|应急与修正动作字符串数组|

