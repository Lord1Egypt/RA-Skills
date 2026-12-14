---
displayName: 产线测试规范生成
name: embedded-production-test
version: 1.2.0
description: "Generates a four-layer production test spec: L1 functional check, L2 burn-in, L3 thermal cycling and cold start, L4 ESD sampling, with procedures and pass criteria."
license: MIT-0
examples_en:
  - Draft a test spec for a small pilot run
  - What extra tests does a battery plus wireless wearable need
  - At what defect rate should we stop the line
---



# 产品出厂测试方案（embedded-production-test）

产线测试规范的**基础骨架**：L1→L4 四层模板，每项带操作方法与判定标准（判定值按产品规格填空）。
与 PC 侧单元测试互补但覆盖面不同：单测管纯函数，本技能管**板级与量产**。

## 何时使用

- 新产品打板回来、准备小批量试产 → 生成 L1 规范
- 试产量产化 → 补 L2 老化与 L4 ESD 抽检方案
- 设计验证 → L3 温循/低温启动试验方案
- 产线换硬件/固件版本 → 复查四层规范是否需要增删

## 四层结构

| 层 | 时机 | 抽样 | 内容 |
|---|---|---|---|
| L1 功能全检 | 组装后 100% | 全检 | 上电电流/电源轨/时钟/通信/传感器/执行器/LED/按键/版本核对 |
| L2 老化 | L1 通过后 | 100% 或抽检 | 监控项（心跳/电流漂移/温度/复位计数）+ 老化后复测 |
| L3 温循/环境 | 设计验证+抽检 | 抽检 | 高低温循环、低温启动（常被漏掉的必测项） |
| L4 ESD 抽检 | 季度/改版后 | 抽检 | 放电位置/等级/A·B 性能判据分级/破坏品处置 |

## 要判断什么，读哪一册

| 要做的判断 | 读哪一册 |
|---|---|
| 这块板带无线/电池/电机/屏/音频/通信口，L1 通用九项之外还要加什么 | `references/测试项增补矩阵.md` §一（6 类形态 × 每项测法+判定量级+产线坑） |
| 一批货怎么判合格：FPY、复测通过率、Cpk、批次停线 | 同上 §二 |
| 治具与设备要满足什么（校准有效期/防呆/编号追溯） | 同上 §三 |
| 新加一项怎么写才不至于在产线失效（四要素） | 同上 §四 |
| 四层模板全文与记录字段 | `references/量产测试规范模板.md` |

## 规范生成工具（判定值填空 → 输出完整规范）

```bash
python scripts/spec_gen.py --board "板名" --model "型号" \
    --i-min 0.05 --i-max 0.8 --temp-max 75 \
    --low-temp -20 --high-temp 70 \
    --burn-hours 48 --esd-kv 4 \
    --profile 产线 --form wireless,battery -o spec_prod.md
```

- **两条产线一份证据**：`--profile 产线` 只含 L1/L2（发产线执行，节拍优先）；`--profile 工程`（默认）含全部四层 L1-L4（设计验证用）
- 生成版自带**通用记录字段节**（设备编号/校准有效期/批次号——没有它测试记录不可追溯）
- L1 节拍上限默认 2 分钟/台，`--takt` 按产线实际改
- 判定值全部命令行传入（来源三选一：设计规格书/评审纪要/试产实测），生成后人工复核一遍再发产线。全部参数见 `--help`。
- **`--form` 按形态增补 L1 测试项**：`wireless`（发射功率/灵敏度/频偏/天线一致性/吞吐丢包）、`battery`（充电电流/截止电压/过放保护/待机电流/温升）、`motor`（空载/堵转/转速/转向/噪声）、`display`、`audio`、`comm`（USB/以太网/CAN/RS485），可逗号组合。增补项**只出测试项名称，判定值留空待填**——参考量级在增补矩阵里，不写进脚本，避免把别家的数当成自己的规格。形态名写错直接拒绝生成（不静默忽略）。
## 使用流程

1. 读 `references/量产测试规范模板.md`（四层完整模板，判定值标 `________` 待填）
2. 按产品规格书逐项填判定值——**每个空都有来源要求**（设计规格/评审纪要/试产实测，不抄别家）
3. 生成产线版规范（只留 L1/L2），工程版（加 L3/L4）
4. 硬件或固件版本变更 → 复查测试项增删后升版规范

## 铁律

- **没有判定标准的测试不算测试**——每项必须写"多少算过"
- **固件版本必须记录**——版本不可追溯的测试记录等于白测
- ESD 测试后的机器不得混入良品出货
