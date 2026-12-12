---
name: careerboom
description: Connect the CareerBoom remote MCP server to search jobs, tailor ATS resumes and cover letters, track applications, and run Auto Apply.
version: 1.0.0
metadata:
  openclaw:
    homepage: https://careerboom.ai/en/us/features/mcp-connect
---

# CareerBoom

Use CareerBoom as a remote MCP server for job search. The server is hosted by CareerBoom. This skill does not include the server source.

## Connect

Endpoint: `https://mcp.careerboom.ai`

Transport: Streamable HTTP. Authentication is OAuth 2.1 with PKCE and Dynamic Client Registration. The client opens a CareerBoom consent screen; the user signs in with their own CareerBoom account.

```json
{
  "mcpServers": {
    "careerboom": {
      "url": "https://mcp.careerboom.ai"
    }
  }
}
```

Docs: https://careerboom.ai/en/us/features/mcp-connect

## What you can do

- Search jobs and score them against the user's career profile.
- Tailor an ATS resume and a cover letter for a specific job.
- Track applications, notes, contacts, and the interview calendar.
- Read the job-search mailbox and run Auto Apply.

The server exposes 93 tools. Call `get_career_profile` before editing the profile so you use real item ids.

## Cost

CareerBoom has a free plan. Autopilot is a paid plan and is what unlocks the `@inbox.careers` mailbox and Auto Apply. Pricing is on https://careerboom.ai. This skill is free to install. Do not send applications, emails, or profile changes the user did not ask for.

Privacy: https://careerboom.ai/en/privacy
Terms: https://careerboom.ai/en/terms-of-use
