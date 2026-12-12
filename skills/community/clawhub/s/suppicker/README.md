# Suppicker MCP Server & Agent Skill

Open US dietary supplement label lookup (**1,700+ pre-parsed NIH DSLD v9 labels**), adult **NIH ODS + EU EFSA Upper Limit (UL/CDRR)** stack auditing, verifiable third-party certification registry links, and neutral dose-normalized US cart price optimization — built for humans and AI shopping / personal assistants (**OpenClaw**, **Hermes**, **ChatGPT**, **Claude**, **Perplexity**, **Meta AI**, **Grok**).

- **Website:** https://suppicker.com
- **Remote MCP Server (Streamable HTTP — Free, No API Key):** `https://mcp.suppicker.com/mcp`
- **Official MCP Registry ID:** `com.suppicker/suppicker-mcp`
- **OpenAPI 3.1 Spec (ChatGPT Actions / REST):** https://suppicker.com/openapi.json
- **Agent Skill (`SKILL.md` for OpenClaw / ClawHub / Hermes):** https://suppicker.com/skill.md
- **LLM Index:** https://suppicker.com/llms.txt
- **Health / Liveness:** https://mcp.suppicker.com/health · https://mcp.suppicker.com/live
- **Privacy Policy:** https://suppicker.com/privacy
- **Contact:** contact@suppicker.com

---

## Quick Connect

### Remote MCP (OpenClaw, Hermes, Claude Connectors, ChatGPT Connectors, any MCP Client)

```json
{
  "mcpServers": {
    "suppicker": {
      "url": "https://mcp.suppicker.com/mcp"
    }
  }
}
```

- **Transport:** Streamable HTTP (`POST` JSON-RPC 2.0, stateless)
- **Authentication:** None required (free public read-only access)
- **Structured Outputs:** All 6 tools declare Zod `outputSchema` and emit both `content` text and `structuredContent`.

### ChatGPT Actions / REST Clients

Import `https://suppicker.com/openapi.json` with **Authentication: None**.

---

## Tools (6 Read-Only Tools)

| Tool | Purpose |
| --- | --- |
| `list_taxonomy` | Lists exact controlled slugs for `ingredients`, `chemical_forms` (including `*_unspecified` with `unknown` bioavailability tier), supported allergen filters, and US `stores`. |
| `resolve_product` | Resolves free-form bottle names, Supplement Facts OCR snippets, NIH DSLD IDs, or UPC barcodes to catalog `product_id`s with confidence scores. |
| `search_supplements` | Ranks supplements neutrally by effective elemental cost including shipping (`$/100 mg elemental Mg`, `$/1,000 mg EPA+DHA`, `$/25 g protein`), with `chemical_form_counts`, `price_verification`, `label_source`, and `did_you_mean` on unknown slugs. |
| `audit_stack` | Audits multi-bottle stacks (`product_id` and/or inline `custom_label`) against versioned adult NIH ODS DRI/UL/CDRR and EU EFSA UL tables (strict Vitamin A/D/E IU conversions, beta-carotene UL exemption, NIH synthetic folic acid vs EFSA 2023 folic acid + 5-MTHF, mineral spacing & drug-interaction references, `unaudited_ingredients`). |
| `optimize_cart` | Computes optimal 1-store vs 2-store US baskets normalized for `days_of_supply`, optional `target_daily_dose` (`ceil(target_daily_dose / active_per_serving)`), and shipping thresholds; compares the exact `product_id` across stores by default (`allow_substitute: false`). |
| `get_product_details` | Returns full parsed Supplement Facts label, `label_source`, `label_quality`, `price_verification`, official `certifications_registry` URLs (`USP`, `NSF`, `IFOS`, `Informed Choice`, `Creapure`, `TRAACS`), neutral store offers, and observed 30-day price history. |

---

## Compliance & Transparency

- **Neutrality:** Sorted strictly by match and effective unit price including shipping. Affiliate status never alters ranking.
- **No Medical Advice:** Objective Supplement Facts chemistry, NIH ODS / EU EFSA reference limits, and US retail pricing only. Zero health claims.
- **Allergen Safety (Fail-Closed):** Automated allergen exclusions currently cover `dairy`, `soy`, `fish`, and `shellfish`; unsupported allergens (`gluten`, `tree_nuts`, `peanuts`, `egg`, `sesame`) fail closed (`allergen_data: "not_available"`).
- **License:** MIT
