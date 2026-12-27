# Changelog

All notable changes to this skill will be documented in this file.

## [1.3.0] - 2026-12-21  第三轮轮询（rules.yaml 0.3.0 → 0.4.0，基于已发布的 1.2.0；已并入 1.2.1 的发布元数据修复）

- **新增 5 条句式规则**：
  - Markdown 粘贴残留 `markdown-residue`（P1，阈值 1）：单星包中文（\*斜体\*）/全角井号——维基百科 Signs of AI writing 2026-12 版清单把 leftover Markdown 列为新近 AI 文本最常见迹象之一（VoiceMoat 12 月博文转述）
  - 粗体当装饰 `bold-decoration`（P2，阈值 4）：`**加粗**` 散落正文——维基 formatting signs「bold scattered through prose」
  - 端水句式 `duanshui-formula`（P2，阈值 2）：「既要A也要B」「各有利弊，关键看场景」「取决于你的具体需求」——WaytoAGI《我终于搞懂了什么叫AI味》11 类清单第 10 条「标准答案感」（2026-12）
  - 动宾三连 `verb-object-triple`（P2，阈值 2）：「提升产品品质，优化服务体验，加强客户关系管理」——WaytoAGI 2026-12 提示词教程「假大空」型；humanizer-cn（xxjwxc/humanizer_cn）F 组「四字词排比」印证
  - 超长前置定语 `front-loaded-modifier`（P2，阈值 2）：中心名词前 18+ 字无标点定语链——WaytoAGI 520 万字语料实验：300 篇 AI 文章 179 篇命中；X @grisetio 12 月帖（名词堆叠，模型侧可压 23-54%）交叉印证
- **新增 3 条结构规则**（check_prose.py 同步实现）：
  - 零直引语 `quote-absence`（P2，正文 ≥600 字且「」『』“”零出现）——im-not-ai 语料对照：人类 8.7 处/千词 vs AI 0（bestgeneralaiagents 2026-12 humanizer 横评引述，维基 human-signs 节同列）
  - 全篇无长句 `long-sentence-absence`（P2，句子数 ≥12 且最长句 ≤40 字）——im-not-ai：100+ 字符长句人类密度是 AI 的 11 倍
  - 标点枯竭 `punct-monotony`（P2，正文 ≥800 字且标点种类 ≤4）——维基 2026-12 版记录的 em-dash 压制副作用：新模型连其他丰富标点也回避，逗号句号密度反超人类
- **版本同步**：SKILL.md / skill-card.md 1.2.0 → 1.3.0；rules.yaml 0.3.0 → 0.4.0
- **自测**：AI 味稿命中本轮 8 条新规则全部 + 旧规则大部分（回归）；真人稿零误杀
- **背景**：NeurIPS 2026 主赛道 177 篇投稿因 AI 写作痕迹过重被直接拒（12-07 开幕式公布）——AI 味检测已成学术与内容平台刚需；本轮另见维基把「同义词轮换」也归入历史指标（同义词轮换 = 旧模型重复惩罚机制的产物）

## [1.2.1] - 2026-12-21

- 发布元数据修复：恢复 ClawHub 展示名 `AI味检测（中文·离线）`，功能与规则无变更。

## [1.2.0] - 2026-12-15  第二轮轮询（rules.yaml 0.2.0 → 0.3.0，基于未发布的 1.1.0 之上）

- **新增 5 条句式规则**：
  - 聊天残留 `chat-residue`（P1，阈值 1）：「以下是为你撰写的/希望这对你有帮助」——维基百科编辑 2026-10 列为最常见 AI 痕迹（Markdown 残留排第一）、SlopMarkers 2026-12-04 chat-residue 规则族
  - 结论提示冒号 `conclusion-colon`（P2，阈值 2）：「核心是：/根源在于：」——Jev 22 项自然度指标研究（AI 为人类 2.1 倍）
  - 密集并列 `dense-parallel`（P2，阈值 3）：顿号三连以上并列——Jev 研究（AI 为人类 1.45 倍）
  - 句尾意义拔高 `tail-significance`（P2，阈值 2）：「，彰显了……的承诺」——对齐 avoid-ai-writing v3.42.0（2026-12 当周）trailing-significance-participle + SlopMarkers tail-comment 族
  - 分号断句 `semicolon-overuse`（P2，阈值 3）：GPT 偏爱分号断句——Jev 研究
