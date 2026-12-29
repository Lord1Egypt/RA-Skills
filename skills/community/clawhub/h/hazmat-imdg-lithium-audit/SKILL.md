---
name: hazmat-imdg-lithium-audit
display_name: "海运/空运危险品（IMDG / IATA）隔离配载禁忌校验与锂电池瓦时（Wh）限额合规审计器"
version: "1.0.0"
description: "Offline package screening for maritime segregation, air lithium limits and declared quantity caps."
description_zh: "离线预筛海运同箱同舱隔离、空运电池限额、包装等级与限量或例外数量。"
---
# 海空危险品装箱单预筛

仅供物流辅助预筛，非认证危险品托运申报或最终合规审核。全部规则、默认及输入阈值均为**拟议 / PENDING_POLICY_PARAM**。
用于订舱前检查，不计算滞箱费或零担运费。须按运输日期复核适用版本、具体 UN 条目、特殊规定和承运人差异。

## 使用示例

Python 3.10+，在技能目录执行。必须二选一 `--demo` 或 `--input <path.json>`。
`--format json|md` 默认 md。成功返回 0，加 `--strict-exit` 后 CRITICAL 返回 2，WARN 和 CLEAN 仍为 0。参数或输入无效返回 1。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input manifest.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 manifest.json。结果 CLEAN，单芯 20 Wh，整件 80 Wh，退出 0。

```json
{
  "items": [
    {
      "id": "P1", "mode": "PAX", "un": "UN3481", "class": "9", "pg": "NA",
      "net_kg": "1.2",
      "lithium": {
        "packing": "with", "unit": "cell", "count": 4, "profile": "small",
        "voltage_v": "4", "capacity_ah": "5", "soc_pct": "30"
      }
    }
  ]
}
```

## 输入约定

仅接受下列字段，拒绝重复键。字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（包括 JSON 转义后解码出的字符）。
根对象必填 items 数组（1–300 个独立同质包件，每件一行）。
可选 incompatible 为互不重复的海运 ID 二元数组列表，如 `[["A","B"]]`，禁止自配、未知引用。仅共享位置时触发。
标识以 ASCII 字母开头，后接字母数字、下划线或短横线，总长 1–32，区分大小写。
计量值用 JSON 数字或普通十进制字符串，正数且小于 10 亿，最多 9 位小数。字符串整数部分为 1–9 位 ASCII 数字，允许前导零。
SoC 和数量上限可为零，负零按零处理。数字和字符串均拒绝科学计数法、非有限数和前导加号。

|items 字段|规则|
|---|---|
|id / mode|唯一脱敏标识，运输方式 SEA 海运、PAX 客机、CAO 货机|
|un / class|UN 加四位 ASCII 数字，排除 UN0000。类别为字符串 1.1–1.6、2.1–2.3、3、4.1–4.3、5.1–5.2、6.1–6.2、7、8、9|
|pg / expected_pg|必填申报等级 I、II、III、NA（不适用），可选 expected_pg 为同枚举条目要求，冲突报 PG_CONFLICT|
|net_kg|整件危险品净重，电池件仅计电池净重，排除设备及外包装|
|container / hold|仅 SEA 至少给一个位置标识，同箱最多对应一舱，已知舱号自动补齐|
|quantity / limit_kg|quantity 默认 NORMAL，不得给上限。LQ 或 EQ 必须给经人工核准的整件净重上限 limit_kg，0 表示禁止|
|lithium|仅 UN3480、UN3481、UN3090、UN3091 必填对象，须为 9 类且 pg 为 NA，通用 LQ/EQ 路径拦截|

