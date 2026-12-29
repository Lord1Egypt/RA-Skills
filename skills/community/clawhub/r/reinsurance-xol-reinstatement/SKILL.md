---
name: reinsurance-xol-reinstatement
display_name: "超赔再保险分层摊回与复效"
version: "1.0.0"
description: "Group declared losses and track per-layer recoveries, reinstatement premiums and remaining cover offline."
description_zh: "按保障期和申报事故合并损失，逐层核算摊回、复效保费与余额。"
---
# 超赔再保险分层摊回与复效

适用于离线核对超赔分层账单。全部规则、阈值与输入参数均为**拟议 / PENDING_POLICY_PARAM**。
仅供辅助测算，须由专业人员复核，不作为最终审计或结算依据。

## 使用示例

在本目录使用 Python 3.10+。将下方 JSON 保存为 case.json 即可执行第三条命令。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

`--demo` 与 `--input <path.json>` 必选其一。`--format json|md` 默认 md。
无效输入或参数返回 1。有效输入默认返回 0，加 `--strict-exit` 后仅出现 CRITICAL 时返回 2。
演示含 WARNING 与 CRITICAL。以下示例返回 0，合并损失 150.00，摊回及复效额各 50.00，
复效保费 2.50，下次保障 200.00，累计余额 350.00。

```json
{
  "layers": [
    {"layer_id":"L1","attachment":100,"limit":200,"aggregate_limit":400,
     "reinstatements":1,"base_premium":"20.00","rate_pct":50}
  ],
  "periods": [
    {"period_id":"P1","start":"2026-01-01","end":"2026-12-31","losses":[
      {"loss_id":"A","occurrence_id":"X","date":"2026-01-01","amount":80},
      {"loss_id":"B","occurrence_id":"X","date":"2026-01-02","amount":70}
    ]}
  ]
}
```

## 输入约束

UTF-8 JSON 对象，允许 BOM。示例展示全部字段，均必填，拒绝额外或重复键。数组均非空。
标识为 1 至 64 个英文字母、数字、汉字（U+4E00 至 U+9FFF）、下划线或短横线，区分大小写。
层、保障期、损失编号各自全局唯一。日期严格为 YYYY-MM-DD。

- `layers[]` 按起赔点升序，不得重叠，可留间隔。每层 `layer_id` 对应每期相同条款。
  `attachment` 为起赔点，`limit` 为正的每次限额，`aggregate_limit` 为正的每期累计限额，
  不超过每次限额 × (1 + `reinstatements`)，后者为可用的完整复效次数上限（整数）。
  `base_premium` 为每期该层基础保费，`rate_pct` 为复效费率百分数，100 表示全额。
- `periods[]` 含 `period_id`、首尾均含的 `start` 和 `end`、`losses[]`。
  期间依次递增且不重叠，可间断。损失 `date` 须在期内并按日期非降序排列。
  `loss_id` 标识单笔，`amount` 为正损失额。同一 `occurrence_id` 在期内合并，禁止跨期复用。
- 数值接受非负普通十进制 JSON 数字或数字字符串，整数部分最多 24 位，金额以元计最多两位小数，
  费率及次数最多六位小数。负零按零处理。拒绝布尔、指数、非有限数、空白及控制字符。

## 结算顺序与边界

每期各层累计余额 R 重置为该层累计限额。按事故首次出现顺序结算，同日以输入顺序为准。
各层独立使用事故总损失 G、起赔点 A 和每次限额 L，低层耗尽不改变上层起赔点。

|条件|处理|
|---|---|
|G ≤ A|层内应摊为零|
|A < G < A + L|层内应摊为 G − A|
|G ≥ A + L|层内应摊为 L，超层部分本身不报警|
|应摊 < R|全额摊回，无警报|
|应摊 = R > 0|全额摊回，WARNING / EXHAUSTED|
|应摊 > R|仅摊回 R，CRITICAL / RECOVERY_SHORTFALL|
|应摊 = R = 0|不重复报警|

事故前可用保障 B = min(L, R)。实际复效额 = min(实摊, R − B)，仅供后续事故使用。
下次保障 = B − 实摊 + 复效额，累计余额扣减实摊。次数按容量折算，允许部分复效。
复效保费 = 基础保费 × 费率百分数 × 复效额 ÷ (100 × L)，逐事故逐层 ROUND_HALF_UP 到分再求和。
不推定事故归属或小时条款，不按剩余时间折算，不处理分次变费率、汇兑或跨期结转。

## JSON 输出

- 顶层 `title`、`policy`、`disclaimer` 为标题、拟议标记、辅助声明。
  `layers[]` 回显规范化的同名分层字段。金额均为两位小数字符串，费率为去尾零字符串，次数为 JSON 整数。
- `events[]` 含 `period_id`、`occurrence_id`、首笔日期 `date`、按输入排列的 `loss_ids[]`、
  总损失 `gross` 和 `layers[]`。逐层字段为 `layer_id`、应摊 `eligible`、实摊 `recovery`、
  缺口 `shortfall`、复效额 `reinstated`、复效保费 `premium`、下次保障 `protection`、累计余额 `aggregate_left`。
- `total_gross`、`total_recovery`、`total_premium` 分别汇总全部损失、实摊、复效保费。
- `alerts[]` 逐条含 `level`、`code`、`message`、`period_id`、`occurrence_id`、`layer_id`，无警报为空数组。

## 资源索引

- `engine.py` 提供离线命令行与演示。
- `test_engine.py` 提供边界、文档示例和命令行回归测试。
