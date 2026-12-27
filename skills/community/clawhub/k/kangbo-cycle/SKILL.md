---
name: kangbo-cycle
description: "康波周期定位与逆向决策。当用户询问市场处于哪个周期阶段、康波位置、市场温度、是否泡沫或危险信号、该进攻还是防守、暴跌后如何买入时，需要结合周金涛康波嵌套周期与霍华德·马克斯《周期》的周期定位与逆向决策框架，并调用实时金融数据做综合研判。不触发：个股财报深度、纯技术指标、短线交易、具体价位预测、无数据空谈。"
description_zh: "康波周期定位与逆向决策：判断周期阶段、市场温度与买卖时机"
description_en: "Kondratieff wave cycle positioning and contrarian decision framework for market timing"
version: 1.0.0
metadata:
  cangjie.generated-by: cangjie-tools v2.5.0
  cangjie.variant: single
  cangjie.bundle-id: bundle.kangbo-cycle
  cangjie.capability-count: 5
  cangjie.entrypoint-count: 1
---
# 康波周期 — 全书能力入口

## 触发与不触发

**适用**：与本书能力域相关的咨询与任务（见下方路由表的意图列）。
**不适用**：
- 个股财报深度、估值建模与同业比较
- 纯技术指标、K 线形态、短线择时
- 具体买卖价位、目标价、杠杆倍数
- 没有市场、日期、数据口径的空泛判断

## 核心原则（常驻速览，概览类问题读到这里即可回答）

1. 先定位现在，再谈动作；不知道未来会去哪，但必须搞清楚现在在哪。
2. 康波长波给战略背景，马克斯中短周期给战术位置，两者不可互相替代。
3. 只押概率与模式，不押精确幅度与时点；禁用必然、永远、将会。
4. 风险是资本永久损失与机会风险的合称；不买也要承担后果。
5. 别人越不谨慎，自己越谨慎；别人恐惧时进攻，但只在极端下注。
6. 底部只有事后才知道，分批买入优于等确认；情绪资本与财务资本缺一不可。

## 能力路由（先读本表，按意图加载 1 张能力卡）

| 用户意图 | 先读 | 补读/备注 |
|---|---|---|
| 判断当前市场周期阶段；判断康波位置；判断是否四周期共振；判断牛熊三阶段；判断历史时点预测是否应验、某时点被证伪后当前能否布局（先定位再谈动作） | references/capabilities/cycle-stage-positioning.md | references/capabilities/market-temperature.md、references/capabilities/bubble-danger-signals.md、references/capabilities/contrarian-action.md、references/capabilities/bottom-buying-discipline.md |
| 测量市场温度；判断估值是否极端；判断群体情绪是否过热 | references/capabilities/market-temperature.md | references/capabilities/cycle-stage-positioning.md、references/capabilities/bubble-danger-signals.md、references/capabilities/contrarian-action.md |
| 识别泡沫；列出危险信号；判断是否还能追涨 | references/capabilities/bubble-danger-signals.md | references/capabilities/cycle-stage-positioning.md、references/capabilities/market-temperature.md、references/capabilities/contrarian-action.md |
| 判断买还是卖；判断加仓还是减仓；判断进攻还是防守；大类资产配置方向 | references/capabilities/contrarian-action.md | references/capabilities/cycle-stage-positioning.md、references/capabilities/market-temperature.md、references/capabilities/bubble-danger-signals.md、references/capabilities/bottom-buying-discipline.md |
| 判断是否抄底；处理暴跌后补仓；建立底部买入纪律 | references/capabilities/bottom-buying-discipline.md | references/capabilities/cycle-stage-positioning.md、references/capabilities/market-temperature.md、references/capabilities/contrarian-action.md |

**非能力类查询**：
- 书名/作者/章节/整书概览 → references/overview.md
- 术语解释 → references/glossary.md
- 决策规则速查（不需要原文依据时） → references/cheatsheet.md
- 完整意图与关键词索引（本表未覆盖的意图先查这里） → references/capability-index.md

## 加载规则

- 每次任务先读本文件，再按路由表加载 **1** 张能力卡；任务明确跨域时最多加载 2 张。
- 概览/书名类问题不加载能力卡，用「核心原则」与 overview.md 回答。
- 路由表与 capability-index.md 都无法命中的意图，明确告知超出本书范围，不要硬套。

## 边界与判停

- 数据缺失时输出“待确认”，不得硬判阶段或温度。
- 用户使用杠杆且无备用现金时，停止买入建议，先做风险控制。
- 周金涛具体时点判断必须标注为 2016 年前观点；后人推演不得冒充本人观点。
- 若输出具体买卖或仓位建议，必须附固定免责声明。
