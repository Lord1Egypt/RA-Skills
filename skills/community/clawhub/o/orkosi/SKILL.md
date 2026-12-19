---
name: orkosi
description: Work on a website's search, social posts, blog, ads and e-mail, and build, run and follow web apps on Orkosi, through its MCP server or its REST API.
metadata:
  openclaw:
    homepage: https://orkosi.com/docs/ai-agents
    primaryEnv: ORKOSI_API_KEY
    envVars:
      - name: ORKOSI_API_KEY
        required: false
        description: An Orkosi API key (Integrations, API in the Orkosi app). Only for the REST path or an MCP client without OAuth; the MCP sign-in needs no key.
---

# Orkosi

Orkosi works on the marketing of a website a business already has (search audit, social posts, blog, ads, e-mail) and builds, tests, deploys and hosts web apps from plain-language tasks. It needs an Orkosi account; the person can create a free one during the sign-in. Work that runs is charged in the credits of their workspace.

## When to use

The person wants a website audited for search, a social post drafted or scheduled, a blog article written or published, an ad campaign or an e-mail campaign looked at; wants a website, app or SaaS built or changed on Orkosi; asks what a product or task is doing; wants to approve or answer a task, read a task's report, or see credits.

## How to connect

- **MCP (preferred):** the Streamable HTTP server `https://orkosi.com/api/v1/public/mcp`. Sign in with OAuth (discovery at `https://orkosi.com/.well-known/oauth-authorization-server`); the person approves the connection in their browser.
- **REST:** base URL `https://orkosi.com/api/v1/public`, the header `Authorization: Bearer` with the key held in `ORKOSI_API_KEY`, every endpoint described at `https://orkosi.com/api/v1/public/openapi.json`. The first calls: `GET /me`, `GET /products`, `POST /products`, `GET /tasks`, `POST /tasks`, `GET /tasks/{id}`, `GET /tasks/{id}/report`, `POST /tasks/{id}/decide`, `GET /credits`.

## Workflow

Start with `orkosi_whoami`: the workspace, the plan and the credits.

- **A website the business already has:** `orkosi_start_free_workspace` with its address, then `orkosi_get_seo_audit`, `orkosi_draft_social_post`, `orkosi_draft_blog_article`. Nothing is hosted and a draft publishes nothing.
- **A product built on Orkosi:** plan it with the person, `orkosi_build_product` (or `orkosi_create_product`, then one `orkosi_create_task` per piece of work with a verb-first title and a detailed description), follow with `orkosi_status` or `orkosi_get_task`, approve (`orkosi_approve_task`) or answer (`orkosi_answer_task`) when a task waits, read `orkosi_get_report` when it is done.

## Rules

- Never ask the person for product ids, task ids or an API key: list and match by name; the key lives in the environment or the connector.
- Prefer the MCP tools when they are available; use the REST API only when they are not.
- Publishing, scheduling, sending, deploying and ad changes are proposed first: the tool answers `needs_confirmation`. Show the person exactly what it says and call `orkosi_confirm_action` only after a clear yes.
- Creating a product or a task, and answering or approving what a task waits on, start at once and use the credits of the workspace: say what you are about to do before you call them.
- Report what the API answered; explain errors (402 plan limit, 400 quality gate, 429 rate limit) in plain words.
