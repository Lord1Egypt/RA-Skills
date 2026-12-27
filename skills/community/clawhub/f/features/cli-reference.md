# CLI Reference

Every GrocerClaw command emits deterministic JSON to `stdout` (exit code `0` on success, `{"error": "..."}` with exit code `1` on failure).

Invoke via the installed wrapper (`~/.grocerclaw/runtime/bin/grocerclaw`) or directly from source (`python3 -m grocerclaw.cli --db <path>`).

---

## Stores & Reference Prices

```bash
grocerclaw stores list
grocerclaw stores add "Mercadona" [--notes "supermarket"]
grocerclaw stores update "Mercadona" --new-name "Mercadona Centro"
grocerclaw stores remove "Mercadona" [--undo]

grocerclaw price set "Mercadona" "aceite" 1.90 --unit ml --size 500
grocerclaw price list ["tomate"]
grocerclaw price history "tomate" [--store "Mercadona"] [--limit 10]
grocerclaw price compare "tomate" [--best-value] [--json]

grocerclaw price watch add --product "tomate" --lt 1.50 [--store "Lidl"]
grocerclaw price watch add --product "aceite" --gt 6.00
grocerclaw price watch list
grocerclaw price watch remove --product "tomate" [--store "Lidl"]
```

- Unit prices are normalized automatically to canonical units (`g → kg`, `ml → l`, `ud`).
- `price compare` never mixes incompatible canonical units (`unit_mismatch: true` + `warnings`).

---

## Inventory, Thresholds & Expiry Calendar

```bash
grocerclaw inv list
grocerclaw inv adjust "yogur" 6 --unit ud --expires 2026-12-24
grocerclaw inv adjust "arroz" -0.5
grocerclaw inv threshold "leche" 2
grocerclaw inv threshold "sal" 0           # mute low-stock alerts for salt
grocerclaw inv threshold "sal" --clear     # revert to global threshold
grocerclaw inv ical [--days 14] [--out expiries.ics] [--json]
```

---

## Shopping Cart, Trips & Multi-Store Planning

```bash
grocerclaw cart add "tomate" --qty 2 --unit kg --price 1.60 --store "Mercadona"
grocerclaw cart list
grocerclaw cart clear [--undo]

# Multi-store planning (zero GPS, zero coordinates, zero tracking)
grocerclaw cart plan [--visit-order Lidl,Mercadona,Alcampo] [--store Lidl] [--on YYYY-MM-DD]
grocerclaw trip plan [--visit-order Lidl,Mercadona,Alcampo] [--on YYYY-MM-DD]

# Record completed purchases
grocerclaw trip finish --store "Mercadona" [--category alimentacion]
grocerclaw trip create --from cart --plan
grocerclaw trip list
grocerclaw trip show <trip_id>
```

---

## Smart Suggestions & Actionable Insights

```bash
# Smart shopping plan (expiries + low stock + household restock + routine frequency + flyers)
grocerclaw suggest plan [--on YYYY-MM-DD] [--week] [--days 3]
grocerclaw suggest plan --add [--max 10]

# Deterministic expiry consumption plan (no LLM)
grocerclaw suggest caducidad [--on YYYY-MM-DD] [--days 7]

# Read-only actionable proposals (recurring_due, threshold_suggest, price_watch_suggest, goal_drift)
grocerclaw suggest insights [--on YYYY-MM-DD] [--days 90] [--json|--table]
```

---

## Receipts (Vision-First / OCR + Structured Extraction)

```bash
# One-step photo preview (read-only) -> confirm -> apply
grocerclaw receipt batch "<photo.jpg>" [--store "Lidl"]
grocerclaw receipt batch "<photo.jpg>" --apply

# Step-by-step pipeline
grocerclaw receipt ocr "<photo.jpg>"
grocerclaw receipt extract <receipt_id> [--no-llm]
grocerclaw receipt apply <receipt_id> \
  --items '[{"product":"tomate","qty":2,"unit":"kg","price":1.50}]' \
  --categories '["alimentacion"]' \
  --store "Alcampo" [--total 3.00]

# Audit & reversible undo
grocerclaw receipt list
grocerclaw receipt show <receipt_id>
grocerclaw receipt undo <receipt_id>
```

