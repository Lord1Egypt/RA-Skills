---
name: djbh3-gap-score-audit
display_name: 等保 2.0（二级/三级）十大安全域测评项量化打分、高危否决项与整改优先级审计器
version: "1.0.0"
description: Offline MLPS 2.0 level 2/3 readiness self-check with weighted scores, risk vetoes and prioritized remediation. No certification.
description_zh: 等保二级、三级测评前辅助自查，按十大安全域计算加权分，提示高危否决项并安排整改。
examples_zh:
  - "审查三级系统的管理员口令与日志留存缺口"
  - "按 80 分拟议门槛复核二级系统整改准备度"
---

# 等保 2.0（二级/三级）十大安全域测评项量化打分、高危否决项与整改优先级审计器

适用于测评前盘点、整改排序和复查。仅供辅助自查，不构成正式测评结论或等保测评机构证书。
参考 GB/T 22239—2019 的通用安全域组织抽样核验目标。目录、分级差异、权重、评分、否决及全部门槛均为**拟议 / PENDING_POLICY_PARAM**。不覆盖全部条款或扩展要求，不验证证据真实性，不自动定级。请勿传入账号、口令、原始日志或身份信息。

## 运行

Python 3.10+，仅标准库。进入技能目录，以下命令将报告写到标准输出。

```text
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json --format md
```

`--demo` 与 `--input <路径>` 必选其一。可选 `--format json|md`，默认 md。
有效输入默认退出 0。加 `--strict-exit` 后有 CRITICAL 返回 2，干净或仅 WARNING 返回 0。参数、文件、输入无效返回 1，错误写入标准错误。`-h` 或 `--help` 显示帮助。
演示为三级，管理员口令不符合，日志仅 179 天，培训部分符合，总分 79.17，FAIL。

## 输入 input.json

```json
{
  "level": 2,
  "threshold": 80,
  "items": [
    {"id":"access","status":"conformed"},
    {"id":"encryption","status":"conformed"},
    {"id":"firewall","status":"conformed"},
    {"id":"admin","status":"conformed"},
    {"id":"backup","status":"conformed"},
    {"id":"logs","days":180},
    {"id":"policy","status":"conformed"},
    {"id":"roles","status":"conformed"},
    {"id":"training","status":"partial","weight":"2"},
    {"id":"acceptance","status":"conformed"},
    {"id":"patch","status":"conformed"}
  ]
}
```

示例加权取得 11，权重合计 12，总分 91.67，PASS，仅 training 触发 WARNING / P2。

UTF-8 JSON 对象，可带 BOM。拒绝重复键、额外字段及缺项。

- 必填 level 为 JSON 整数 2 或 3。可选 threshold 为 70、75 或 80，默认 75。
- 必填 items 为对象数组。下表每个适用 id 恰好一次，顺序任意，二级 11 项，三级 12 项。
- 每项必填字符串 id。除 logs 外必填字符串 status，取 conformed（符合，1.0）、partial（部分符合，0.5）、non_conformed（不符合，0.0）。logs 仅用必填 days 代替 status，表示可检索的连续留存整天数，范围 0 至 9999999。
- 每项可选 weight，默认 1，须大于 0 且不超过 1000000。weight、threshold、days 可用十进制数或对应字符串，整数部分最多七位，小数部分最多六位。拒绝布尔、指数、非有限值、空白与加号。负零按零校验。

|安全域|id 与符合目标|
|---|---|
|安全物理环境|access 机房出入受控|
|安全通信网络|encryption 敏感传输加密|
|安全区域边界|firewall 边界防火墙有效|
|安全计算环境|admin 管理员无默认或弱口令，backup 异地备份可用|
|安全管理中心|logs 审计日志留存，monitor 集中监测有效（仅三级必填，二级禁填）|
|安全管理制度|policy 制度定期复审|
|安全管理机构|roles 安全岗位职责明确|
|安全管理人员|training 人员安全培训|
|安全建设管理|acceptance 上线安全验收|
|安全运维管理|patch 补丁管理闭环|

## 判定边界（拟议 / PENDING_POLICY_PARAM）

域分与总分均为 100 × Σ(权重 × 状态系数) / Σ权重，分别取域内或全部控制项。用 Decimal 交叉相乘比较原始值，显示分数按 ROUND_HALF_UP 保留两位。总分不取域分平均值。

|条件|结果|
|---|---|
|logs 少于 180 天|non_conformed，P0|
|logs 等于或超过 180 天|conformed|
|firewall、encryption、admin、backup 任一为 partial 或 non_conformed|该项 P0，每项单独 CRITICAL|
|普通项 non_conformed / partial|分别 P1 / P2，每项 WARNING|
|原始总分低于门槛|LOW_SCORE，CRITICAL，FAIL|
|原始总分等于或高于门槛|零 P0 时 PASS，否则 FAIL|

所有 P0 均否决。整改按 P0、P1、P2 排列，同级按加权损失（权重 × (1 − 系数)）降序，再按 id 字典序升序。无文本推断或时间区间输入。

## JSON 输出

- policy、disclaimer 为拟议标记与自查声明字符串。level 为整数。threshold、log_min_days、log_days 为门槛、最低天数、实际天数的十进制字符串。
- score 为总分字符串，threshold_met 为原始分达标布尔值，high_risk_ids 为 P0 的 id 字符串数组，readiness 为 PASS 或 FAIL。
- domains 为表中顺序的十个对象。domain 为中文域名，earned、weight、score 分别为加权所得、权重合计和域分的十进制字符串。
- alerts 为对象数组。level 为 CRITICAL 或 WARNING，code 为控制项 id 或 LOW_SCORE。
- remediation 为缺口对象数组。id、domain、target、status、priority、loss、action 均为字符串，依次为控制项、域名、符合目标、实际状态、优先级、加权损失及整改复核建议。无风险或缺口时对应数组为空。
