---
name: ai-slop-check
description: 中文内容 AI 味离线检测。双层架构：第1层正则离线确定性（伪精确数字、黑话词、空转抒情、虚空否定、高频过渡词、聊天残留、结论提示冒号、密集并列、句尾意义拔高、分号断句、陪伴式短句、年终总结八股、Markdown 粘贴残留、端水句式、动宾三连、超长前置定语、零引语、标点枯竭、引号强调滥用、反问式反转、首先其次最后框架、开场保证、同句限定词叠加、断言强调词等）+ 第2层语义候选预筛（金句公式、小说腔生理描写、伪深刻排比等，由宿主 agent 按 rubric 判卷，span 逐字引用可验证）。规则进 yaml 不进代码，可自我更新。参考 humanizer（Wikipedia Signs of AI writing）但补上中文互联网特有特征。发布前必跑，宁缺毋滥，避免误伤真人作者文风。
version: 2.0.0
metadata:
  short-description: 中文内容 AI 味离线检测
---

# AI 味离线检测

中文内容发布前的 AI 味闸门。扫文案里的「AI 味」特征，标出可疑处，供人工过一眼。参考 humanizer（Wikipedia Signs of AI writing），但**补上了中文互联网特有的 AI 味**——这些是 humanizer 英文词表覆盖不到的。

## Trigger

- 任何中文内容（小红书笔记 / 公众号文章 / 抖音文案）发布前，需要做 AI 味检查
- 需要判断一段文字「像不像 AI 写的」，人工复核后再发
- 需要维护 AI 味规则库（每周轮询发现新 AI 味，往 rules.yaml 加）

## 为什么独立于 humanizer

- `humanizer` 不是 Bonnie 的 skill，且词表是英文（landscape、tapestry、showcase…），覆盖不了中文黑话
- 本 skill **参考了 humanizer 的 24 类模式思路**，把它们中文化，并**新增**中文特有特征（伪精确数字、心智模型/飞轮黑话、上一秒下一秒、这意味着等）
- 本 skill 只做「检测 + 标记」，不做「改写」——改不改、怎么改，由作者自己定

## 使用

### 1. 发布前扫描

```bash
python3 scripts/check_prose.py 草稿.md

# JSON 输出（供流水线编排）
python3 scripts/check_prose.py 草稿.md --json
```

退出码：`0` 未发现明显 AI 味（或仅 P2 轻微提示）/ `1` 发现 P0/P1 级 AI 味，建议人工过一遍 / `-1` 出错。

### 1b. 语义层判卷（第 2 层，v2.0 新增，可选增强）

正则管「字面可判定」的，语义层管「骨架可筛、真假须判」的（金句公式、小说腔、伪深刻排比）。判卷人就是执行本 skill 的 agent 本身，**不需要外接 API**：

```bash
# 第一步：预筛（脚本按 candidate_filter 松正则产出候选句，误杀无妨——只产出送审名单）
python3 scripts/check_prose.py 草稿.md --semantic --json
```

第二步（判卷）由 agent 对每条候选句按 `references/semantic-rules.yaml` 的 rubric 逐条对照，输出 JSON 行：

```json
{"rule_id": "aphorism-formula", "span": "孤独是灵魂的假期。", "verdict": "hit", "why": "不可证伪且无事实支撑", "confidence": 0.9}
```

**硬性纪律**：`span` 必须逐字引用原文片段——span 在原文 string-match 不到 = 幻觉判定，整条丢弃。这是把概率输出拉回可验证纪律的锚点。

第三步（汇总）：`verdict=hit` 的按规则 threshold 计数，达标进报告「语义命中（LLM 判断）」节，与正则命中**分开列**（确定性等级不同）；`confidence < 0.7` 只进「疑似」。

### 2. 三级判定（宁缺毋滥）

- **P0**：硬伤，几乎必是 AI 味（当前暂无，留待后续校准）
- **P1**：明显 AI 味，建议改（伪精确数字、黑话词×2+、高频过渡词、聊天残留、Markdown 粘贴残留、陪伴式短句×2+、年终总结八股×2+）
- **P2**：轻微提示，仅供参考（破折号×3+、空转抒情、虚空否定、程度副词堆砌、预告式元话语、比喻堆砌、结论提示冒号、密集并列、句尾意义拔高、分号断句、粗体当装饰×4+、端水句式×2+、动宾三连×2+、超长前置定语×2+、段落过均匀、句长过均匀、结尾升华、零引语、全篇无长句、标点枯竭）

> 原则：**宁可少报、报得准，不要滥报。** 真人（尤其中文作者）也爱用破折号、也爱用「不是X而是Y」，所以这些特征都设了**阈值**（全篇出现 N 次才报），避免把作者自己的文风误杀。这一点 Claude 工程师 Felix Rieseberg 也持相同看法——他承认「不是…而是」「一边…一边」这类表达真人也在用，AI 味的判断本身带主观审美成分（出处：felixrieseberg.com/the-slop-machine-is-a-great-editor/）。

> 破折号说明：2026-12-15 起 dash 规则降为 P2、阈值升到 3——维基百科已把 em dash 过度使用归入「历史特征」，新一代模型破折号用量已低于人类（Claude Fable 5.2 -99%、GPT-6 -88%、Gemini 3.1 几乎不用），继续把它当强信号会误伤真人。

## 怎么改规则（不写死，改 yaml）

特征**不写死在代码里**，分两个库：

```yaml
references/rules.yaml          # 第1层：可正则/字面匹配的句式/标点/词汇 + 结构层特征（确定性）
references/semantic-rules.yaml # 第2层：candidate_filter 松正则 + rubric 判卷标准 + few-shot 例句（语义判定）
```

第 1 层独立可用（保持纯离线）；第 2 层只在 `--semantic` 时启用。

## 飞轮

每周轮询发现新 AI 味：可正则的进 `rules.yaml`，正则误杀率高的语义级特征进 `semantic-rules.yaml`——两类都有去处，下次检查自动就能拦。用得越多，规则越厚，检查越准。

## 关于 RAG（现阶段不做）

规则现在是「yaml + 正则/字面匹配 + 语义判卷」，量级离需要 RAG 检索还差得远。语义级判定已由第 2 层（agent rubric 判卷）覆盖；等规则滚到几百上千条、靠遍历开始漏时，再上 RAG。先把这条跑明白。
