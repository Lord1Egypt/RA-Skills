---
name: medradar
slug: medradar
displayName: MedRadar
description: Query verified public evidence-based medicine records via the MedRadar zero-key read-only Streamable HTTP MCP server covering PubMed clinical guidelines and RCTs, Cochrane Systematic Reviews, active global ClinicalTrials.gov studies, US FDA DailyMed drug labels, and EU EMA EPARs. Supports English and Chinese queries (循证医学, PubMed 文献, Cochrane 系统综述, 全球临床试验筛选, ClinicalTrials, FDA 黑框警示说明书, EMA 药监审批, 慢性病/自免病/罕见病指南).
summary: Verified public evidence-based medicine (PubMed, Cochrane, ClinicalTrials.gov, US FDA & EU EMA) via zero-key read-only MCP.
version: "1.0.0"
license: "MIT"
homepage: "https://medradar.lewiszhou.dev/agents"
tags: [evidence-based-medicine, pubmed, cochrane, clinical-trials, fda, ema, mcp, medical-research]
metadata:
  author: "Lewis Zhou"
  mcp_endpoint: "https://medradar.lewiszhou.dev/mcp"
  docs_url: "https://medradar.lewiszhou.dev/agents"
  methodology_url: "https://medradar.lewiszhou.dev/methodology"
  category: "evidence-based-medicine"
---

# MedRadar (Public Evidence-Based Medicine Vault / 公共循证医学库)

Query primary-source, read-only public biomedical evidence across **22 public condition hubs**, **2,554 verified primary evidence records**, and **808+ active global clinical trials across 76+ countries** (PubMed guidelines & RCTs, Cochrane Systematic Reviews, ClinicalTrials.gov, US FDA DailyMed labels, and EU EMA EPARs) via a zero-key Streamable HTTP MCP server.

## When to Use / 适用场景

Activate this skill when the user asks in English or Chinese to:
- Review international clinical guidelines, randomized controlled trials (RCTs), or Cochrane Systematic Reviews for chronic, autoimmune, rare, cardiovascular, neurological, or renal conditions (查询慢性病、自免病、罕见病或心脑肾疾病国际临床指南、RCT 与 Cochrane 系统综述).
- Filter actively recruiting global clinical trials by condition, country (supports English, ISO codes, and Chinese country names such as `中国`, `US`, `德国`), phase, recruitment status, age, or biological sex (按地区、分期、年龄与性别筛选全球在招临床试验).
- Verify official US FDA boxed warnings (黑框警示 / DailyMed 说明书) or EU EMA authorization, orphan, conditional, or revocation status (欧盟 EMA 上市/撤销状态).
- Retrieve verified bilingual curated clinical evidence Q&As anchored to primary PubMed PMID and ClinicalTrials.gov NCT records (双语循证临床问答).

## Remote MCP Connection

- **Endpoint**: `https://medradar.lewiszhou.dev/mcp`
- **Transport**: Stateless Streamable HTTP (JSON-RPC 2.0, MCP protocol `2025-06-18` / `2025-03-26`)
- **Auth**: None required (zero API key, zero cookies, strictly read-only public evidence vault, `<= 16 KiB` response cap)

### Claude Code
```bash
claude mcp add --transport http medradar https://medradar.lewiszhou.dev/mcp
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "medradar": {
      "url": "https://medradar.lewiszhou.dev/mcp"
    }
  }
}
```

### Codex CLI
```bash
codex mcp add medradar --url https://medradar.lewiszhou.dev/mcp
```

## Live-Verified MCP Tools (5 Read-Only Public Tools)

