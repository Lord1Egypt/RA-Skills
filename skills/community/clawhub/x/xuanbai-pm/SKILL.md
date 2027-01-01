---
name: xuanbai-pm
display_name: "玄白工坊 · 活动 PM 报价助手"
version: "2.0.3"
description: "公关活动与会展项目经理全链路技能（离线开箱即用 + 可选云端引擎）：无需登录即可在本地完成 P0 七问需求审计、输出单层计税合规报价单骨架、对已有报价单做 9 组排雷体检、反推总价封顶折扣并生成活动执行 12 件套落地表格；需要云端结构化参考报价包时可按需连接云端。"
---

# Xuanbai PM（活动项目经理）全链路工作台技能

本技能遵循 **「离线即用第一原则（Standalone-First）+ 可选云端扩展」** 双层模式：
- **离线开箱完整可用（0 门槛、无需注册、无需 API Key）**：用户安装后即可直接在当前客户端完成 **P0 七问防漏项审计**、**合规对客报价架构表输出**、**已有报价单 9 组排雷体检**、**总价封顶等比压价计算**，以及 **活动执行 12 件套全套落地文档（物料表 / 设计尺寸表 / Timelist / Rundown / 报馆表 / 主持串词大纲等）**。
- **可选云端进阶引擎**：需要自动化云端参考报价结构生成时，可通过 `scripts/xuanbai-pm.mjs` 或远程 MCP 连接云端服务。

---

## 离线完整工作流（默认直接执行，无需登录）

收到用户的活动策划、报价制作、报价审核体检、压价反推或现场执行筹备需求后，先加载以下 3 份内置一线行业规范：
- P0 七问前提门槛：[references/p0-seven-questions.md](references/p0-seven-questions.md)
- 报价财务合规铁律与 9 组排雷体检表：[references/budget-compliance-rules.md](references/budget-compliance-rules.md)
- 活动执行 12 件套交付清单：[references/exec-pack-checklist.md](references/exec-pack-checklist.md)

### 第 1 步：核齐 P0 七问（防漏项门禁）
动工前先对照 [references/p0-seven-questions.md](references/p0-seven-questions.md) 核验 7 项硬前提（缺失项必须先追问或在表中显式标注 `【推算待确认】`）：
1. 活动类型（新品发布会 / 峰会 / 经销商大会 / 快闪巡展 / 晚宴）
2. 行业或品牌调性
3. 参会人数规模
4. 活动日期与搭建/彩排/正式总天数
5. 落地城市与场地类型（酒店宴会厅 / 会展中心 / 商业综合体中庭）
6. 主舞台尺寸与 LED 主屏尺寸
7. 目标含税预算范围（选填）

也可在本地运行零联网校验脚本：`node scripts/xuanbai-pm.mjs validate-p0 --event-type "<类型>" --city "<城市>" --headcount <人数> --days <天数> --stage "<舞台>" --led "<LED屏>"`。

### 第 2 步：按场景离线直接交付专业成果（4 选 N）
- **场景 A · 从零搭建合规报价架构**：依据 [references/budget-compliance-rules.md](references/budget-compliance-rules.md) 输出 6 大板块完整 Markdown / CSV 对客报价结构表（严格执行明细全未税、单层计税、5% 不可预见费不计自身基数、场馆固定费 0 加价透传单列、施工押金表外隔离；未知地方实价标 `【待核价】` 绝不拍脑袋编造）；
- **场景 B · 已有报价单排雷体检**：逐项按 A–I 九组清单检查用户发来的报价单，输出具体错误行号、风险等级（P0/P1）与修改建议；
- **场景 C · 总价封顶科学压价**：严格按先扣税、剥离场馆刚性透传项、对可调项统一系数等比下调公式，给出新旧对比表；
- **场景 D · 输出执行 12 件套**：对照 [references/exec-pack-checklist.md](references/exec-pack-checklist.md) 直接生成物料清单、设计像素尺寸表、Timelist 总表、秒级 Rundown Cue 表、报馆费用表及主持串词大纲（未知嘉宾头衔统一标 `【待确认】` 绝不编造）。

---

## 可选进阶：连接云端合规报价引擎

仅当用户明确要求调用云端自动化报价接口时，执行以下可选命令：
1. 检查登录状态：`node scripts/xuanbai-pm.mjs whoami`（未登录可运行 `node scripts/xuanbai-pm.mjs login`）；
2. 调用云端生成：`node scripts/xuanbai-pm.mjs cloud-quote --event-type "<类型>" --city "<城市>" --headcount <人数> --days <天数> --stage "<舞台>" --led "<LED屏>" --out ./pm-output`。

---

产品主页与文档：https://xuanbaislide.com
