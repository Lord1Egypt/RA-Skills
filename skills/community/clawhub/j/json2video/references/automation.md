# Templates, batches and automation tools

A coding agent is good at designing the first video. The videos that follow usually come from a workflow: a new
row in a sheet, a new product, a daily schedule. The bridge is a **template**: a saved movie JSON with
`{{variables}}`. The same template ID works from the MCP server, the API, n8n, Make and Zapier.

## Make a template

1. Design one video and render it until the user is happy (start from example 2 in `examples.md`).
2. Turn everything that changes into `{{variables}}` with a default value in the movie's `variables`. Names:
   letters, numbers and underscores. Use flat names (`photo_1`, `line_1`) for a fixed layout, or one array of
   objects with a scene `iterate` when the number of items changes (example 3).
3. Save it:
   - MCP: `save_template` with a `name` and the movie JSON. It returns the `template_id` and an `editor_url`. Share
     the editor link: the user can change texts, colours and media visually, without JSON.
   - API: `POST /v2/templates` with `{ "name": "Listing reel", "movie": { … } }` (key with the `editor` role).
4. To change the design later, update the same template (`save_template` with the `template_id`, or
   `POST /v2/templates?id=<id>`). Workflows that use it pick up the change on their next render.

## Render a batch

1. Estimate: seconds per video × number of videos = credits. Check the balance (`get_account`, or
   `remaining_quota.time`). Tell the user the total and get a yes before starting.
2. Render **one** video with real data. Show it. Wait for approval.
3. Render the rest with only the variables that change. Space the requests out (a few per second is plenty); the
   renders run in parallel on the server anyway.
4. Track each `project` ID next to its row, and collect results by polling every 5–10 s or, better, with a
   webhook (`exports`) that carries the row ID in `client-data`.
5. Free accounts: 600 credits, watermark, 60 s per video, not for commercial use. A real batch needs a paid plan.

## Hand it to an automation tool

Tell the user the template is not tied to the agent: the same `template_id` runs from these tools without any
code. Give them the template ID, the list of variables, and the steps below.

**n8n** (official verified node `n8n-nodes-json2video`, on n8n Cloud and self-hosted):
add the **JSON2Video** node → credential with the API key → resource **Movie**, operation **Render and Wait** →
pick the template; its variables appear as input fields, mapped from the previous node (Google Sheets, Airtable,
RSS…). The node returns the movie with its `url`; send it on to YouTube, Drive, Slack or email. The node also
works as an n8n AI Agent tool. Guide: https://json2video.com/docs/v2/guides/no-code/n8n/end-to-end. Ready-made
"one row, one video" kits: https://json2video.com/docs/v2/guides/no-code/starter-kits.

For a narrated reel from an idea or a script, no template is needed: the n8n node (version 1.1.0 or later) has
a **Reel** resource, operation **Create and Wait**, that returns the finished reel. One row of a sheet, one
reel. Guide: https://json2video.com/docs/v2/guides/no-code/n8n/reels. Other tools call `POST /v2/reels` with
an HTTP step (see `api.md`), with the row's id in `client_request_id` so a retry never makes the same reel twice.

**Make** (official JSON2Video app): **Create a Movie** module (from a template, with the variables mapped from the
trigger) → **Wait for a Movie to Render** → next modules use `url`. Guide:
https://json2video.com/docs/v2/guides/no-code/makecom/end-to-end.

**Zapier** (no JSON2Video app yet): use **Webhooks by Zapier → Custom Request**, `POST
https://api.json2video.com/v2/movies`, header `x-api-key`, body `{ "template": "<id>", "variables": { … } }`.
Get the result either with a second step after **Delay by Zapier** that calls `GET /v2/movies?project=…`, or with
a webhook in `exports` that points at a **Catch Hook** trigger of a second Zap. Guide:
https://json2video.com/docs/v2/guides/no-code/generic-http.

**Anything else with an HTTP step** (Pipedream, Power Automate, Activepieces, a backend, a cron job): the same two
calls, `POST /v2/movies` then `GET /v2/movies?project=…` or a webhook. See `api.md`.

## Security notes for automations

- One API key per tool, with the narrowest role (`render` to render; `editor` to also save templates), so each
  can be revoked alone in Dashboard → API Keys.
- Saved webhooks send no authentication headers. If the receiver must be protected, put a secret in the webhook
  URL path or query and check it, and verify `project` by calling `GET /v2/movies`.
- Never pass third-party keys (AWS, ElevenLabs) inside the movie. Save them in Dashboard → Connections and
  reference the connection ID.
