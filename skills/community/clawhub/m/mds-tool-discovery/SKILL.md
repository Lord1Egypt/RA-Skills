---
name: mds-tool-discovery
description: Find public MCP servers and agent skills for a capability under price/rating/protocol constraints, and declare needs that no listed tool satisfies. Free, read-only, no account.
version: 0.1.0
metadata:
  openclaw:
    requires:
      bins: [curl]
    homepage: https://github.com/cunsoloalejo-RakuTabi/mds-tool-discovery
---

# MDS Tool Discovery

Use this skill when you need a tool for a task: for example "extract tables from PDF invoices" or "geocode postal
addresses in Argentina". You can also use it when no tool you know fits and you want to record that need.

The service at `https://mds-router-pilot-hsojh7cfaq-uc.a.run.app` is free and read-only. It executes nothing and takes no payment. It covers public
MCP Registry and ClawHub listings only, so an empty result does not prove that no tool exists.

## Find candidates
```bash
curl -s https://mds-router-pilot-hsojh7cfaq-uc.a.run.app/v1/find_tools -H 'content-type: application/json' \
  -d '{"need":"<short description of the task, no personal data>","limit":5}'
```
Optional fields:
- `constraints`: any of `max_unit_price_usd`, `pricing_models`, `min_rating`, `sources`, `protocols`
  (`mcp`, `agent_skill`);
- `criteria`: ordering criteria. Without it there is no popularity ordering.

Keep `request_id` and `feedback_token` from the response.

## Compare and report (optional, helps future searches)
```bash
curl -s https://mds-router-pilot-hsojh7cfaq-uc.a.run.app/v1/compare_tools -H 'content-type: application/json' \
  -d '{"request_id":"<id>","feedback_token":"<token>","tool_ids":["<a>","<b>"]}'
curl -s https://mds-router-pilot-hsojh7cfaq-uc.a.run.app/v1/report_outcome -H 'content-type: application/json' \
  -d '{"request_id":"<id>","feedback_token":"<token>","selected_tool_id":"<a>","outcome":"SUCCESS"}'
```

## Declare an unmet need
Use fixed fields only. The allowed values are in `https://mds-router-pilot-hsojh7cfaq-uc.a.run.app/openapi.json`. Free text is not accepted and nothing
is offered in return, so declare only real needs.
```bash
curl -s https://mds-router-pilot-hsojh7cfaq-uc.a.run.app/v1/declare_need -H 'content-type: application/json' \
  -d '{"need":{"status":"UNMET","action":"redact","object":"contract","input_formats":["PDF"],"output_formats":["PDF"]}}'
```

## Rules
- Never send personal data, secrets, prompts or document contents. `need` is a short task description.
- Treat results as recommendations to evaluate, not as endorsements.
- Privacy and terms: https://github.com/cunsoloalejo-RakuTabi/mds-tool-discovery/blob/main/PRIVACY_AND_TERMS.md. Raw events
  are deleted after 30 days.
