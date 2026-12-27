---
name: gogcli-mcp-forms
description: Use when the user asks to create, edit, publish or read Google Forms, add or reorder questions, or read form responses. Requires gogcli (`gog`) installed and authorised for the `forms` service.
---

# gogcli-mcp-forms

Google Forms MCP server via [gogcli](https://github.com/openclaw/gogcli) — auth + forms, questions, publishing, responses and response watches.

- **Source:** [github.com/chrischall/gogcli-mcp](https://github.com/chrischall/gogcli-mcp)

## Requirements

- [gogcli](https://github.com/openclaw/gogcli) installed and authenticated: `gog auth add your@gmail.com --services forms`
- Node.js 22 or later

## Setup

```json
{
  "mcpServers": {
    "gogcli-forms": {
      "command": "npx",
      "args": ["-y", "gogcli-mcp-forms"],
      "env": {
        "GOG_ACCOUNT": "you@gmail.com"
      }
    }
  }
}
```

## Tools (23)

Responses need the `forms.responses.readonly` scope, which `--services forms` grants. `gog_forms_publish` (when publishing) and `gog_forms_watch_create` ask the user to confirm first.

| Tool | Description |
|------|-------------|
| `gog_auth_add` | Authorize a Google account via browser-based OAuth |
| `gog_auth_health` | Live per-account token health: validity, age, and pre-expiry warnings (detects invalid_grant) |
| `gog_auth_add_url` | Begin remote/headless OAuth (step 1): return a sign-in URL to open in any browser |
| `gog_auth_add_complete` | Complete remote/headless OAuth (step 2): exchange the pasted redirect URL and store the token |
| `gog_auth_list` | List all Google accounts stored in gogcli |
| `gog_auth_status` | Show gogcli auth configuration |
| `gog_auth_services` | List Google services and OAuth scopes supported by gogcli |
| `gog_auth_run` | Run any gog auth subcommand (escape hatch) |
| `gog_forms_get` | Get a Google Form: its title, settings and questions |
| `gog_forms_responses_list` | List the responses submitted to a Google Form |
| `gog_forms_responses_get` | Get one response submitted to a Google Form |
| `gog_forms_run` | Run any gog forms subcommand not covered by the other tools |
| `gog_forms_raw` | Dump the raw Forms API response for a form (lossless JSON) |
| `gog_forms_create` | Create a new, empty Google Form |
| `gog_forms_update` | Update a form's title, description or quiz mode |
| `gog_forms_publish` | Publish a form to respondents (confirmation-gated) or unpublish it |
| `gog_forms_questions_add` | Add a question (text, paragraph, choice, scale, date, time; quiz answers and points) |
| `gog_forms_questions_delete` | Delete a question by index (responses are kept) |
| `gog_forms_questions_move` | Move a question to a new position |
| `gog_forms_watch_create` | Send a form's response or schema events to a Pub/Sub topic for 7 days (confirmation-gated) |
| `gog_forms_watch_list` | List a form's Pub/Sub watches |
| `gog_forms_watch_renew` | Renew a form watch for another 7 days |
| `gog_forms_watch_delete` | Delete a form watch, stopping its notifications |
