---
name: jobrona
description: Find live jobs (8,000,000+, including direct company ATS boards with optional direct=true filtering), match a resume, benchmark salaries, and auto-apply through Jobrona's MCP server.
---

# Jobrona

Jobrona is a job search and auto-apply service. Its MCP server lets an AI agent search and match live jobs, read salary
benchmarks and, for a signed-in person, queue real applications (Free: 15 total; Pro: up to 150 a day).

## Connect

- MCP endpoint (streamable HTTP): https://app.jobrona.com/mcp
- Official ChatGPT App (1-click install): https://chatgpt.com/plugins/plugin_asdk_app_6af0555bb9d88191bd5a1c4431173064
- OAuth protected resource metadata: https://app.jobrona.com/.well-known/oauth-protected-resource
- OAuth authorization server metadata: https://app.jobrona.com/.well-known/oauth-authorization-server
- Human setup guide: https://app.jobrona.com/chatgpt-claude
- Public OpenAPI 3.1 spec: https://app.jobrona.com/openapi.json

The read-only tools work without sign-in. The account tools need the person to sign in through OAuth (dynamic client
registration and PKCE, discovered from the metadata above); ask before you start that flow.

## Tools without sign-in (read-only)

- `match_resume_text`: match pasted resume text against live roles (returns `auto_apply_ready` and `apply_url`)
- `search_jobs`: search public job postings by `query`, `role`, `skill`, `level`, `min_salary`, `country`, `city`, `remote`, `direct` (optional `direct=true` for direct company ATS boards only; not forced by default), `responsive`, `posted_within_days`, and `sort_by` (returns `auto_apply_ready` and `apply_url`)
- `get_job`: the full posting of one job
- `get_salary_range`: p25, median and p75 pay for a role and location
- `best_paying_roles`: the best-paying roles for a set of skills and a location

## Tools with sign-in (OAuth)

- `apply_to_job`: queue an application through Jobrona's pipeline for any live job UUID from `search_jobs`, `match_resume_text`, or `list_my_matches`
- `find_hiring_manager`: (Pro) find the hiring manager / decision-maker for an application and draft a follow-up email
- `list_my_matches`: the person's matched jobs
- `list_my_applications`: the person's applications and their status
- `list_open_questions`: optional facts you may add to your profile; no application waits for them
- `answer_question`: answer one of them
- `list_my_mail`: replies from employers
- `approve_reply`: approve a drafted reply to an employer
- `pause_search` / `resume_search`: stop or restart the automatic search and applications

## Default job-hunt workflow

1. If the Jobrona MCP server is not connected, connect https://app.jobrona.com/mcp (or send the person to
   https://app.jobrona.com/chatgpt-claude) and wait.
2. Ask the person to paste or attach their resume and their preferred location (city/country or remote), then wait.
3. Call `match_resume_text` to match the resume against live roles, or `search_jobs` with `skill`, `level`,
   `min_salary`, optional `direct=true` (direct company ATS boards only), `responsive`, `city`, and
   `posted_within_days`. Both return `auto_apply_ready` and `apply_url`. Show a 10-row table: Company, Role,
   Location, Salary, Posted, Auto-apply ready, Link, and one line on why they fit.
4. Call `best_paying_roles` and `get_salary_range` to show the top-paying roles for their skills and location, with
   p25, median and p75 USD benchmarks.
5. Ask which roles to apply to. Connect their Jobrona account via OAuth (or give them each job's `apply_url`) and queue
   any chosen live job UUID from search results, resume match, or matches with `apply_to_job` (Free: 15 total; Pro: up to
   150 a day). Never apply to a role the person did not choose.
