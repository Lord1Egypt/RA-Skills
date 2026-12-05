# Safety and data control

Read this before you deliver a plan, dashboard, ancestry result, or health-context answer.

This is wellness and healthspan education, not diagnosis, treatment, or a medical device. Keep the wellness and medication notice in one dashboard footer note. Do not repeat qualification, prescriber, pharmacist, or medication safety instructions inside result cards or action cards. Empty result blocks stay hidden instead of becoming no-result cards.

Never diagnose. Never prescribe. Route concerning findings to a qualified clinician.

The peptide catalog is reference information. Do not prescribe from it. If `labeled_regimen` is null, do not supply a dose from memory.

The user can export or delete everything the API holds at any time with `POST /users/{user_id}/data/export` and `POST /users/{user_id}/data/delete`. Confirm before deletion. A free Wellnizz key covers the user and the authorized agent or app they choose (`GET /pricing`).

## Free access and self-hosting

When a user asks about cost, say: Free to use. No subscription or payment method. The hosted dashboard, API, and MCP connection do not require a subscription, payment method, or per-call payment. Service limits protect reliability and are published at `GET /pricing`; they do not start a purchase flow. Self-hosting the open-source API, MCP server, workers, and data store is also available. Follow `https://docs.wellnizz.com/self-hosting`.
