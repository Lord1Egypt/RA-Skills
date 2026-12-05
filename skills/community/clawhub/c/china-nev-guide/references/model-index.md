# 资料索引｜v0.5.313

全系目录快照为 2026-11-21，全新 Lafa5 另有 2026-11-27 上市复核。历史逐字段资料以 2026-11-11 快照为主。

## 先按车系查购车资料

[官网全系目录](official-buying-catalog.md)保留 11 月 21 日的 65 条历史指导价。默认预算筛选以 11 月 27 日上市的 5 款全新 Lafa5（含 630 Ultra）替换旧有 7 款，得到 63 条初筛价。两种数量均按版型价格记录统计。回答当前怎么买时，请核对目标版型是否接受厂家新单或有当地可交付库存。[逐版选配价格](official-order-matrix.md)收录 50 个选配器版型，另有 Lafa5 两个已验证的预览组合。

| 车系 | 参数和选配 | 公开权益、金融证据 |
|---|---|---|
| A05、B01、B10 | [逐版参数](official-trim-specs.md)、[选配价格](official-order-matrix.md) | [配置明细样本](november-configurator-offers.md)，月供及金融适用条件待核 |
| A10 | [逐版参数](official-trim-specs.md)、[选配价格](order-a10.md) | [官方订购批次与金融礼](official-offer-terms.md)，实际合同待核 |
| C10、C11、C16 | [纯电逐版参数](official-ev-specs.md)、[增程参数](official-trim-specs.md)、[选配价格](official-order-matrix.md) | [配置明细样本](november-configurator-offers.md)，月供及金融适用条件待核 |
| D19、D99 | [纯电逐版参数](official-ev-specs.md)、[增程参数](official-trim-specs.md)、[选配价格](official-order-matrix.md) | [配置明细样本](november-configurator-offers.md)，月供及金融适用条件待核 |
| 全新 Lafa5（560／640 Pro、Max 及 630 Ultra） | [上市版型、参数和选装试算](order-lafa5.md#2026-11-27-全新-lafa5-上市) | [当批订购细则](https://www.leapmotor.cn/LAFA5-subscribe-rules.html?platform=web)，按实际定购日和合同复核 |
| 旧款 Lafa5 与 Ultra | [逐版参数](official-ev-specs.md)、[配置预览与实测选配](order-lafa5.md) | [Lafa5 盲订活动](official-offer-terms.md)，Ultra 资格及两页金融合同待核 |
| T03、C01 | [指导价与车型页参数](t03-c01-buying.md)，逐版参数及订购资源待核 | 对应活动及金融方案待核 |

以下逐字段矩阵与来源统计仅对应原版 C 系资料。

## 按问题找资料

| 用户问什么 | 查哪份 |
|---|---|
| 某版本的价格、续航、电池、功率、补能、座位 | [全系指导价](official-buying-catalog.md)、[纯电参数](official-ev-specs.md)与[逐版参数](official-trim-specs.md)。C 系旧字段回查 [17 版本配置矩阵](trim-comparison.md) |
| 贵一万买到什么、五座六座差在哪、增程比纯电贵多少 | [差价与配置增量](trim-deltas.md) |
| 激光雷达版能不能用某项功能、是否需 OTA | [辅助驾驶证据表](adas-matrix.md) |
| 预算内选什么、怎么问诊 | [需求问诊与候选筛选](buyer-intake.md) |
| 落地多少钱、购置税怎么算、补贴能不能叠 | [落地成本与报价拆解](purchase-cost.md) |
| 能不能装桩、冬天高速能跑多远 | [补能可行性与实际续航](charging-and-range.md) |
| 一家人怎么试、婴儿车放不放得下 | [家庭用车试驾与实车核验](family-test-drive.md) |
| 质保条款、首保与救援、服务网点、流量与软件、订车交付 | [质保与服务权益](ownership-and-order.md) |
| 回答的规则与禁忌 | [回答范式与自检](answer-patterns.md) |
| 术语口径 | [口径术语表](glossary.md) |
| 来源清单、读取深度、级别 | [sources.json](sources.json)、[来源与更新规则](source-policy.md) |

## 车系覆盖

| 车系 | 资料 | 版本数 | 价格来源级别 | 主要边界 |
|---|---|---:|---|---|
| C10 | [model-c10.md](model-c10.md) | 4 | L1 | 智享版智驾芯片与感知数量未确认；AR-HUD 归属为争议项 |
| C11 | [model-c11.md](model-c11.md) | 5 | 纯电 L1，增程 L1\* | 增程的雷达型号与传感器数量未确认；后备箱与扬声器数量冲突 |
| C16 | [model-c16.md](model-c16.md) | 8 | L1 | 尊享版 AR-HUD 未确认；后备箱两源冲突；官方明示部分功能可能待 OTA |

合计 17 个版本，均为中国市场 2027 款，上市 2026-06-16。来源共 **46 条**（去重 45 个 URL），其中 `full-text` 5 条、`partial` 40 条、`blocked` 1 条。**来源条数不等于独立证据数**：只有 5 条读到了可逐字引用的正文。

质保与服务的覆盖是**分车型**的：C11 有《车主基础服务权益告知书》全文，C10 与 C16 的同名文件本次未找到（按同名规则尝试 404），基础质保条款属未确认，不得用 C11 数值替代；C11 那份也未标版本与生效日期，引用须带时间限制。详见 [质保与服务权益](ownership-and-order.md) 第七节的缺口表。

## 价格来源级别

| 级别 | 含义 | 分布 |
|---|---|---|
| L1 | 官方车型页可复现，且配置库一致 | 15 个版本 |
| L1\* | 官方页曾读取到，但独立复核未重现；配置库有同值登记（间接、通用入口，**不构成独立复核**） | C11 增程 2 个版本 |
| L2 | 仅配置库，无官方页证据 | 0 |
| L3 | 仅经销商页或媒体 | 0 |

级别**只作用于价格**。电池、芯片、传感器数量等字段的证据强度各自不同，见 [辅助驾驶证据表](adas-matrix.md) 与车型文档。

## 车型身份规则

“C10”“C11”“C16”只表示车系，不足以唯一确定动力、年款、座位数或配置。回答配置、续航、价格、辅助驾驶与质保前，先确认：

1. **市场**：中国／海外（本站只整理中国市场）。
2. **年款**：如 2027 款。年款不等于上牌年份或购车年份。
3. **动力**：增程／纯电。
4. **配置等级**：智享版、尊享版、激光雷达版、激光雷达智尊版。
5. **座位**：C16 区分五座和六座，D19 也有六座和七座。其他车系按同动力、同版型的参数表核对。
6. **口径**：指导价／成交价；CLTC／WLTC；标配／选装；已交付／计划 OTA。

## 其他问题

其他年款、停售历史、车主手册、故障码、售后维修及竞品规格按当次找到的原文核验。只见到相似车型时，交代具体缺少的字段。

[官网纯电逐版参数与选配](official-ev-specs.md)补充 C10、C11、C16、D19、D99、Lafa5 和 Lafa5 Ultra。
