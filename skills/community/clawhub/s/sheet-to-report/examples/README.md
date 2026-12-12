# Synthetic example

**第一次试用？[跟着示例做一次](https://majichuan.github.io/sheet-to-report/guide.html)**：下载完全合成的10万行练习表，选择“直接分析”或“先确认方案”，照着步骤得到 HTML；需要汇报时再继续制作 PPT。


This repository intentionally does not ship a real or static business workbook. Generate a small synthetic example locally:

```bash
python scripts/generate_sample.py --output-dir generated-sample --write-xlsx
python scripts/sheet_to_report.py --inspect generated-sample/synthetic-business.xlsx
```

The generated workbook contains artificial channel, user, and business metrics. It is suitable for checking field inspection and discussing an analysis plan; it is not a benchmark dataset and carries no preset conclusion.

To exercise the full workflow, give the generated workbook and a business-review prompt to an AI tool that can read this Skill and execute local Python. The agent should build a new run directory and follow the contracts in `SKILL.md` and `references/`.
