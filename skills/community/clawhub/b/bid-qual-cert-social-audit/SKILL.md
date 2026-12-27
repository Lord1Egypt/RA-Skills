---
name: bid-qual-cert-social-audit
display_name: 投标项目团队资质证书、近三月社保证明连续性与人员业绩时间窗口交叉核验器
version: "1.0.0"
description: Audit bid staffing, certificate expiry, monthly employer evidence, exclusive PM assignments and performance cases offline.
description_zh: 开标前按岗位逐人核对证书、社保主体、项目排期及有效业绩，输出缺口和风险清单。
examples_zh:
  - 核对近三个月是否缺少社保证明或出现第三方缴费。
  - 检查独占项目经理排期及满足金额门槛的窗口内业绩。
---

# 投标项目团队资质证书、近三月社保证明连续性与人员业绩时间窗口交叉核验器

适用于组建投标团队、更新证明材料和开标前复核。仅供辅助核验，不构成最终审计或资格认定。请复核原件及招标文件。所有业务阈值与判定口径均为 **拟议 / PENDING_POLICY_PARAM**。

## 运行

Python 3.10+，仅标准库。在本目录执行，将下方示例另存为 UTF-8 文件 `input.json`（支持 BOM）。

```sh
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input input.json
```

`--demo` 与 `--input PATH` 必选其一。`--format` 取 `json` 或 `md`，默认 md。`--strict-exit` 使存在 CRITICAL 的报告返回 2，否则成功生成报告返回 0（含仅 WARN）。无效参数、文件或输入向标准错误输出错误并返回 1。`-h` 或 `--help` 查看帮助。以上四条命令依次返回 2、0、0、0。

## JSON 输入示例

```json
{
  "opening": "2026-04-01",
  "bidder": "ORG-A",
  "social_months": 3,
  "exclusive_pm": true,
  "project": {"start": "2026-05-01", "end": "2026-12-31"},
  "window": {"start": "2023-01-01", "end": "2026-03-31"},
  "min_amount": "500000.00",
  "roles": [
    {"role": "PM", "required": 1, "cert": "C1", "min_cases": 1}
  ],
  "people": [
    {
      "id": "P1",
      "role": "PM",
      "certificate": {"id": "Q1", "kind": "C1", "expiry": "2026-05-02"},
      "social": [
        {"month": "2026-01", "employer": "ORG-A"},
        {"month": "2026-02", "employer": "ORG-A"},
        {"month": "2026-03", "employer": "ORG-A"}
      ],
      "projects": [
        {"id": "J1", "period": {"start": "2025-01-01", "end": "2026-04-30"}}
      ],
      "cases": [
        {"id": "A1", "completed": "2026-03-31", "amount": "500000.00"}
      ]
    }
  ]
}
```

该例 P1 证书剩余 31 天，业绩恰好达到金额门槛且落在窗口末日。有效业绩 1 项，PM 合格 1 人，`alerts` 为空。

## 字段约束

示例展示完整层级。所有键必填，不接受额外键、重复键或空文件。代号为匹配 `[A-Z][A-Z0-9_-]{0,31}` 的脱敏字符串，排除 NAN、INF、INFINITY。人员、证书、项目记录、业绩记录的 id 在各自类别内全局唯一。日期为公历 YYYY-MM-DD，年月为 YYYY-MM。所有区间均含首尾，start ≤ end。

|字段|类型与要求|
|---|---|
|opening、bidder|开标日期、投标主体代号|
|social_months、exclusive_pm|1 至 120 的整数值，必须可回溯到有效年月；布尔值，启用时必须配置 PM 岗位|
|project、window|各含 start、end 日期。拟投项目起日 ≥ 开标日，业绩窗口末日 ≤ 开标日|
|min_amount|单项合同额下限，单位元|
|roles[]|非空数组。role 为唯一岗位代号，PM 专指项目经理。required 为 1 至 10000 的最低人数，cert 为要求证书类别代号，min_cases 为每人 0 至 10000 的最低有效业绩数|
|people[]|人员数组。id 为人员代号，role 必须引用已配置岗位。空数组产生岗位缺口|
|people[].certificate|缺证填 null，否则含证书代号 id、类别代号 kind、到期日 expiry|
|people[].social[]|month 为不晚于开标月的缴费年月，每人每月限一条；employer 为缴费主体代号|
|people[].projects[]|其他任职记录代号 id 和任期 period（含 start、end 日期）|
|people[].cases[]|业绩记录代号 id、完成日 completed（不晚于开标日）、合同额 amount（元）|

social、projects、cases 均可为空数组，顺序不限。数量用 JSON 数字，金额可用数字或十进制字符串。均非负，整数部分最多 15 位，小数最多 2 位，数量的小数部分只能为零。禁止前导多余零、指数、布尔数值和非有限值。负零归零，金额用 Decimal 按 ROUND_HALF_UP 固定两位，超精度直接拒绝。

## 判定表（拟议 / PENDING_POLICY_PARAM）

|检查|条件与处理|
|---|---|
|证书|缺失 CERT_MISSING、类别不符 CERT_KIND、剩余天数 < 0 CERT_EXPIRED 均为 CRITICAL。剩余 0 至 30 天含两端为 WARN CERT_SOON，超过 30 天无到期预警|
|社保|按开标月之前连续 N 个完整自然月逐月匹配，可选 3 或 6 等。缺证明 SOCIAL_MISSING、主体不相等 EMPLOYER_MISMATCH 均为 CRITICAL。窗口外记录不能补缺，主体不参与比较|
|独占|仅 exclusive_pm 为真且 role 恰为 PM 时检查其他任期与拟投区间。交集至少一天即 CRITICAL PM_OVERLAP，相邻无交集通过|
|业绩|完成日早于或晚于窗口为 WARN CASE_WINDOW，金额低于门槛为 WARN CASE_AMOUNT。两项分别检查，均通过才计一项，等于边界通过。有效数低于 min_cases 为 CRITICAL CASE_SHORT|
|人数|个人无 CRITICAL 才计入合格人数，合格人数低于 required 为 CRITICAL ROLE_SHORT，等于或超过通过。超配不消除个人风险|

## 输出

JSON 根对象包含以下字段。所有数值以普通十进制字符串输出，布尔值保留 JSON 布尔类型。

- `policy` 为“拟议 / PENDING_POLICY_PARAM”，`disclaimer` 为辅助核验声明。
- `opening`、`bidder`、`exclusive_pm`、`project`、`window` 沿用输入，`min_amount` 为两位小数金额，`warning_days` 为 "30"，`months` 为从早到晚的应核验年月字符串数组。
- `roles[]` 含 role、required、cert、min_cases 及申报人数 declared、合格人数 qualified。
- `people[]` 含 id、role、剩余天数 days_left（过期为负，缺证为 null）、有效项数 valid_cases、是否计入人数 qualified（布尔值）。
- `alerts[]` 含 level（WARN 或 CRITICAL）、subject（ROLE_SHORT 为岗位代号，其余为人员代号）、code（见判定表）、message（中文说明）。按输入人员依次检查证书、社保、任期、业绩，最后按岗位顺序列缺口。

Markdown 展示相同核验口径、岗位表、人员表和风险清单。工具离线运行，每人仅申报一个岗位和一张对应证书。需预先整理任期与业绩归属，不识别同一材料换号重复申报，不验证证书真伪、缴费真实性、派遣例外或项目实际状态。
