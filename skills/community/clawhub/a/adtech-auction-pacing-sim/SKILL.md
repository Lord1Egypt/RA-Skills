---
name: adtech-auction-pacing-sim
display_name: "广告竞价（一价/二价 GSP/VCG）、日预算匀速消耗（Pacing）与底价（Floor Price）收益仿真器"
version: "1.0.0"
description: "Compare weighted CPC auctions, replay CPM floors and simulate hourly budget depletion offline."
description_zh: "离线比较多广告位清算、历史底价收益与日预算消耗风险。"
---
# 广告竞价与投放仿真

仅供辅助仿真，不构成最终审计结论或实际收益承诺。所有默认及自定义策略阈值均为**拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在本目录使用 Python 3.10+，无需安装依赖。将下面的 JSON 保存为 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一，`--input -` 从标准输入读取 UTF-8 JSON，可带 BOM。
`--format` 可选 md（默认）或 json。成功返回 0，带 `--strict-exit` 且有 CRITICAL 时返回 2，仅 WARN 仍返回 0。输入错误返回 1，错误写入标准错误。

```json
{
  "slots": [1, 0.5],
  "floor": 1,
  "bids": [
    {"id":"A","bid":6,"quality":1,"pctr":0.1},
    {"id":"B","bid":4,"quality":1,"pctr":0.1},
    {"id":"C","bid":2,"quality":1,"pctr":0.1}
  ],
  "floors": [1, 2],
  "history": [[3, 1], [2, 0]],
  "fee_pct": 10,
  "campaigns": [
    {"id":"P","budget":24,"mode":"even",
     "hourly":[2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2]}
  ],
  "policy":{"warn_fill_pct":80,"critical_fill_pct":50,"peak_hour":12,"min_spend_pct":85}
}
```

示例首位一价、GSP、VCG 分别为 6、4、3。最优底价 2 对应净收益 0.0036，计划在 24 时耗尽，无告警。

## 输入与规则

三个模块独立运行，金额使用同一自选币种。除 fee_pct、policy 及其子字段外均必填。禁止重复键和额外字段。
数值接受普通十进制 JSON 数字或字符串，非负且不超过 999999999999999999，整数部分最多 18 位，小数最多 8 位。
拒绝科学计数、布尔、非有限值及空白。负零归零。id 为 1 至 64 个 Unicode 字母数字、下划线、点或连字符，竞买人与计划各自区分大小写且唯一。

|字段|范围和含义|
|---|---|
|slots|1 至 1000 个位置系数，位于 (0,1]，非递增|
|floor|单次请求的 CPC 底价|
|bids|0 至 1000 条，含 id、正 CPC 出价 bid、质量 quality 和预测点击率 pctr，后二者均在 (0,1]|
|floors|1 至 1000 个互异的候选 CPM 底价|
|history|1 至 100000 条单广告位请求，每条为 [最高 CPM, 次高 CPM]，次高不超过最高，缺次价填 0，无出价填 [0,0]|
|fee_pct|平台扣费百分数，0 至 100，默认 0|
|campaigns|1 至 1000 条，含 id、正日预算 budget、mode 和 hourly|
|hourly|按 0 至 23 时依次提供 24 个流量对应的可消耗金额，每小时内需求均匀|
|mode|unpaced 直接消耗到预算上限，even 截至第 h 小时结束累计上限为预算 × (h+1)/24，未用额度顺延，错过的需求不补|

### 清算与收益

出价低于 floor 即剔除。权重 w = quality × pctr，按分数 s = bid × w 降序，同分按 id 的 Unicode 顺序升序。
位置系数为 a，缺失的下一位置系数及缺失的竞买人分数按 0 处理。第 i 位期望点击数为 aᵢ × wᵢ。

- FIRST_PRICE 支付自身出价。GSP 支付下一分数除以自身权重。
- VCG 将从 i 到末位的各项 (aⱼ − aⱼ₊₁) × sⱼ₊₁ 求和，再除以本位期望点击数。
- GSP 与 VCG 均应用 CPC 底价下限。以出价为价值代理，期望剩余为出价与成交价之差乘期望点击数。核验价格上界及非负剩余。
- 历史二价回放仅在最高价为正且达到候选底价时成交，按次高价与底价较大者结算。净收益为成交 CPM 总和除以 1000 再扣平台费。填充率与净 eCPM 的分母均含所有未成交请求。
- 仅在填充率达到预警线的候选中取净收益最高者，同收益取低底价。所有候选均参与告警。

### 策略边界（拟议 / PENDING_POLICY_PARAM）

|policy 字段及默认值|触发条件|结果|
|---|---|---|
|critical_fill_pct 50|填充率严格低于严重线|CRITICAL LOW_FILL|
|warn_fill_pct 80|达到严重线但低于预警线|WARN LOW_FILL|
|peak_hour 12|预算 100% 耗尽时刻严格早于峰值小时|CRITICAL EARLY_DEPLETION|
|min_spend_pct 85|全天消耗率严格低于该值|WARN UNDER_DELIVERY|

百分数均为 0 至 100，严重线不得高于预警线。峰值为 1 至 23 的整数。恰好达到预警线、峰值或最低消耗均不触发对应告警。

## 输出 JSON

- policy 为策略标记，disclaimer 为辅助工具声明，thresholds 为上述四项生效值。
- floor 为 CPC 底价。auctions 含 FIRST_PRICE、GSP、VCG 三个赢家数组。每项含 slot（从 1 起）、id、score、bid、price（成交 CPC）、surplus（期望剩余）。
- sweep 按底价升序，每项含 floor、filled（成交数）、fill_pct、net_revenue、ecpm。best_floor 无合格候选时为 null。
- campaigns 每项含 id、mode、budget、spent、spend_pct、exhausted_at（自零点起的小时数，未耗尽为 null）、cumulative（24 个小时末累计金额）。
- alerts 每项含 level、code 和 target（LOW_FILL 为候选底价，其余为计划 id）。
- slot、filled、peak_hour 为 JSON 整数，其他数值为十进制字符串。内部精度 100 位，比较先于展示舍入。score 和 surplus 保留精确值，其他数值最多 12 位小数，ROUND_HALF_UP，去尾零。极小差异可能在展示时消失。

## 限制

使用固定出价、可分离点击模型和外部给定的小时需求。历史回放不预测竞买人响应，预算模块不从前两项推导流量。峰前耗尽表示潜在机会损失，未估算实际损失金额。仅使用脱敏数据。

## 资源索引

- `engine.py` 命令行引擎与内置演示
- `test_engine.py` 标准库回归测试
- `SKILL.md` 参数、边界与示例
