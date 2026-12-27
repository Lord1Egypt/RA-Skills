# 86HC MCP Tools — Complete Parameter & JSON-RPC 2.0 Reference

Endpoint: `POST https://www.86hc.com/wp-json/hkquery/v1/mcp/rpc` *(shortcut: `https://www.86hc.com/mcp`)*  
Optional Header: `Authorization: Bearer hkq_live_...` *(Zero-Key free tier works without an API key)*  
OpenAPI 3.1.0 Spec: `https://www.86hc.com/wp-json/hkquery/v1/mcp/openapi.json`

## 1. Tool Matrix (12 Live Tools)

| Tool Name | Required Args | Optional Key Args | Quota / Cost | Confirmation Required |
| :--- | :--- | :--- | :--- | :---: |
| `search_companies` | `query` | `limit` (1–20, default 5), `lang` (`auto`/`en`/`tc`/`sc`) | `15/day` guest · `50/day` free key · `300/day` paid | No (Read-only) |
| `batch_get_company_details` | `companies` (array, 1–10) | `identifiers`, `lang` | `3/day` guest · `20/day` free key · `1 credit/company` paid | No (Read-only) |
| `get_company_filings` | `identifier` | `cr_no`, `company_name`, `form_code` (`NAR1`, `NNC1`, `ND2A`, `AA`), `lang` | Shares daily search quota; `0` detail credits | No (Read-only) |
| `create_filing_order` | *(pass `barcode` or `filing_ref`, or `identifier`+`doc_code`)* | `doc_code` (`NAR1`, `NNC1`, `ND2A`, `A&A`, `CI`, `BRC`, `EBRE`, `CREDIT_REPORT`, `CREDIT_DEEP`, `CREDIT_GROUP`), `doc_name`, `company_name`, `pay_method` (`auto`/`stripe`/`alipay`/`alipay_hk`), `email`, `lang` | Paid HKD order (+`10` bonus query credits on payment) | **YES** |
| `check_filing_order_status` | `order_sn` | `lang` | Free | No (Read-only) |
| `manage_account_credits` | *(none)* | `action` (`check_balance` / `buy_100_credits`), `pay_method` (`auto`/`stripe`/`alipay`/`alipay_hk`), `lang` | `check_balance` free · `HK$ 100 = 100` credits | **YES** for `buy_100_credits` |
| `assess_bank_account_eligibility` | *(none)* | `identifier`, `bank_target` (`hsbc`/`ocbc`/`both`), `industry`, `has_mainland_entity`, `annual_turnover_usd`, `lang` | **100% Free** (`0` credits) | No (Read-only) |
| `submit_bank_account_application` | `identifier`, `contact_name`, `contact_phone` | `bank_target`, `contact_email`, `contact_wechat`, `applicant_role`, `industry`, `products_services`, `turnover`, `currencies`, `opening_reason`, `initial_deposit`, `average_balance`, `inflow_freq`, `inflow_amount`, `outflow_freq`, `outflow_amount`, `preferred_signing_mode`, `asean_settlement_focus`, `trading_countries`, `has_mainland_company`, `directors_shareholders`, `signing_location`, `agent_platform`, `user_note`, `lang` | **100% Free** Stage 1 pre-screening | **YES** |
| `check_bank_application_status` | `order_id` | `contact_phone`, `contact_email`, `token`, `lang` | Free | No (Read-only) |
| `check_company_name_availability` | *(none)* | `name_en`, `name_zh`, `lang` (`en`/`sc`/`tc`) | **100% Free** (`0` credits) | No (Read-only) |
| `inspect_annual_return_compliance` | `identifier` | `lang` (`en`/`sc`/`tc`) | **100% Free** (`0` credits) | No (Read-only) |
| `create_annual_return_order` | `identifier`, `client_name`, `client_phone`, `client_email` | `service_tier` (`300`/`1000`/`2000`/`10000`), `pay_method` (`auto`/`stripe`/`alipay`/`alipay_hk`), `ref_code`, `lang` | Paid HKD statutory & filing order (100% refund if TCSP review declined) | **YES** |

## 2. Example JSON-RPC 2.0 Payloads

### Check Proposed Company Name (Cap. 622, Free)
```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "check_company_name_availability",
    "arguments": {
      "name_en": "APEX CLOUD TECH LIMITED",
      "name_zh": "鼎云科技有限公司",
      "lang": "sc"
    }
  }
}
```

### Inspect Form NAR1 Deadline & Late Fees (Free)
```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "inspect_annual_return_compliance",
    "arguments": {
      "identifier": "66820292",
      "lang": "sc"
    }
  }
}
```

### Batch Verify Counterparties (1–10 per Call)
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "batch_get_company_details",
    "arguments": {
      "companies": ["66820292", "21318567", "76817469"],
      "lang": "en"
    }
  }
}
```

### Assess HSBC / OCBC Bank Account Eligibility (Free)
```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tools/call",
  "params": {
    "name": "assess_bank_account_eligibility",
    "arguments": {
      "identifier": "66820292",
      "bank_target": "both",
      "industry": "EXPORT_TRADE",
      "has_mainland_entity": true,
      "annual_turnover_usd": "1M_TO_3M",
      "lang": "sc"
    }
  }
}
```

## 3. Built-In MCP Resources & Prompts

- **Resources (`resources/list`)**:
  - `86hc://tariffs` (`application/json`) — Live 2026/27 statutory and service fee schedule
  - `86hc://kyb-guide` (`text/markdown`) — US / UK / EU cross-border KYB document selection guide
- **Prompts (`prompts/list`)**:
  - `hk-kyb-due-diligence`
  - `hk-company-incorporation-check`
  - `hk-annual-return-compliance-audit`
