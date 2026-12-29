---
name: cookie-consent-tracker-audit
display_name: "网站/App Cookie 同意横幅、第三方追踪脚本清单与 GDPR/个保法前置未授权投递审计器"
version: "1.0.0"
description: "Offline consent, banner, cookie lifetime and tracker disclosure checks for web and mobile manifests."
description_zh: "离线核对网站和移动应用的实际投递、同意状态、横幅配置与隐私政策披露清单。"
---
# 网站/App Cookie 同意与追踪清单预检

适用于上线前回归、横幅改版和第三方 SDK 变更核对。仅供 GDPR/ePrivacy/个保法隐私运营辅助预检，不构成正式法律意见或最终审计结论。

## 使用示例

Python 3.10+，在本目录执行。将下方 JSON 保存为 scan.json。

```bash
python -X utf8 engine.py --input scan.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
```

`--demo` 与 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 json。

|情形|默认退出码|加 `--strict-exit` 的退出码|输出|
|---|---|---|---|
|CLEAN 或 WARN|0|0|标准输出报告|
|CRITICAL|0|2|标准输出报告|
|横幅值冲突（其余输入有效）|1|2|仅标准错误，提示横幅值冲突|
|参数、文件、JSON 或字段校验错误|1|1|仅标准错误，优先于横幅值冲突|

```json
{
  "banner": {
    "reject_all": true,
    "equal_prominence": true,
    "prechecked_nonessential": false
  },
  "ttl_cap_days": "395",
  "inventory": [
    {"kind": "cookie", "domain": "example.com", "name": "visit"}
  ],
  "events": [
    {"id": "A", "kind": "cookie", "domain": "example.com", "name": "visit",
     "purpose": "analytics", "consent_state": "granted", "ttl_days": 395, "elapsed_ms": 10},
    {"id": "B", "kind": "sdk", "domain": "ads.example.com", "name": "view",
     "purpose": "advertising", "consent_state": "none", "elapsed_ms": 20}
  ]
}
```

示例返回 2。A 已披露且恰好达到上限，B 触发 PRE_CONSENT 和 UNDECLARED。每次投递按该用途当时的同意状态独立判断。

## JSON 输入

UTF-8 对象，允许 BOM。拒绝重复键、额外字段、缺失必填项以及字符串中的控制字符（C0、DEL、C1）、U+2028、U+2029 和孤立代理码位。除注明可选外均必填。

- `banner` 对象的三个字段均为布尔值。`reject_all` 表示首层有全部拒绝，`equal_prominence` 表示与全部接受同等显著，`prechecked_nonessential` 表示存在非必要预勾选。`reject_all=false` 且 `equal_prominence=true` 属横幅值冲突，不生成报告。
- `ttl_cap_days` 可选正数，默认 395 天，默认和自定义均为**拟议 / PENDING_POLICY_PARAM**，不按自然月换算。
- `inventory` 为政策已披露对象数组，可空。每项仅含 `kind`、`domain`、`name`，三元组不得重复。
- `events` 为非空实际投递数组。每项含上述三字段及 `id`、`purpose`、`consent_state`，另按下表提供期限与时间。

|字段|取值|
|---|---|
|kind|cookie、localStorage、beacon（含像素请求）、sdk|
|domain|至少两段 ASCII 域名，最长 253 字符，每段 1 至 63 个字母、数字或内部连字符，末段不能纯数字。转小写后精确匹配，子域单列|
|id、name|区分大小写，匹配 `[A-Za-z0-9_.:-]{1,128}`。id 为唯一事件号，name 为键名或扫描器与清单共用的追踪器标识|
|purpose|necessary（严格必要）、advertising、analytics、cross_site、functional、other|
|consent_state|none（未选择）、granted（已同意）、denied（已拒绝）|
|ttl_days|仅 cookie 必填，其余禁填。非负天数，0 表示会话级或即时到期|
|elapsed_ms|可选，全部事件统一提供或省略。距扫描开始的非负整数毫秒，按输入顺序允许相等，禁止倒序|

数值可用 JSON 数字或普通十进制字符串，整数部分最多 30 位，无多余前导零，小数部分最多 18 位。拒绝布尔值、指数、非有限值及正号。负零归零，Decimal 精确比较，ROUND_HALF_UP 上下文，不预先取整。

## 规则与边界

|条件|级别与代码|
|---|---|
|非 necessary 且 none / denied|CRITICAL PRE_CONSENT / AFTER_DENIAL|
|necessary 或 granted|跳过授权告警，仍核对披露和期限|
|reject_all 与 equal_prominence 均为 false|CRITICAL NO_REJECT_ALL|
|reject_all 为 true 且 equal_prominence 为 false|CRITICAL UNEQUAL_REJECT|
|非必要预勾选|CRITICAL PRECHECKED|
|期限小于 / 等于 / 大于拟议上限|无 / 无 / WARN TTL_EXCEEDED|
|披露三元组未命中|WARN UNDECLARED|

## 输出

JSON 顶层含 `title`、`disclaimer`、`policy`（拟议 / PENDING_POLICY_PARAM）、`ttl_cap_days`、
`status`（按最高级 CRITICAL、WARN、无提示 CLEAN）、`banner`（原配置）、`events` 和 `alerts`。

- events 按输入顺序返回 id、kind、domain、name、purpose、consent_state、ttl_days、elapsed_ms 和 declared（布尔值）。所有数值输出为去尾零的普通十进制字符串，缺省的事件数值为 null。
- alerts 每项含 level、code、message（中文）、event_id（横幅为 null）。先列横幅，再按事件依次列授权、期限、披露，可同时命中。无提示为空数组。
- md 输出中文横幅检查、风险提示及投递核对表。风险提示中的事件 id、表格中的事件 id 和名称均用行内代码原样显示，保留下划线等标识字符。横幅提示的关联项显示为“横幅”。

仅处理脱敏结构化记录，不联网、不读取标识符实际值。用途、同意证据和按钮视觉判断依赖扫描输入。未采集的投递、法域适用性、授权例外、跨境规模和删除请求均需另行核实。

## 资源索引

- `engine.py` 离线引擎与内置演示
- `test_engine.py` 边界、文档示例和命令行回归测试
