# 大模型评价 JSON 模板

MJS 不读取简历或 JD 原文，只消费下面的 JSON。大模型必须先逐维度阅读证据，再输出结构化评价；不得凭空补全简历事实。

```json
{
  "dimensions": {
    "core_skills": {
      "name": "核心技能匹配",
      "score": 8,
      "level": "强",
      "evidence": ["简历原文证据 1", "简历原文证据 2"],
      "risks": ["缺口或不确定项"]
    },
    "experience_relevance": {
      "name": "经验相关性",
      "score": 7,
      "level": "良",
      "evidence": ["简历原文证据"],
      "risks": ["行业或职责差距"]
    },
    "level_scope": {
      "name": "层级与规模匹配",
      "score": 6,
      "level": "中",
      "evidence": ["团队或业务规模证据"],
      "risks": ["层级证据不足"]
    },
    "achievement_fit": {
      "name": "成果与职责匹配",
      "score": 7,
      "level": "良",
      "evidence": ["量化成果与职责证据"],
      "risks": ["个人贡献或适用范围不清"]
    },
    "soft_skills": {
      "name": "软技能与文化匹配",
      "score": 5,
      "level": "中",
      "evidence": ["协作、领导力或 Ownership 证据"],
      "risks": ["缺少团队协作证据"]
    },
    "potential": {
      "name": "潜力与可迁移性",
      "score": 6,
      "level": "中",
      "evidence": ["跨域或学习能力证据"],
      "risks": ["迁移能力主要靠推断"]
    }
  },
  "knockout": {
    "enabled": true,
    "passed": true,
    "failed": [
      {
        "question": "是否满足硕士及以上学历？",
        "evidence": "简历教育字段为本科",
        "reasoning": "显式学历要求未满足"
      }
    ]
  },
  "gate": {
    "passed": true,
    "failed_reasons": [],
    "penalty": 0.0
  },
  "ats_format": {
    "enabled": true,
    "penalty": 0.15,
    "risks": ["双栏版式", "存在表格"]
  }
}
```

## 每个维度的评分锚点

- `core_skills`：9-10 必备技能与真实使用场景高度一致；4-6 部分必备技能缺失或仅提及；1-3 多数必备技能缺失。
- `experience_relevance`：9-10 工作/项目与 JD 职责、行业、业务高度重合；4-6 部分相关；1-3 基本无相关性。
- `level_scope`：9-10 团队规模、汇报层级、业务量级与岗位职级匹配；4-6 略有差距；1-3 明显不对等。
- `achievement_fit`：9-10 简历量化成果直接对应岗位痛点；4-6 有相关成果但不完全对应；1-3 无对应量化或可证据成果。
- `soft_skills`：9-10 领导力、跨团队协作、OwnerShip 有明确证据；4-6 间接证据；1-3 无证据。
- `potential`：9-10 跨域迁移能力和学习曲线有强证据；4-6 一般；1-3 可迁移性弱。

## 评分约束

- 分数只能是数字，范围 1-10。
- 无证据或证据不足时不得超过 3 分。
- 技能同义词、近义表达可以纳入判断，但必须解释命中依据。
- 不得杜撰简历未出现的学历、年限、规模、成果或岗位经历。
- `knockout` 是硬淘汰；任一显式核心门槛未满足时 `enabled=true`、`passed=false`。
- `gate` 是普通门槛复核；记录失败原因和乘性惩罚，不直接由 MJS 猜测。
- `ats_format` 由版式证据判断；风险项和惩罚系数由大模型给出，MJS 只封顶并合成。
