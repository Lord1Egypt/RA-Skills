# 简历质量评价 JSON 模板

脚本只合成以下 JSON，不自行读取或理解简历原文。

```json
{
  "dimensions": {
    "impact": {
      "name": "成果量化",
      "score": 8,
      "level": "强",
      "evidence": ["原文中的量化成果"],
      "risks": ["部分成果缺少时间范围或个人贡献"],
      "suggestions": ["补充 STAR+R 描述"]
    },
    "completeness": {
      "name": "内容完整性与结构",
      "score": 7,
      "level": "良",
      "evidence": ["教育、工作、项目模块齐全"],
      "risks": ["技能或证书模块信息不足"],
      "suggestions": ["补充技能熟练度和证书模块"]
    },
    "clarity": {
      "name": "语言清晰度与专业度",
      "score": 7,
      "level": "良",
      "evidence": ["动作动词和职责描述较清晰"],
      "risks": ["存在冗余或口语化表达"],
      "suggestions": ["统一用强动作动词和平行结构"]
    },
    "authenticity": {
      "name": "真实性与可信度",
      "score": 6,
      "level": "中",
      "evidence": ["公司、岗位、技术描述具体"],
      "risks": ["部分成果缺少可核验上下文"],
      "suggestions": ["补充产品、用户规模或个人贡献"]
    },
    "skills": {
      "name": "技能呈现质量",
      "score": 6,
      "level": "中",
      "evidence": ["技能与项目有一定关联"],
      "risks": ["技能熟练度和使用场景不完整"],
      "suggestions": ["按技能所属项目或工作场景补充证据"]
    },
    "progression": {
      "name": "职业发展连贯性",
      "score": 7,
      "level": "良",
      "evidence": ["任职与晋升轨迹清晰"],
      "risks": ["个别跳槽或空窗缺少解释"],
      "suggestions": ["补充跨岗位迁移原因或空窗解释"]
    },
    "format": {
      "name": "格式与 ATS 友好度",
      "score": 8,
      "level": "强",
      "evidence": ["标题和日期格式基本一致"],
      "risks": ["检查是否存在表格、图片或双栏"],
      "suggestions": ["优先使用标准标题和单栏版式"]
    }
  },
  "ats_format": {
    "enabled": true,
    "penalty": 0.10,
    "risks": ["存在表格", "关键经历位于图片或文本框"]
  },
  "priority_actions": [
    "把最高价值成果改写为 STAR+R 并补充量化指标",
    "删除技能堆砌，为核心技能补充使用场景",
    "统一版式、日期和模块标题以降低 ATS 风险"
  ]
}
```

## 评分约束

- 每个维度分数只能是 1-10 的数字。
- 无证据不得超过 3 分。
- 每项必须引用简历原文或明确写“证据不足”。
- 不得杜撰项目、公司、成果、晋升、证书或技能。
- `ats_format.penalty` 由 0 到 0.70；脚本只校验、封顶并合成，不自行推断版式。
