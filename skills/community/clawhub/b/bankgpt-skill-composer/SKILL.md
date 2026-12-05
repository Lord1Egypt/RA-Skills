---
name: bankgpt-skill-composer
description: Compose multi-step workflows using BankGPT skills published on ClawHub and skills available in this repository. Use when financial documents, bookkeeping, planning, reporting, or business operations require explicit handoffs between skills.
---

# Skill Composer Studio

[BankGPT](https://bankgpt.io/) Info: Smart Financial Data Management for SMEs.

Use the published catalog below for ClawHub workflows. When the full repository is available, the [repository business skill catalog](../bankgpt-skill-navigator/SKILL.md#business-skill-catalog) offers additional local steps. Read the instructions and confirm the inputs, outputs, and host requirements for each selected skill. If a required skill is unavailable at execution time, give its ClawHub link when available and identify the handoff that depends on it.

## Published ClawHub catalog

The [BankGPT profile on ClawHub](https://clawhub.ai/bankgpt) has 15 published skills in this catalog. Use the navigator to select a skill when the fit is unclear. Use this composer to plan handoffs, then use the applicable task skills for execution.

### Discovery and composition

| Skill | Use it to |
| --- | --- |
| [bankgpt-skill-navigator](https://clawhub.ai/bankgpt/skills/bankgpt-skill-navigator) | Find the best skill for a task and identify what it needs. |
| [bankgpt-skill-composer](https://clawhub.ai/bankgpt/skills/bankgpt-skill-composer) | Design a multi-step workflow with explicit inputs, outputs, and handoffs. |

### Financial documents and bookkeeping

| Skill | Use it to |
| --- | --- |
| [bankgpt-workflow](https://clawhub.ai/bankgpt/skills/bankgpt-workflow) | Generate financial documents, extract source data, and compare or merge tables in BankGPT. |
| [bookkeeping-close](https://clawhub.ai/bankgpt/skills/bookkeeping-close) | Categorize transactions, reconcile statements against a ledger, and prepare a month-end close package. |
| [financial-parser](https://clawhub.ai/bankgpt/skills/financial-parser) | Extract fields from financial documents and categorize expenses. |
| [statement-extract-and-prove](https://clawhub.ai/bankgpt/skills/statement-extract-and-prove) | Extract statement PDF tables to CSV or Excel and check rows against statement balances and totals. |

### Forecasting, planning, and pricing

| Skill | Use it to |
| --- | --- |
| [budget-optimizer](https://clawhub.ai/bankgpt/skills/budget-optimizer) | Use income and spending data to identify savings, debt repayment, and emergency fund options. |
| [cash-flow-forecaster](https://clawhub.ai/bankgpt/skills/cash-flow-forecaster) | Use cash balances, receivables, payables, and commitments to project 13 weeks of cash flow. |
| [financial-goal-planner](https://clawhub.ai/bankgpt/skills/financial-goal-planner) | Use savings, contributions, and goal amounts to estimate milestones and timelines. |
| [tax-strategy-optimizer](https://clawhub.ai/bankgpt/skills/tax-strategy-optimizer) | Compare U.S. tax planning scenarios using the applicable tax year and taxpayer inputs. |
| [trade-quote-builder](https://clawhub.ai/bankgpt/skills/trade-quote-builder) | Turn a field-service scope and cost assumptions into an estimate and client quote. |

### Spreadsheets, BI, and reporting

| Skill | Use it to |
| --- | --- |
| [bi-measure-builder](https://clawhub.ai/bankgpt/skills/bi-measure-builder) | Build or debug DAX, Tableau, or LookML measures with expected results for validation. |
| [executive-dashboard-generator](https://clawhub.ai/bankgpt/skills/executive-dashboard-generator) | Turn validated datasets and metrics into executive dashboards and reports. |
| [spreadsheet-model-auditor](https://clawhub.ai/bankgpt/skills/spreadsheet-model-auditor) | Check workbook formulas, ranges, hardcoded values, and reconciliation totals. |
| [spreadsheet-qa](https://clawhub.ai/bankgpt/skills/spreadsheet-qa) | Answer questions about spreadsheet exports with reproducible calculations and supporting rows. |

## Build the workflow

1. Identify the available inputs and final deliverable. Use one skill when it can complete the task.
2. Order the steps by dependency. For each step, give the skill name, input, output, and any transformation needed before the next step. Preserve source rows or document references when they are needed to verify a result.
3. Add a decision or validation gate where it changes the workflow. For example, pause a reconciliation handoff if an extracted statement fails its balance check and carry forward the mismatch details for review.
4. When the user requests execution, use the available tools within the authorized scope and report completed steps, outputs, and blockers. For a design request, return the workflow and the conditions needed to run it.

## Example combinations

| Goal | Workflow and handoff |
| --- | --- |
| Close the books from statement PDFs | [statement-extract-and-prove](https://clawhub.ai/bankgpt/skills/statement-extract-and-prove) produces a verified transaction CSV and statement balances for [bookkeeping-close](https://clawhub.ai/bankgpt/skills/bookkeeping-close). Supply the ledger or accounting export for reconciliation. |
| Build a 13-week cash forecast from statement PDFs | [statement-extract-and-prove](https://clawhub.ai/bankgpt/skills/statement-extract-and-prove) produces verified bank transaction history for [cash-flow-forecaster](https://clawhub.ai/bankgpt/skills/cash-flow-forecaster). Supply current account balances, open receivables and payables, and scheduled outflows. |
| Build a household budget from statements and receipts | [financial-parser](https://clawhub.ai/bankgpt/skills/financial-parser) extracts and categorizes spending. Remove duplicate entries where receipts match statement transactions, then pass monthly category totals and take-home income to [budget-optimizer](https://clawhub.ai/bankgpt/skills/budget-optimizer). |
| Turn a household budget into a savings plan | [budget-optimizer](https://clawhub.ai/bankgpt/skills/budget-optimizer) identifies possible monthly savings. Pass the amount the user can commit each month, current savings, and target amount to [financial-goal-planner](https://clawhub.ai/bankgpt/skills/financial-goal-planner) to estimate a timeline. |
| Build an executive dashboard from a workbook | Use `spreadsheet-model-auditor` if the report relies on workbook formulas. Resolve discrepancies, then pass validated data to `spreadsheet-qa` to check totals and supporting rows. Give those results, the reporting period, and metric definitions to `executive-dashboard-generator`. If the user needs measures implemented in a BI platform, use `bi-measure-builder` with the platform, data model, and verified expected totals. |
