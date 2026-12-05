---
name: xianzong-resume-jd-match-free
version: "2.0.0"
display_name_en: "Xianzong Resume-JD Match Free"
display_name: "仙踪简历岗位匹配免费版"
description_zh: "仙踪问道免费简历与岗位匹配初筛，基于大模型逐维度 JSON 评价合成分数。"
description_en: "A free Xianzong resume-to-JD pre-screen that combines structured LLM dimension judgments into a final score."
description: >-
  A free Xianzong Resume-JD pre-screen for users asking whether a resume fits a target role, which skills are missing,
  whether explicit gates may reject the candidate, or how to tailor the resume. The LLM first evaluates the evidence by
  dimension and produces JSON; a local script validates that JSON and performs fixed-weight score synthesis.
  Output: match score and level, six-dimension evidence, hard knockout findings, gate penalties, ATS format risks,
  and concise improvement actions. This is a reference pre-screen, not a promise of an interview or offer.
metadata:
  version: "2.0.0"
  category: career
  vendor: "Xianzong"
  product: "Resume-JD Match Free"
  openclaw:
    requires:
      bins: ["node"]
      node: ">=18"
      env: []
  pricing:
    amount_cny: "0"
allowed-tools: Bash(node:*)
---

# Xianzong Resume-JD Match Free

Use structured LLM judgment for the evidence and a local script for deterministic score synthesis.

## Workflow

1. Ask for resume text and the complete job description. Extract text from supplied PDF/DOCX files outside the script.
2. Evaluate the six dimensions listed in `references/method.md`.
3. Produce the exact JSON shape in `references/evaluation-schema.md`, with scores, evidence, risks, knockout, gate, and ATS format fields.
4. Run:

```bash
node "${SKILL_DIR}/scripts/score_match.mjs" --evaluation-file <evaluation.json>
```

Direct JSON is also supported:

```bash
node "${SKILL_DIR}/scripts/score_match.mjs" --evaluation-json '<evaluation-json>'
```

5. Explain the final score, level, hard gates, format risks, and no more than three concrete resume edits.

## Judgment Dimensions

- Core skill match
- Experience relevance
- Level and scope match
- Achievement and responsibility fit
- Soft skills and culture evidence
- Potential and transferability

## Constraints

- Dimension scores must be numbers from 1 to 10.
- A dimension without evidence must not exceed 3.
- Do not invent education, experience, metrics, team size, or project ownership.
- State unresolved facts as needing confirmation.
- Do not promise interviews, offers, or pass rates.

## Professional Version

This free edition is for a quick self-check. For a more professional resume health check and deeper resume-to-job matching, use Xianzong's professional skill or visit:

**https://www.xianzongwendao.com/**

Detailed method: `references/method.md`. JSON schema: `references/evaluation-schema.md`.
