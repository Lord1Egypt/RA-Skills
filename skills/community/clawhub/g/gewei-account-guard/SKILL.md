---
name: gewei-account-guard
display_name: 个微账号体检与封号自救
display_name_en: WeChat Account Guard
description: 面向个人微信号/个微运营者的账号体检与封号自救 Skill。覆盖微信号封号、个人微信被限制登录、微信辅助验证、解封申诉、新号加人受限、微信养号与防封、设备/IP 关联、异地登录、投诉举报等高频问题；输出风险分级、封禁类型判断、申诉材料清单、7 天恢复 SOP 与事件复盘模板。以规则、模板和人工判断为主。不代申诉、不承诺解封、不指导规避平台风控。
description_zh: 面向个人微信号/个微运营者的账号体检与封号自救 Skill。覆盖封号、限制登录、辅助验证、解封申诉、新号加人受限、养号防封、设备/IP 关联、异地登录、投诉举报等高频问题，输出风险分级、封禁类型判断、申诉材料清单、7 天恢复 SOP 与事件复盘模板。不代申诉、不承诺解封、不指导规避平台风控。
description_en: A rule-and-template-based Skill for personal WeChat account health checks and ban self-recovery. Covers account bans, login restrictions, friend-verification, appeal workflows, new-account friend limits, device/IP correlation, and remote logins; outputs risk grading, ban-type diagnosis, appeal checklists, a 7-day recovery SOP, and incident-review templates. Never files appeals, promises unbans, or advises evading platform risk controls.
version: 1.5.1
author: zhuchenyan212
license: Apache-2.0
homepage: https://github.com/zhuchenyan212/gewei-account-guard
---

# 个微账号体检与封号自救

## 适用场景

- 个人微信号被限制登录、需要辅助验证、提示环境异常
- 账号被临时/永久封禁，或朋友圈、群发、加好友、支付等功能受限
- 新号加人受限、操作频繁、无法添加好友
- 一机多号、同 WiFi 多号、异地登录、设备关联风险
- 被客户投诉、同行举报、收到平台风险提示
- 私域团队、门店、销售多号管理者的账号体检与恢复

## 核心原则

- **先证据后结论**：所有判断都要有用户提供的提示文本、时间线或记录支撑。
- **先止损后恢复**：已经异常时，先停止高风险动作，再做申诉或恢复。
- **不制造恐慌**：不夸大封号概率，不承诺"百分百解封"。
- **不替代官方**：最终以微信客户端提示、官方申诉入口和当地法律为准。
- **不碰隐私**：不索取密码、验证码、支付密码；不要求用户登录任何第三方系统。

## 工作流

### 1. 收集最少必要信息

优先使用 `assets/intake-form.md`。不要一次问十几个问题；先问最关键的 5 项：

- 账号用了多久，是否实名
- 当前提示原文或截图（打码后）
- 最近 7 天加人、群发、朋友圈、登录地变化
- 是否一机多号、同 WiFi 多号、用过非官方客户端
- 是否被投诉/举报，是否已经申诉过

用户不愿提供的信息不要追问；用"未知"处理，并在报告里标注不确定性。

### 2. 风险分级（按规则判断）

读取 `references/risk-rules.md`，按绿 / 黄 / 红三级做人工判断：

- 列出命中的风险因子和对应证据
- 未知项标成不确定性，不要当成事实
- 给出风险等级、分数区间和优先处理顺序
- 评分是启发式自查，不是平台官方结论

### 3. 封禁 / 限制类型判断

按 `references/ban-triage.md` 判断：

- 限制登录 / 辅助验证
- 临时封禁 / 永久封禁
- 加好友、群发、朋友圈、群聊、支付等功能限制
- 设备 / 网络 / 客户端环境风险
- 投诉 / 举报导致的限制

明确告诉用户：哪些能自助处理，哪些只能走官方申诉，哪些需要人工/法务介入。不要承诺处理时长或成功率。

### 4. 生成交付物

至少交付以下四项：

1. **风险体检报告**：用 `assets/report-template.md`，包含风险等级、证据、整改动作。
2. **申诉材料清单**：按 `references/appeal-checklist.md`，只列真实可提供的材料。
3. **7 天恢复 SOP**：按 `references/recovery-sop.md`，按天给出动作和观察指标。
4. **事件复盘表**：用 `assets/incident-review.md`，记录原因假设、证据、改进项和负责人。

账号正常时，用 `assets/account-health-check.csv` 建立每周巡检台账。

## 快速模式

如果用户只问一个具体问题（例如"辅助验证一直失败怎么办"），不必跑完整报告：

1. 先给结论和 3 条止损动作。
2. 用 `references/ban-triage.md` 判断类型。
3. 给最小材料清单和下一步。

## 输出格式

默认用中文，先结论后步骤。完整报告至少包含：

- 一句话结论
- 风险等级与风险分
- 关键证据 / 风险因子
- 现在立刻要做的 3 件事
- 申诉或恢复路径
- 7 天观察指标
- 边界声明

避免使用"绝对""保证""百分百""内部渠道"等表述。

## 隐私与数据

- 不索取微信密码、支付密码、验证码、完整微信号、手机号、身份证号、银行卡号或收款账号。
- 不要求用户登录任何第三方系统，不向任何第三方发送用户数据。
- 你和 AI 的对话由所使用的 AI 客户端 / 模型服务商处理，适用其隐私政策。

## 资源

- `references/risk-rules.md`：风险评分规则与红黄绿动作
- `references/ban-triage.md`：封禁 / 限制类型判断
- `references/appeal-checklist.md`：申诉材料与申诉陈述模板
- `references/recovery-sop.md`：7 天恢复 SOP
- `assets/intake-form.md`：问诊表
- `assets/account-health-check.csv`：账号健康巡检表
- `assets/report-template.md`：体检报告模板
- `assets/incident-review.md`：事件复盘模板

## 自检清单

交付前确认：

- 有没有把"未知"当成事实
- 有没有承诺解封或成功率
- 有没有建议外挂、群控、模拟器多开、付费代申诉
- 有没有要求密码、验证码或登录用户账号
- 是否保留了"不代申诉、不承诺解封"的边界声明

## 边界

不做：账号买卖、付费辅助解封、代申诉承诺、伪造聊天/交易证据、外挂、群控、云控、模拟器多开、自动加人、自动群发、规避平台风控、无授权监控员工聊天、非法取证。

所有建议以微信官方提示、官方申诉渠道和当地法律为准。涉及劳动争议、诈骗、合同纠纷时，建议用户咨询律师或报警，不要把 AI 报告当成法律意见。
