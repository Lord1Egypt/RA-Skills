---
name: cdn-chr-p95-egress-calc
display_name: "CDN 缓存命中率（CHR）、回源保护与 95 峰值带宽 vs 流量双计费账单激增核算器"
version: "1.0.0"
description: "Compare monthly tiered traffic and P95 bandwidth costs and simulate burst exposure."
description_zh: "用整月五分钟带宽核算两种合同费用、缓存命中率、回源削减和突发账单增量。"
---
# CDN 账单与回源试算

适用于合同选型、缓存排查和热点预演。仅为辅助试算工具，不构成最终审计结论，须按合同复核。
所有示例、费率、剔除规则和告警阈值均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在本技能目录运行 Python 3.10+。将下面的 JSON 保存为 input.json。

```json
{
  "month": "2026-06",
  "samples": [
    {"id":"A","start":0,"slots":8280,"mbps":100},
    {"id":"B","start":8280,"slots":360,"mbps":200}
  ],
  "tiers": [
    {"upto_gb":30000,"usd_per_gb":"0.04"},
    {"upto_gb":null,"usd_per_gb":"0.03"}
  ],
  "commit_mbps":100,
  "commit_rate":10,
  "overage_rate":15,
  "cache":{
    "hit_gb":16875,"requests":1000000,"hit_requests":850000,
    "shield_pct":40,"query_bust":true,"cookie_bust":false
  },
  "burst":{"start":0,"slots":72,"multiplier":5}
}
```

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json
```

--demo 与 --input 二选一。--format 可取 json（默认）或 md。

|结果|默认退出码|加 --strict-exit 的退出码|输出|
|---|---|---|---|
|无告警或仅 WARN|0|0|标准输出报告|
|含 CRITICAL|0|2|标准输出报告|
|请求与字节命中量冲突|1|2|仅标准错误，无法生成报告|
|参数、文件、JSON、字段类型或范围等输入错误|1|1|仅标准错误，优先于冲突判定|

示例与演示相同，字节命中率 50%，严格模式返回 2。
基线 33.75 TB，P95 为 100 Mbps，带宽费 1000.00 美元，流量费 1312.50 美元。
六小时突发后带宽费不变，流量费增加 72.90 美元。

## 输入约定

UTF-8 JSON（可带 BOM），示例中所有字段必填，拒绝重复键和额外字段。所有字段名和字符串值均不允许
C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），包括转义后出现的字符。
数值接受 JSON 数或普通十进制字符串，两者都禁止科学计数法。数值须非负、小于 10 的 18 次方，
整数部最多 18 位，若有小数点则小数部为 1 至 12 位。数字使用 ASCII 0 至 9，允许负零。
数值字符串允许前导零，不允许加号或空白。布尔值不能充当数字。

- month 为公历 YYYY-MM（0001 至 9999 年）。按固定时区、每日 288 点计算。
- samples 按时间排列。id 为区分大小写的唯一标识，英文字母开头，后接字母、数字、下划线或短横线，总长 1 至 32。
  start 是月初起算的整数点号，slots 为连续正整数点数，mbps 为每点五分钟平均 Mbps。
  可逐点传入或合并相邻等值点。必须从 0 连续覆盖整月，不得重叠、缺失或越界，总流量须为正。
- tiers 为 1 至 100 档累计上限 upto_gb 和单价 usd_per_gb（美元/GB），上限从正值严格递增，仅末档为 null。
- commit_mbps 为保底 Mbps，commit_rate 和 overage_rate 分别为保底和超额的月单价（美元/Mbps）。
- cache.hit_gb 为边缘命中字节折算的十进制 GB，requests 为正整数总请求，hit_requests 为整数命中请求。
  命中超过总量属于输入错误。各项均合法时，零命中请求却有命中字节，或全部请求命中却有未命中字节，
  均为数值冲突。允许零字节响应，因此部分请求命中时命中字节可以为零或等于总字节。
  shield_pct 是保护层合并回源所削减的未命中字节百分比（0 至 100）。
  query_bust 和 cookie_bust 为已确认缓存失效的布尔标记，不扫描文本。
- burst.start 和 slots 与采样点同口径，区间须在月内。multiplier 至少为 1。

## 计算与边界

按 Mbps 求和乘 300 再除 8000 得 GB，1000 GB 为 1 TB。降序剔除 floor(点数 × 5%) 点，
取剩余最大值，同值按点计。流量费分档累加，带宽费为保底量乘保底价加超额量乘超额价。
各月总价按 ROUND_HALF_UP 到美分后比较和相减。突发将区间替换为原月最大 Mbps 乘倍数，重算两份报价。

|条件|结果|
|---|---|
|P95 ≤ 保底 / > 保底|只收保底 / 对差额收费|
|字节或请求 CHR < 60%|对应指标 CRITICAL|
|60% ≤ CHR < 80% / ≥ 80%|WARN / 无该项告警|
|查询串或 Cookie 失效标记为真|对应项 WARN|
|突发点数 ≤ 剔除点数 / > 剔除点数|未超过 / 超过窗口|
|重算 P95 上升|WARN，即使突发本身未超窗口|

两种 CHR 分别按命中量除总量，按原值判定，百分数显示最多六位小数，ROUND_HALF_UP。
Markdown 会提示舍入可能使显示值恰好等于阈值。例如仅将示例 hit_gb 改为 "20249.999999999999"，
字节命中率显示为 60%，原值仍低于 60%，因此 BYTE_CHR 为 CRITICAL。
回源量为总 GB 减命中 GB，保护层削减量为回源量乘 shield_pct 再除 100。
保护比例由调用方估计。仅计算基线回源，不推断突发命中率，不含回源费、税或其他附加费。

## JSON 输出

点数、点号和分钟为整数，判定为布尔值，其他标量为字符串。金额固定两位美元。

- policy、disclaimer、month、sample_count、dropped、grace_minutes 分别为参数标记、声明、月份、总点数、剔除点数和对应分钟。
- base 和 projected 分别为基线和模拟账单，均含 gb、tb、p95_mbps、overage_mbps、p95_usd、traffic_usd、
  recommend（P95、TRAFFIC 或 TIE）、savings_usd（两价绝对差）。
- cache 含 byte_chr_pct、request_chr_pct、origin_gb、shield_pct、saved_gb、protected_origin_gb（削减后）。
- burst 含 start、slots、multiplier、target_mbps、exceeds_window、p95_rises、delta_p95_usd、delta_traffic_usd。
- alerts 为对象数组，含 level（WARN 或 CRITICAL）、code（BYTE_CHR、REQUEST_CHR、QUERY_BUST、COOKIE_BUST、P95_RISE）、message。

## 资源索引

- engine.py 提供 CLI 和 calculate(data)。
- test_engine.py 提供 unittest 回归测试与文档示例校验。
