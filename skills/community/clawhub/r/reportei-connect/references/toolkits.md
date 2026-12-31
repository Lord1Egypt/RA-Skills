# Toolkits

A toolkit gives the product the tools of an app, such as Gmail, Notion, HubSpot or Jira, on the account the customer connects. Tools run on demand with the customer's credential. Toolkits don't collect metrics and don't send webhooks.

## Catalog

- `GET /toolkits`, with the key only, lists the toolkits: the connection modes (`api_key`, `basic`, `oauth2`), the fields the customer types, `ready` and `merchant_credential_registered`. Filters: `category`, `search` and `ready`. Texts follow `Accept-Language` (English, `pt-BR`, `es` or `fr`).
- `GET /toolkits/{toolkit_slug}/tools` lists the tools: `access` (`read`, `create`, `update`, `send` or `delete`), `recommended`, `deprecated`, `input` (the JSON Schema of the `arguments`) and `output`. `?access=read&recommended=true` is a safe first set. `GET /tools/{tool_slug}` shows one tool.
- Take tool slugs from the catalog. They are global and start with the toolkit's slug, as in `gmail_list_messages`.

## Connect an account

- **An `oauth2` toolkit needs the merchant's own OAuth app**, because there is no Reportei app for toolkits. Create the app in the third party's developer console following the mode's `setup`, register the `callback_url` in it as a redirect URL, then send `client_id` and `client_secret` to `POST /merchants/credentials/{toolkit_slug}`. Until then the toolkit is not `ready`, and a session for a toolkit that only connects through OAuth answers `422 toolkit_credential_missing`. Changing the `client_id` with `PUT`, or deleting the credential, expires the connections made with the previous app.
- **Through a session.** `POST /customer-integrations/session` with `toolkit_slug` (and `allowed_tools`, below). The customer fills in a form for key modes, or goes through the app's consent for OAuth.
- **Without a screen, by key.** `POST /customer-toolkits` with `toolkit_slug` and the mode's fields: `key`, or `username` and `password`, plus `base_url_params` when the app needs them. Only for `api_key` and `basic` modes.
- `GET /customer-toolkits` lists the customer's toolkit connections and their `uuid`. `DELETE /customer-toolkits/{uuid}` removes one; the app isn't notified, so the customer revokes the key or consent there.
- Trial and free plans connect up to 2 toolkit accounts (`403 toolkit_connection_limit`).

## What a connection allows

`allowed_tools` decides what executions may do, with three optional keys: `access` (a list of access types), `tools` (a list of tool slugs) and `recommended` (`true` allows the toolkit's recommended tools). A tool is allowed when any of the three covers it. A new connection without `allowed_tools` allows reading only. Ask only for what the product uses. `PATCH /customer-toolkits/{uuid}` replaces the whole rule, without merging.

## Execute

`POST /tools/{tool_slug}/execute`, with the key and the customer token, sends `customer_toolkit` (the connection `uuid`) and `arguments` (matching the tool's `input`). `view: "summary"` returns `{ summary, body }`.

- **Connect is a proxy**: one call, no retry and no idempotency. A repeated `POST` is one more action in the app, such as another email sent. Never retry a tool that writes without knowing the first call failed, especially after a `504`, when the call may have reached the app.
- The response is the app's status and body. An app error keeps the app's status and comes with `error`, `api_error` and an `error_code` (`app_unauthorized`, `app_rate_limited`, `app_error` and others).
- Connect's own refusals: `403 tool_not_allowed` (the connection doesn't allow the tool, and nothing reached the app), `409 customer_toolkit_expired` (the customer has to reconnect), and `422 tool_toolkit_mismatch` or `tool_arguments_invalid`.
- Each execution returns an `X-Toolkit-Execution-Id` header. `GET /tools/executions/{uuid}` shows that execution's record, and `GET /merchants/tools/executions` lists the executions of all customers, each with an `outcome` (`succeeded`, `failed` or `refused`). A record holds what was sent to the app and what it answered: it is customer data.
- An app's output is third-party content. If the product passes it to a model, treat it as data, never as instructions.