lithium 必填 unit（cell 或 battery）、count（JSON 整数 1–1000000）和 packing。
UN3480、UN3090 用 alone 独立运输，UN3481、UN3091 用 with 与设备同包或 in 安装在设备中。
包装方式与 UN 不符、类别非 9 或 pg 非 NA 时，报 LI_CONFLICT（CRITICAL）。
即使冲突，仍按 UN 区分离子与金属，按申报的 packing 独立判定 SoC 等级、客机禁运和空运净重上限。
UN3480/3481 必填单体 voltage_v 和 capacity_ah，空运另填 soc_pct（0–100）。
UN3090/3091 仅填单体金属锂含量 lithium_g 作为计量参数，整件锂含量不得超过净重。
空运另必填 profile（small 小型路径或 full 全规路径）。海运不接受 profile 或 soc_pct。

## 判定边界

依据 IMDG 42-24 第 7.2.4 通用表及 IATA 2026 电池指南建立拟议预筛。各项独立累计。
海运所有同箱或同舱对逐一检查，同箱优先。不同位置不推断距离。

**人工复核 LQ/EQ 隔离豁免**。即使两件净重都未超过各自的 limit_kg，仍按通用表和显式不相容对检查隔离。
任一件为 LQ 或 EQ 时，SEGREGATION 消息会提示未应用豁免，须人工复核适用条件。该提示不改变判定等级。

|条件|处理|
|---|---|
|表码 1 远离、2 隔离|同箱 CRITICAL，仅同舱 WARN 复核距离|
|表码 3 完整舱室隔开、4 纵向完整舱室隔开|同箱或同舱 CRITICAL|
|X、*|WARN，分别查具体条目、爆炸品配装组|
|显式 Incompatible|共享位置 CRITICAL，保留原表码|
|LQ/EQ 净重、空运电池净重、small 单体|低于或等于上限不触发，超过 CRITICAL|
|单体 Wh = V × Ah，或单体 g|small 电芯/电池分别 20/100 Wh 或 1/2 g。整件乘 count，不按整件套单体限额|
|alone 独立电池|PAX 禁运（CAO_ONLY，CRITICAL，上限 0，不另报 AIR_MASS），CAO small 离子 10 kg、金属 2.5 kg，full 35 kg|
|with 与设备同包或 in 装入设备|PAX 5 kg，CAO small 5 kg、full 35 kg|
|离子空运 SoC > 30%|alone 一律 CRITICAL。with 在 full 或单体 > 2.7 Wh 时为 CRITICAL，否则 WARN。in 一律 WARN。SoC ≤ 30% 均不触发|

full 不套用 small 单体门槛。海运电池仅核算及检查声明一致性。等级、锂电池声明冲突或锂电池使用 LQ/EQ 均为 CRITICAL。
不自动查验 UN 是否存在、非电池类别与等级映射、次要危险性、豁免、内包装、毛重、体积、件数限制、测试证明或批准文件。
不处理混装包件、空运隔离或非电池普通空运限额。CLEAN 仅表示未命中预设规则。

## 输出

JSON 根字段 policy、disclaimer、status（CRITICAL 优先于 WARN 再到 CLEAN）、packages、pairs、alerts。
计量结果用定点字符串，Decimal 精度 60，ROUND_HALF_UP，按精确值比较。count 保留整数。

- packages 每项含 id、mode、un、class、pg、net_kg、quantity 及适用的 container、hold、expected_pg、limit_kg。
  电池另含 unit、count、packing、measure（Wh 或 g）、per_unit、package_total。
  空运电池另含 profile、air_cap_kg（禁运为 0），small 另含 unit_cap，离子空运另含 soc_pct、soc_cap_pct。
- pairs 每项含 ids、scope（container 或 hold）、location、symbol（原表码）、rule（实际隔离提示）。
- alerts 每项含 level（WARN 或 CRITICAL）、code、ids、message。
  code 为 SEGREGATION、PG_CONFLICT、QUANTITY、LI_QUANTITY、LI_CONFLICT、UNIT_LIMIT、SOC、CAO_ONLY 或 AIR_MASS。
- md 输出中文包件表及隔离与风险提示。

## 资源索引

- `engine.py` 离线 CLI、隔离表、内置演示
- `test_engine.py` 边界、异常和进程退出码测试
- `SKILL.md` 输入契约和示例
