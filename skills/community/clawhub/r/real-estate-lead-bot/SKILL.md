---
name: leadloop-real-estate-qualifier
description: Qualify inbound real estate buyer leads (0-100 Hot/Warm/Cold score), enrich with live Zillow property comps and Google Maps neighborhood insights when available, and generate ready-to-send WhatsApp replies, email follow-ups, 7-day nurture sequences, and site-visit briefings.
---

# LeadLoop — Real Estate Lead Qualifier & Site-Visit Closer

Turn raw real estate buyer inquiries (from WhatsApp, Zillow, Rightmove, 99acres, MagicBricks, Instagram DMs, or email) into structured CRM-ready lead scores, enriched property matches, and high-converting outreach messages.

## When to Use This Skill

Use this skill whenever the user wants to:
- Qualify a real estate buyer or investor inquiry and assign a **0–100 Hot / Warm / Cold** score.
- Draft an instant **WhatsApp reply** and **follow-up email** that proposes 2 concrete site-visit slots.
- Enrich a buyer's request with live **Zillow** property listings/comps or **Google Maps** neighborhood amenities & transit checks (on Agensi.io or any MCP-enabled agent).
- Generate a **7-Day Follow-Up Sequence** (WhatsApp + Email) or a **Site Visit Briefing Card** for an agent.

---

## Step 1: Extract Buyer Qualification Signals

From the user's raw inquiry or notes, extract:
1. **Buyer Name & Contact** (if provided)
2. **Budget Range & Currency** (e.g., `$550k`, `₹3.5 Cr`, `AED 2M`)
3. **Target Location / Neighborhood**
4. **Property Type & Configuration** (e.g., `3 BHK Apartment`, `Single-Family Home`, `Commercial Retail`, `Plot`)
5. **Purchase Timeline** (`immediate` / `1-3m` / `3-6m` / `6m+` / `unknown`)
6. **Financing Status** (`cash`, `preapproved`, `needs_loan`, `unknown`)
7. **Site Visit Readiness** (`yes` / `no`)

---

## Step 2: Run Deterministic Lead Scoring

Always score the buyer consistently using the bundled zero-dependency Python script:

```bash
python scripts/score_lead.py \
  --budget "specified" \
  --timeline "immediate" \
  --financing "preapproved" \
  --location "Bandra West, Mumbai" \
  --property-type "3 BHK Apartment" \
  --visit-ready "yes"
```

### Scoring Rubric (0–100)
| Signal | Max Points | Criteria |
| --- | --- | --- |
| **Timeline Urgency** | 30 | Immediate / <30 days = 30, 1–3 months = 22, 3–6 months = 12, 6+ months / browsing = 5 |
| **Financing Readiness** | 25 | Cash buyer = 25, Pre-approved loan = 22, Needs mortgage help = 12, Unknown = 6 |
| **Budget Clarity** | 20 | Exact/range specified = 20, Approximate = 12, Not mentioned = 4 |
| **Location & Specs** | 15 | Both location & property type clear = 15, One clear = 8, Vague = 3 |
| **Site Visit Intent** | 10 | Explicitly asked to view = 10, Open to viewing = 5, No = 0 |

### Temperature Tiers
- **Hot (75–100):** Call/WhatsApp within 5 minutes and lock a site visit slot today.
- **Warm (45–74):** Send 2–3 curated matches + ask the 3 missing qualifying questions.
- **Cold (0–44):** Add to 7-day soft educational drip without pushy sales language.

---

## Step 3: Optional Live Enrichment (Agensi.io Tools)

If your agent environment provides **Zillow** or **Google Maps** tools (such as on **Agensi.io**):
1. **Zillow Property Search / Comps:** Query 2–3 active listings matching the buyer's target city, price cap, and bedroom count. Include real price, beds/baths, square footage, and address/URL in the agent briefing.
2. **Google Maps Places & Reviews:** Check nearby schools, metro/transit stations, hospitals, and top-rated cafes/parks within 2 miles (3 km) of the target neighborhood so the agent can highlight real lifestyle benefits.
3. **Graceful Fallback:** If no external property tools are connected, never fabricate addresses or MLS numbers—clearly label suggested talking points as `[Insert Your Listing Here]`.

---

## Step 4: Deliver Structured Output

Return all four sections cleanly formatted so the agent can copy-paste immediately:

### 1. Lead Scorecard (CRM-Ready)
- **Score:** `XX / 100` (**Hot** / **Warm** / **Cold**)
- **Extracted Profile:** Budget | Location | Property Type | Timeline | Financing
- **Priority Action:** Exact next step for the agent
- **3 Missing Questions to Ask Next**

### 2. Instant WhatsApp Reply (Under 80 Words)
- Warm, human, zero robotic jargon.
- Acknowledge their exact requirement (budget + location + type).
- Propose **2 concrete site visit slots** (e.g., weekday evening or Saturday morning).
- Match the buyer's preferred language if requested (English, Hindi, Marathi, Spanish, Arabic, etc.).

### 3. Professional Follow-Up Email
- High-open-rate **Subject Line**
- Concise body summarizing their search criteria, matched listings (if enriched), and clear CTA to confirm a tour.

### 4. 7-Day Multi-Touch Follow-Up Cadence (On Request)
- **Day 1 (WhatsApp):** Instant response + 2 visit slots
- **Day 2 (Email):** Curated shortlist + neighborhood highlights
- **Day 4 (WhatsApp):** Soft check-in + financing/EMI calculation offer
- **Day 7 (WhatsApp):** Polite breakup / "Still looking or paused?" high-reply message
