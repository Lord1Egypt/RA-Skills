---
name: borrowing-base-collateral
display_name: "抵押池借款基数与补仓缺口"
version: "1.0.0"
description: "Screen collateral, apply haircuts and issuer caps, and stress revolving credit availability offline."
description_zh: "按估值时效和质押状态筛选抵押品，测算循环授信在不同跌幅下的借款基数与补仓净值。"
---
# 抵押池借款基数与补仓缺口

适用于循环授信提款前检查、抵押池复核与跌价压力测算。全部业务规则、阈值及示例均为**拟议 / PENDING_POLICY_PARAM**。
仅为离线辅助测算工具，非最终审计或授信结论，须由专业人员复核。

## 使用示例

在技能目录内使用 Python 3.10+，仅依赖标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input pool.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一，路径为 `-` 时从标准输入读取。UTF-8 可带 BOM。
`--format json|md` 默认 md，`-h/--help` 显示帮助。
输入或参数错误返回 1，错误写入标准错误。成功输出默认返回 0。
加 `--strict-exit` 时任一情景出现 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。

将下列内容保存为 pool.json。基准可贷 86000.00 元，剩余可提 6000.00 元。
下跌 10% 时可贷 82400.00 元，下跌 30% 时可贷 70000.00 元，需补仓净值 10000.00 元，严格模式返回 2。

```json
{
  "as_of": "2026-04-30",
  "limit": 100000,
  "outstanding": 80000,
  "max_age_days": 30,
  "issuer_cap_pct": 50,
  "haircuts_pct": {"票据": 20, "存货": 40},
  "shocks_pct": [10, 30],
  "assets": [
    {"id":"A","issuer":"甲","asset_class":"票据","value":80000,"valued_on":"2026-04-15","pledged":false},
    {"id":"B","issuer":"乙","asset_class":"存货","value":60000,"valued_on":"2026-03-31","pledged":false},
    {"id":"C","issuer":"丙","asset_class":"票据","value":20000,"valued_on":"2026-03-30","pledged":false},
    {"id":"D","issuer":"丁","asset_class":"票据","value":30000,"valued_on":"2026-04-29","pledged":true}
  ]
}
```

## 输入 JSON

示例中字段均必填，拒绝增项与重复键。数字可用 JSON 数或普通十进制字符串，整数部分最多 24 位，
非负，负零归零。禁用布尔数值、指数、非有限数、前导加号和空白。金额单位元，最多两位小数。
百分数和天数最多六位小数，百分数范围为 0 至 100，20 表示 20%。
标识符区分大小写，仅允许 ASCII 字母、数字、下划线、连字符及 U+4E00 至 U+9FFF 汉字，长度 1 至 64。
字段名和字符串值均不得包含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|字段|约束与含义|
|---|---|
|as_of|基准日，日期统一为有效 YYYY-MM-DD|
|limit / outstanding|正授信额度 / 已提款余额|
|max_age_days|非负整数，按自然日差计算|
|issuer_cap_pct|每个发行人共用的授信占比上限|
|haircuts_pct|非空对象，类别标识符映射至扣减百分数|
|shocks_pct|1 至 50 个严格递增的正跌幅，自动另加 0% 基准|
|assets|1 至 1000 项，每项为下列六字段对象|
|id / issuer / asset_class|唯一资产标识符 / 发行人标识符 / 已配置扣减率的类别标识符|
|value / valued_on|原始估值 / 不晚于基准日的估值日|
|pledged|布尔值，true 表示已质押，整笔剔除|

## 规则与边界

各情景独立从原始估值起算。全部运算采用 Decimal，金额在发行人汇总后及计算上限时以 ROUND_HALF_UP 舍入到分。

|比较|小于|等于|大于|
|---|---|---|---|
|估值天数与有效天数|时效合格|时效合格|剔除|
|发行人折后总值与上限|全额认可|全额认可|扣除超限部分|
|借款基数与授信|取基数|取授信|取授信|
|已提款与可贷总额|尚可提款|无缺口|触发 CRITICAL|

1. 先剔除过期或已质押记录。同笔可有两个原因，只告警一次。
2. 合格估值乘以（1 − 跌幅）再乘以（1 − 类别扣减率），按发行人跨类别求和。单户上限为授信乘以发行人上限比例。
3. 各户认可额相加得到借款基数。可贷总额取基数与授信较小者。
4. 总缺口取已提款减可贷总额的正部，剩余可提取反向差的正部。超授信取已提款减授信的正部。需补仓净值等于总缺口减超授信。

## 输出 Markdown

默认报告在类别扣减率、剔除告警、抵押品筛选表和发行人明细表中转义标识符的下划线。
例如，若将示例中已质押资产的 ID 从 `D` 改为 `_A_`，告警源码为 `EXCLUDED　\_A\_ 已剔除`。
渲染后仍显示 `_A_`，与纳入的 `A` 可明确区分。JSON 中的标识符和告警消息保留原文。

## 输出 JSON

金额均为两位小数字符串，百分数和天数为去除小数末尾零的字符串。

- 根对象含 policy、disclaimer、as_of、limit、outstanding、over_limit（超授信）、max_age_days、issuer_cap_pct、issuer_cap（单户上限金额）、haircuts_pct 和以下三个数组。
- assets 每项含 id、issuer、asset_class、value、age_days（估值天数）、reasons（空数组表示纳入，否则含 STALE 过期或 PLEDGED 已质押，可并存）。
- scenarios 按基准及输入顺序排列。每项含 shock_pct、borrowing_base（借款基数）、drawable（可贷总额）、available（剩余可提）、shortfall（总缺口）、top_up（需补仓净值）和 issuers 数组。
- issuers 每项含 issuer、after_haircut（折后总值）、cap_deduction（超限扣减）、accepted（认可额）。无合格资产时为空数组。
- alerts 每项含 level、code、message（中文提示）。WARNING 对应 EXCLUDED，CRITICAL 对应 OVER_LIMIT（超授信）或 SHORTFALL（各情景缺口）。无告警时为空数组。

不核验权属、估值真实性、合同条款或实际放款条件。补仓按归还超授信部分后所需的新增认可净值计，实际新增抵押品市值还受类别扣减和发行人剩余额度影响。

## 资源索引

- `engine.py` 离线计算与报告入口
- `test_engine.py` 边界、异常输入和命令行验证
- `SKILL.md` 输入输出约定与示例
