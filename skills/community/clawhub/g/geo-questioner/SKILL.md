---
name: geo-questioner
description: "品牌AI可见性检测的题库设计方法论：按品牌业态/定位/目标客群/商业目标，设计检测题库草案——persona设计（消费能力与场景词映射）+组结构（认知/推荐/场景/费用/对比）+口径基准清单+采样协议标注。面向GEO从业者与品牌顾问；产出为待人工拍板的草案，不执行检测，可与各平台AI可见性检测类技能配合使用、作为其上游出题规范。已有成熟题库或客户指定题目时不加载本skill。触发词：检测题库设计、设计AI检测问题、题库草案。"
triggers: ["检测题库设计", "设计AI检测问题", "题库草案", "题库设计方法论"]
allowed-tools: [Read, Write, Edit, Skill]
tags: [GEO, 题库, persona, 商业交付]
agent_created: true

display_name: "GEO 题库生成器"
display_name_en: "GEO Question Designer"
version: "0.9.1"
author: "zongzong"
description_zh: "品牌AI可见性检测的题库设计方法论：persona场景词映射、组结构模板、口径基准清单与采样协议标注；产出待人工拍板的题库草案，可作检测类技能的上游出题规范。"
description_en: "A question-set design methodology for brand AI-visibility audits: persona mapping, group templates, anchoring checklists and sampling-protocol tags. Output is a draft for human review, usable as the upstream question source for detection tools."
examples_zh:
  - "给这个餐饮品牌生成检测题库"
  - "设计AI可见性检测的问题"
  - "出一版题库草案"
examples_en:
  - "Design a question set for this brand"
  - "Draft AI-visibility questions"
  - "Propose an audit questionnaire"
---

# geo-questioner · 检测题库生成器

## Overview

按品牌业态与目标客群生成检测题库草案。核心认知：**题库是检测的定义源头——10 题不是模板填空，是"品类决策路径 × 品牌业态 × 目标客群 persona"三维交叉。** persona 不穷举人群矩阵：按品牌目标客群选 3-5 个，每个 persona 2-3 题；消费能力与社会场景是可操作维度，知识水平/成长经历不进题库（对提问方式影响弱，硬塞会造假题）。

## 工作流

1. **调库取先验**（发布者规则：第一动作调库）：搜 知识库中该行业的历史检测题库与决策路径方法论；有同业态先例（口腔/餐饮正餐/加盟连锁）先参照其组结构与场景词。
2. **业态判定**：直营 vs 加盟（决定费用/加盟组去留——牙大夫带 D 组、时间仓取消）；高 vs 低客单（决定价格题入 C 组还是单列）；toB vs toC 权重。
3. **persona 设计**：按品牌目标客群选 3-5 个 persona，每个 persona 锚定：消费能力带 + 决策场景词 + 提问口吻（"长沙人均一百左右的品质餐厅" vs "学生党 15-20 元能吃到什么"）。映射表见 references/persona-question-map.md。
4. **题库草案生成**：组结构按业态权重——A 认知点名 3 题 / B 品类推荐位 2 题（生死题：问题不含品牌名）/ C toC 场景 2-3 题 / D 费用与加盟 0-3 题（直营=0）/ E 对比与风险 2 题。每题标注：覆盖的 persona + 对应决策路径环节。
5. **口径基准清单+采样协议标注**：同步列出需人工锚定的口径项（门店数/主体全称/已闭店名单/价格带/待核项）——题库与口径是一体交付。同时按题标注采样协议档位要求：生死题（B/C 组）建议进标准版（3 次重复）；效果主张相关题进验证版（≥30 次+3 窗口，T/CAAAD 047—2026 第 8.3 条）；速查快照版全题单轮。
6. **人工拍板闸门（硬规则）**：产出=题库草案 vN 文档，标注"待确认，未执行任何测试"。客户/发布者逐条确认后才进 geo-detector。禁止 skill 直接开跑。

## 与已有机制的衔接

- **与检测类技能配合**：各平台的 AI 可见性检测/审计类技能负责"测"，本 skill 负责"出题"——确认后的题库草案可导入检测执行工具的题库文件（如 geo.json：questions 字段+disambiguation 同步交付），再由其执行采样
- 知识库：行业决策路径先验调 个人/团队知识库；餐饮品牌方法论=参考素材非真理，用前评估业态边界
- 复测：同题库复测是续费钩子；改题库则新旧基线不可比，需双跑过渡

## 诚实边界

- 追问链（链条式/发散式/关联式）为 v2 特性：当前全部实测为单轮独立问答，多轮对话状态管理未验证——v1 题库不混入追问链题
- 题库质量依赖行业先验：全新业态无知识库先验时，草案需标注"决策路径为推断，建议客户校准"
- 本 skill 不执行检测、不判定对错；题库设计的最终 taste 归发布者/客户

## Resources

- references/persona-question-map.md：persona→问题映射表（消费能力/场景词/口吻，实测验证例）
- references/group-structures.md：业态×组结构模板（直营餐饮/口腔/加盟连锁三例实测）
- 相关：任一 AI 可见性检测执行工具（题库确认后跑采样）、餐饮品牌方法论库（参考非真理，用前评估业态边界）
