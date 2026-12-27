# Mobile PWA & Family Mode

## Mobile Mini App / PWA

GrocerClaw includes a zero-framework, vanilla-JS Progressive Web App served directly from Python's `http.server` — no Node build step, no external CDNs, and strict write boundaries.

### Starting the Server

=== "Local Loopback (Default, No Token)"

    ```bash
    ~/.grocerclaw/runtime/bin/grocerclaw web \
      --host 127.0.0.1 --port 8090 \
      --db ~/.grocerclaw/runtime/data/grocerclaw.db
    # Open: http://127.0.0.1:8090/
    ```

=== "Phone over LAN (Mandatory Token)"

    ```bash
    export GROCERCLAW_WEB_TOKEN="$(openssl rand -hex 24)"   # never commit
    ~/.grocerclaw/runtime/bin/grocerclaw web \
      --host 0.0.0.0 --port 8090 \
      --db ~/.grocerclaw/runtime/data/grocerclaw.db
    # Open on phone: http://<machine-ip>:8090/?token=<GROCERCLAW_WEB_TOKEN>
    ```

!!! warning "Mandatory LAN Authentication"
    Binding outside loopback (`--host 0.0.0.0` or LAN IP) **refuses to start** unless `GROCERCLAW_WEB_TOKEN` is set. Requests to `/`, `/index.html`, and `/api/*` without a valid `?token=...` query parameter or `X-Web-Token` header return HTTP `401 Unauthorized`.

### Views & API Surface

| View | Endpoint(s) | Capabilities |
|---|---|---|
| **SUMMARY** | `GET /api/summary` | Expiring items, low stock, weekly spend, budget goal & projection |
| **INVENTORY** | `GET /api/inventory` | Stock quantities, per-product thresholds, expiries, search & quick add-to-cart |
| **CART** | `GET /api/cart`, `POST /api/cart/add`, `POST /api/cart/clear` | View cart subtotal, add/clear items, copy pre-formatted Telegram prompt (*"Pedir al agente"*) |
| **PLAN** | `GET /api/plan` | Smart shopping plan + multi-store breakdown |
| **FLYERS** | `GET /api/flyers` | Active promos with mandatory availability-not-verified disclaimer |
| **HEALTH** | `GET /api/health` | Service & DB readiness check |

### Security Boundaries of the PWA

- **Read-only SQLite connections** for every `GET /api/*` endpoint.
- **Cart-only writes:** The web server can **only** touch the `cart` table (`POST /api/cart/add`, `POST /api/cart/clear`). It **cannot** create expenses, apply receipts/flyers, alter inventory, or change prices — all financial and stock mutations remain behind the agent/CLI with confirm-before-write.
- **Offline-aware service worker (`sw.js`):** Caches static UI assets (`app.js`, `style.css`, `manifest.json`, icons) while enforcing **network-first, never-cached** behavior for `/api/*`.

---

## Family Mode (Multi-Chat Allowlist)

Share one household database across family members in Telegram without building a complex multi-tenant SaaS:

```bash
GC=~/.grocerclaw/runtime/bin/grocerclaw

# 1. Register the owner chat ID
$GC settings set owner_chat_id <owner_chat_id>

# 2. Add household members
$GC family add <member_chat_id> --name "Ana"
$GC family list

# 3. Inspect the generated snippet (CLI never edits ~/.openclaw/openclaw.json directly)
$GC family snippet --show

# 4. Remove a member (owner cannot remove itself)
$GC family remove <member_chat_id>
```

### How It Works

1. `family add` updates `settings.family_members` and regenerates `~/.grocerclaw/grocerclaw-family.snippet.json` containing `{"allowlist": [owner, ...members]}`.
2. You merge that allowlist into your OpenClaw Telegram config (`channels.telegram.allowFrom`). GrocerClaw **never mutates `~/.openclaw/openclaw.json`** on its own.
3. Optional member attribution (`expense add --by "Ana"`, `report month --by "Ana"`) records `expenses.member` as metadata so households can filter spending reports while keeping one shared pantry and cart.

!!! info "Honest Scope"
    Family mode is **one agent, one shared SQLite database**. Attribution (`--by`) is metadata, not role-based access control, and all household writes still follow confirm-before-write.