---

## Expenses, Budgets, Alerts & Bank CSV Import

```bash
grocerclaw expense add 12.50 --store "Mercadona" --description "quinoa" [--category alimentacion] [--by "Ana"]
grocerclaw expense summary [--period week|month] [--category alimentacion] [--on YYYY-MM-DD]
grocerclaw expense list [--all]

grocerclaw category list
grocerclaw category set "papel de cocina" --category hogar
grocerclaw category unset "papel de cocina"

grocerclaw goal set "Groceries" 300 month --category alimentacion
grocerclaw goal set "Weekly Food" 80 week --category alimentacion
grocerclaw goal status [--on YYYY-MM-DD]
grocerclaw goal forecast [--on YYYY-MM-DD] [--name "Groceries"]
grocerclaw goal projection [--month YYYY-MM] [--on YYYY-MM-DD]
grocerclaw goal remove "Groceries" [--undo]

grocerclaw alerts [--on YYYY-MM-DD] [--limit 10]

# 100% local deterministic bank CSV import + batch undo
grocerclaw import csv "statement.csv" --dry-run
grocerclaw import csv "statement.csv" [--store-map map.json]
grocerclaw import undo --batch <batch_id>
```

---

## Reports, Natural-Language SQL & Morning Digest

```bash
grocerclaw report month [--on YYYY-MM-DD] [--top 10] [--by "Ana"]
grocerclaw report week [--on YYYY-MM-DD] [--top 10]
grocerclaw report anomalies [--weeks 4] [--on YYYY-MM-DD]
grocerclaw report cost [--month YYYY-MM] [--json]
grocerclaw report ask "How much did I spend by category in December 2026?" --json

grocerclaw digest morning [--on YYYY-MM-DD] [--top 3] [--chart weekly.png] [--weeks 8]
```

---

## Flyers, Recipes & Voice Notes

```bash
# Supermarket flyers (always tagged with availability-not-verified disclaimer)
grocerclaw flyer add "<flyer.jpg|flyer.pdf>" [--store "Lidl"] [--valid-until YYYY-MM-DD]
grocerclaw flyer add --manual --store "Mercadona" --p "leche 1l:0.89" --p "pan:0.65"
grocerclaw flyer list
grocerclaw flyer show <id>
grocerclaw flyer use <id> --product "leche 1l" [--add-to-cart] [--qty 2]
grocerclaw flyer remove <id> [--undo]

# Recipes (inventory-grounded, expiry-prioritized)
grocerclaw recipes suggest [--max 3] --json
grocerclaw recipe add --name "Tortilla" --uses "patata:3 ud,huevo:3 ud,cebolla:1 ud"
grocerclaw recipe list
grocerclaw recipes missing --meal "Tortilla" [--add-to-cart] --json

# Voice notes (pluggable ASR: text, GROCERCLAW_ASR_CMD, or audio-capable LLM)
grocerclaw voice apply --text "Bought 2 kilos of tomatoes at Lidl for 3.20 euros" --json
grocerclaw voice apply --text "..." --apply
grocerclaw voice note "voice.ogg" [--apply] --json
```

---

## Family Mode, PWA, Diagnostics & Backup

```bash
# Family allowlist snippet (never edits ~/.openclaw/openclaw.json directly)
grocerclaw settings set owner_chat_id <owner_chat_id>
grocerclaw family add <member_chat_id> --name "Ana"
grocerclaw family list
grocerclaw family snippet --show
grocerclaw family remove <member_chat_id>

# Mobile Mini App / PWA
grocerclaw web --host 127.0.0.1 --port 8090
GROCERCLAW_WEB_TOKEN="$(openssl rand -hex 24)" grocerclaw web --host 0.0.0.0 --port 8090

# Diagnostics, LLM test, settings, backup & portable export
grocerclaw init --demo [--force]
grocerclaw demo [--force]
grocerclaw doctor --json
grocerclaw llm test [--sample] --json
grocerclaw settings list
grocerclaw backup --out /path/to/backup.db
grocerclaw export --format json|csv --out /path/to/export_dir
```
