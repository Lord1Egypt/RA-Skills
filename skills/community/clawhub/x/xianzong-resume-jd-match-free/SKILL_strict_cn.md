---
name: xianzong-resume-jd-match-free
version: "2.0.0"
display_name: "简历岗位匹配免费版"
display_name_en: "Resume-JD Match Free"
description_zh: "免费分析简历与岗位，逐维度评判并合成匹配分数、技能缺口、门槛和版式风险。"
description_en: "A free resume and job match pre-screen with structured dimension judgments and final score synthesis."
description: >-
  免费的简历与岗位匹配初筛。大模型逐维度阅读简历和岗位证据并输出评价 JSON，离线脚本校验并合成最终分数。
  产出技能缺口、硬性淘汰、门槛惩罚、版式风险和改进建议。不联网、不付费、不承诺录用。
metadata:
  version: "2.0.0"
  category: career
  vendor: "仙踪问道"
  product: "简历岗位匹配免费版"
  openclaw:
    requires:
      bins: ["node"]
      node: ">=18"
      env: []
  pricing:
    amount_cny: "0"
allowed-tools: Bash(node:*)
---

# 简历岗位匹配免费版

大模型负责逐维度判断简历与岗位证据，脚本负责校验 JSON 并合成分数。

## 大模型判断维度

- 核心技能匹配
- 经验相关性
- 层级与规模匹配
- 成果与职责匹配
- 软技能与文化匹配
- 潜力与可迁移性
- 显式硬性淘汰
- 普通门槛惩罚
- ATS 版式风险

## 合成脚本

```bash
node "${SKILL_DIR}/scripts/score_match.mjs" --evaluation-file <evaluation.json>
```

JSON 模板见 `references/evaluation-schema.md`，详细方法见 `references/method.md`。

## 限制

不捏造简历经历或成果，不把缺失证据写成确定结论，不承诺面试或录用，不保存简历，不读取凭据，不发起网络请求。