| Tool | Purpose | Key Parameters |
|---|---|---|
| `get_condition_hub_summary` | Verified condition evidence hub overview: deduplicated PubMed/Cochrane/trials/FDA/EMA counts, top Tier 1/2 evidence, active trial map, and curated Q&As | `slug` (required; supports EN/ZH condition names or aliases), `locale` (`en` \| `zh-CN`) |
| `search_public_evidence` | Search verified PubMed guidelines, RCTs, Cochrane Reviews, active ClinicalTrials.gov studies, US FDA labels, and EU EMA EPARs (strictly excludes Tier 5 preclinical or private records) | `query` (required), `topic_slug`, `evidence_tier` (`0`-`4`), `source_type`, `limit` |
| `match_public_clinical_trials` | Deterministically filter active global ClinicalTrials.gov studies by condition, country, phase, recruitment status, age in years (including `0` for infants), and sex | `topic_slug`, `country`, `phase`, `status`, `age_years`, `sex`, `limit` |
| `get_regulatory_labels` | Official US FDA DailyMed labels and EU EMA EPAR regulatory/safety status, including boxed warnings, revocation/withdrawal flags, and orphan/conditional indicators | `topic_slug`, `drug_query`, `authority` (`US_FDA` \| `EU_EMA` \| `ALL`), `limit` |
| `get_curated_qa` | Verified bilingual clinical Evidence Q&A syntheses compiled strictly from primary PubMed, Cochrane, ClinicalTrials.gov, FDA, and EMA sources | `slug`, `topic_slug`, `query`, `locale` (`en` \| `zh-CN`), `limit` |

## Usage Examples

### 1. Condition Evidence Hub Overview (EN or ZH)
1. Call `get_condition_hub_summary` with `slug: "aps"` (or Chinese alias `"抗磷脂综合征"`), `locale: "zh-CN"` (or `"en"`).
2. Present Tier 1/2 guidelines, Cochrane syntheses, active trial coverage, and official PubMed/NCT/FDA/EMA links with the mandatory non-diagnostic disclaimer.

### 2. Filter Actively Recruiting Clinical Trials by Country & Age
1. Call `match_public_clinical_trials` with `topic_slug`, `country: "China"` (or `"中国"` / `"US"`), `status: "RECRUITING"`, and optional `phase`, `age_years`, `sex`.
2. Return exact NCT identifiers, official `clinicaltrials.gov` URLs, recruiting status, and phase without modifying eligibility numbers.

### 3. Verify FDA Boxed Warnings & EU EMA Authorization Status
1. Call `get_regulatory_labels` with `drug_query` (or `topic_slug`) and `authority: "ALL"`.
2. Report US FDA boxed warnings and EU EMA authorization status separately; never assume US FDA approval implies EU EMA approval or vice versa.

## Clinical Safety, Privacy & Citation Rules

1. **Mandatory Non-Diagnostic Disclaimer**: Every clinical evidence response must clearly state that the output is for public medical literature and clinical trial reference only, does not constitute medical diagnosis, treatment advice, or prescription guidance, and that clinical decisions require consultation with a licensed physician (仅供公开医学文献与临床试验参考，不构成医疗诊断、治疗建议或处方指导，所有临床决策请咨询执业医师).
2. **Primary Official Links Required**: Always include exact official URLs returned by the tools (PubMed PMID, ClinicalTrials.gov NCT, DailyMed FDA, or EU EMA EPAR). Never fabricate PMID/NCT IDs or alter clinical numbers.
3. **Honest Regulatory Gaps & Revocations**: If `is_revoked_or_withdrawn: true` or `eu_ema_epars` is empty, report it explicitly. Never infer cross-jurisdiction regulatory equivalence.
4. **Zero PHI Policy**: Never send personal health information (patient names, national IDs, hospital chart numbers, contact details, or personally identifiable medical histories) into public MCP query parameters.

## Web Workbench & Methodology

- Explore interactive condition hubs, deep evidence search, and weekly clinical radars: [https://medradar.lewiszhou.dev/agents](https://medradar.lewiszhou.dev/agents)
- Verification methodology & evidence tiers: [https://medradar.lewiszhou.dev/methodology](https://medradar.lewiszhou.dev/methodology)
