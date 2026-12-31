# Customers, sessions and connections

## Customers

- `POST /customers` takes `name`, which doesn't need to be unique. The 201 body is `{"customer": {...}}` with the `uuid` and the `api_token`, the customer token. It appears only in this response.
- `GET /customers` and `GET /customers/{uuid}` read customers. Lists are paginated with `page` and `per_page`, and the body has `data` and `meta` (`current_page`, `last_page`, `per_page`, `total`).
- `PUT /customers/{uuid}` renames a customer. `name` is required on `PATCH` too: there is no partial update.
- `DELETE /customers/{uuid}` is irreversible: it removes the customer's connections, and their token stops working.
- `GET /customers/settings`, with the customer token, returns that customer and their connections.
- `GET /customers/integrations`, with the key only, lists every customer with their connections and toolkit connections. `integrations=expired` returns only the customers with an expired connection, the ones to ask to reconnect.
- A customer that doesn't exist or isn't yours answers 403, not 404.
- Never send `is_paying`, `trial_ends_at` or `api_token`: they belong to the server, and sending them is refused.

## Integration sessions

`POST /customer-integrations/session`, with the key and the customer token, returns `integration_session.session_link`. Send the customer there: Connect shows the platforms, runs the authorization and creates the connections.

- **Lifetime.** 5 minutes by default; `expires_in_minutes` goes up to 1440. Open the session when the customer asks to connect, not in advance. Each new session invalidates the previous one of the same customer, so never open two in parallel.
- **Return.** `redirect_url` (`http` or `https`) is where the customer lands at the end; `close_on_finish: true` closes the tab instead. `locale` sets the screen language: `pt_BR`, `en`, `es` or `fr`.
- **What can be connected.** `limits` restricts the session. `integration_count`, `same_type_integration` and `same_integration_across_customers` take integers, and `available_integrations` takes an array of slugs from `GET /integrations`. `limit_reached_url` receives the customer when a limit blocks them.
- **Your own account picker.** `skip_session_screen: true` with a `source_slug` sends the customer straight to that platform's consent, with no Connect screen. They come back to `redirect_url` with `?session_uuid={uuid}`, and the backend lists the authorized accounts with `GET /customer-integrations/session/{uuid}/accounts` and connects the chosen ones with `POST /customer-integrations/session/{uuid}/accounts` (`source_ids`, up to 20 per call, all or nothing, single use). A `409` with `accounts_loading` means the accounts are still arriving: retry in a few seconds. On failure, `redirect_url` receives an `error_code`: `authorization_denied`, `authorization_failed` or `resource_limit_exceeded`. A platform that can't connect without the screen answers `422 skip_session_screen_not_supported`. The session lifetime covers the whole flow, consent included, so raise `expires_in_minutes` if the picker needs more time.
- **Toolkits** use the same route with `toolkit_slug` and `allowed_tools`; see [toolkits.md](toolkits.md).
- **One account for several customers.** `POST /customer-integrations/session-shared` takes `redirect_url`, `source_slug` and `source_ids`, one `customer_uuid` and `source_id` pair per customer, and returns a single link.
- **Plan limits.** Trial and free accounts connect up to 2 accounts in total, and removing a connection doesn't free the slot. The customer sees the refusal inside the session.

## Connections

- `GET /customer-integrations`, with the customer token, lists that customer's connections with the `uuid` that metrics, posts and ads ask for; `GET /customers/integrations` returns the same `uuid` for every customer. Each item has `status`, `integration.slug`, `source_id` and `source_name`.
- `status`: only `active` returns data. `expired` needs the customer to authorize again through a new session. `revoked` is refused by metrics, ads and posts until it is `active` again. `synchronizing` and `synchronization_error` also exist. Subscribe to `customer_integration.status_updated` (see [webhooks.md](webhooks.md)) to know when to ask for a reconnection.
- `POST /customer-integrations/{uuid}/update-status` records a status you already know, for example when the customer revoked access on the platform. It also pauses a connection: set `revoked`, and `active` to use it again, only while the customer still wants it connected. The access isn't renewed while it is revoked, so after a long time the customer may need to authorize again. Revoking or removing a connection doesn't take it off billing automatically: the period it was used is charged, and the lower price applies from the next renewal. `GET /customers/integrations` returns when it was last turned off in `deactivated_at`.
- `DELETE /customers/integrations/{uuid}`, with the key and the customer token, removes a connection. `DELETE /customer-integrations/{uuid}` is the route the authorization screen uses, authenticated by a live session (`session_id` in the query), not by the key. To remove everything a customer connected, delete the customer.

## The merchant's own Meta app

Connections use Reportei's apps by default. For `facebook_ads`, `facebook`, `instagram_business` and `instagram`, the merchant can register its own app, so the consent screen shows their brand and API usage counts against their quota.

- `GET /merchants/credentials/{integration_slug}` returns the `callback_url` to add to the app's valid OAuth redirect URIs (for `instagram`, in the Instagram app's business login settings). Don't enable "Require App Secret" in the app.
- `POST /merchants/credentials/{integration_slug}` registers `client_id` and `client_secret`, one credential per integration. `PUT` replaces it and `DELETE` removes it.
- Changing the `client_id` with `PUT`, or deleting the credential, marks every connection made with that app as `expired`; the response counts them in `invalidated_connections`, and those customers reconnect through a new session. A new `client_secret` for the same app invalidates nothing.
- Only new connections use the app; existing ones stay on Reportei's app until they are redone.
- Connect doesn't renew tokens issued by the merchant's app. Meta's user token lasts about 60 days, and after Meta invalidates it the connection still reads `active` but returns empty data until the customer reconnects.