- **新增 2 组关键词**：
  - 陪伴式短句（P1，阈值 2）：「这句话稳/我记下了/你掂量」——腾讯新闻《哪些话一出现，鹅厂员工就知道是AI写的》2026-12-10
  - 年终总结职场八股（P1，阈值 2）：「显著提升/高效协同/持续深耕/阶段性瓶颈」——什么值得买《AI写的年终总结一眼就假》2026-12 中旬
- **新增 1 条结构规则**：句长均匀 `uniform-sentences`（句子数 ≥8 且句长变异系数 <0.25）——Jev 22 项指标研究（GPT 热衷把整句卡在 25-45 字），check_prose.py 同步实现
- **调级/扩展 2 条**：
  - 破折号滥用：P1 → P2、阈值 2 → 3。依据：维基百科把 em dash 过度使用移入「历史特征」；Artificial Analysis 2026-11 测得 Claude Fable 5.2 长破折号 -99%、Graphite AI Tells 测得 GPT-6 Astra -88%、Gemini 3.1 Pro 几乎不用（新模型已低于人类，信号失效且误伤真人删稿避嫌）
  - 虚空否定 pattern 扩展「不是X，是Y」变体（鹅厂 2026-12-10 盘点点名），why 补清华/复旦预印本（五种中文大模型该句式为人类 2.5-9.2 倍）
- **版本同步**：SKILL.md / skill-card.md 1.1.0 → 1.2.0；rules.yaml 0.2.0 → 0.3.0
- **自测**：AI 味稿命中 15 类（本轮 8 条新规则 + 调级规则 + 上一轮 Felix 4 条全部触发）；真人稿零误杀

## [1.1.0] - 2026-12-15

- **新增**：4 类 AI 味特征（rules.yaml 0.1.0 → 0.2.0），全部提炼自 Claude 工程师 Felix Rieseberg《垃圾内容制造机也可以是绝佳的文字编辑》（felixrieseberg.com/the-slop-machine-is-a-great-editor/，量子位 2026-12-07 转述）
  - 句式：一边…一边…（文章点名的「一眼AI」句式，与「不是…而是」并列）
  - 句式：程度副词堆砌（非常/十分/极其/格外/尤为，对应 Felix 编辑提示词「标出每一个 very」，≥5 次才报）
  - 句式：预告式元话语（「接下来我们来看/让我们来看」，对应「每一句只是在预告下一句的话」）
  - 句式：比喻堆砌（就像/仿佛/如同/好比 ≥3 次，对应「比喻用得太多」）
- **佐证**：preset-negation 与 SKILL.md 原则段补充 Felix 出处——「不是…而是」类表达真人也用，印证阈值防误杀的设计
- **自测**：新增 4 类全命中；真人正常行文（偶用非常/比喻/一边…一边）不误杀

## [1.0.0] - 2026-12-12  ✅ 首次发布

- **新增**：中文内容 AI 味离线检测，三件套（check_prose.py + rules.yaml + SKILL.md）
- **规则**：12 类 AI 味特征，分 P0/P1/P2 三级，P1 级设阈值避免误伤真人
  - 句式：破折号滥用、伪精确数字、空转抒情、虚空否定、上一秒下一秒、这意味着、高频过渡词、万能开头、负面排比、模糊限定
  - 词汇：黑话词（心智模型/飞轮/底层逻辑…）、浮夸形容词、空洞评价
  - 结构：段落均匀度、结尾升华
- **来源**：参考 humanizer（Wikipedia Signs of AI writing）24 类模式中文化 + 2026-12-12 轮询发现的中文特有特征（腾讯新闻「AI毁了破折号」热搜、鹅厂员工盘点等）
- **自测**：12 类 AI 味全命中；真人文字零误杀
