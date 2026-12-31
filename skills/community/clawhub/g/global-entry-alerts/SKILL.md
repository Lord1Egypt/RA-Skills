---
name: global-entry-alerts
description: Check live Global Entry, NEXUS, SENTRI, and FAST interview appointment availability across 187 enrollment centers and set up real-time opening alerts via SMS, signed HTTPS webhooks, or polling. Use when a traveler asks for Global Entry / NEXUS / SENTRI / FAST wait times, earliest open interview dates, or wants to be notified when an earlier appointment opens.
---

# Global Entry Alerts

Connect to **Global Entry Alerts** (`https://globalentryalerts.com`) natively via Remote MCP or REST to look up live Trusted Traveler interview openings across 187 enrollment centers and subscribe travelers to instant opening alerts.

## Quick Setup (Remote MCP — Recommended)

Connect directly to the Streamable HTTP MCP endpoint (no API key needed for free search or Stripe Checkout handoff):

```json
{
  "mcpServers": {
    "global-entry-alerts": {
      "url": "https://globalentryalerts.com/mcp"
    }
  }
}
```

## Workflow

1. **Search Centers & Live Availability (Free, No Auth)**
   - MCP: `search_centers({ q: "SFO", program: "Global Entry", open_only: false })`
   - REST: `GET https://globalentryalerts.com/api/v1/centers?q=SFO&program=Global%20Entry`
   - For a single center ID across programs:
     - MCP: `get_center_availability({ location_id: 5446 })`
     - REST: `GET https://globalentryalerts.com/api/v1/centers/5446`
   - If an acceptable slot is already open, share the slot date and official DHS booking link (`https://ttp.cbp.dhs.gov/`) right away.

2. **Create an Alert Watch (When Traveler Wants an Earlier Opening)**
   - Pricing: `$24.99` one-time (Single, up to 5 centers, alerts until booked up to 6 months), `$34.99` Family Plan (2–10 travelers), optional `+$9.99` Priority alerts.
   - Ask the traveler which 1–5 centers to watch, optional `before_date` (`YYYY-MM-DD`), group size (`num_people`), and preferred delivery (`phone` for SMS, your agent's HTTPS `webhook_url`, and/or event polling).
   - Call `create_watch` (`POST https://globalentryalerts.com/api/v1/watches`):
     ```json
     {
       "location_ids": [5446],
       "program": "Global Entry",
       "phone": "+14155550100",
       "before_date": "2027-03-01",
       "agent_name": "my-assistant"
     }
     ```
   - Save the returned `watch_id`, `manage_token` (shown once!), and `webhook_secret` (if using `webhook_url`).
   - Share `checkout_url` with the traveler to complete the one-time Stripe payment (or pass a Partner `X-API-Key` header for instant activation with no checkout step).

3. **Receive & Manage Alerts**
   - **Webhooks:** Verify `X-GEA-Signature: t=<unix>,v1=<hex_hmac_sha256(webhook_secret, f"{t}.{raw_body}")>` on `watch.activated` and `slot.available` callbacks.
   - **Polling (no public server needed):** Call `get_watch_events({ watch_id, manage_token, since })` (`GET /api/v1/watches/{watch_id}/events`).
   - **Update / Pause:** Call `update_watch({ watch_id, manage_token, location_ids, before_date, paused })` (`PATCH /api/v1/watches/{watch_id}`).
   - **Stop After Booking:** Call `mark_booked({ watch_id, manage_token })` (`POST /api/v1/watches/{watch_id}/booked`).

## Reference Links
- Docs: `https://globalentryalerts.com/agents`
- OpenAPI 3.1: `https://globalentryalerts.com/api/v1/openapi.json`
- Discovery: `https://globalentryalerts.com/llms.txt`
- Partner API Keys: `info@globalentryalerts.com`
