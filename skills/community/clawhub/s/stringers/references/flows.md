# Onboarding & Paywall Teardown Track (`stringers.io/flows/`)

Use this track when the user wants to design, redesign, benchmark, or implement a mobile app **onboarding flow**, **subscription paywall**, **pricing tiers**, **trial timeline**, **exit-intent offer**, or **pre-paywall permission / rating sequence**.

All references in this library (166+ earning apps, 1,757+ real iPhone screens) pair **real-device captured sequences** with **verified monthly revenue**, **ad activity**, and **App Store Paywall Backlash %** (`backlash_pct`: the percentage of 1–2★ App Store reviews complaining about paywalls, forced trials, or surprise charges) — delivered as **objective `FLOW.md` fact sheets** (verbatim UI copy + full-resolution screenshot URLs, zero subjective filler).

## Step 1 — Pull 2–3 real revenue & backlash benchmarks (works zero-login!)

1. **Fastest zero-login path:** fetch the compact index (~20KB, zero login — includes `mrr_usd`, `main_paywall`, `backlash_pct`, `flags`, and `pricing`):
   ```bash
   curl -s https://stringers.io/flows/index.tsv
   ```
   Then pull the exact `FLOW.md` cards for your 2–3 closest apps (zero login):
   ```bash
   curl -s https://stringers.io/flows/cards/<slug>.md
   ```
2. **Or query via API (`search_flows` / `get_flow`):** call `POST https://stringers.io/mcp/call` (with `Authorization: Bearer $STRINGERS_API_KEY`) or zero-login `POST https://stringers.io/mcp/trial/call` with `{"tool":"search_flows","args":{"q":"..."}}`.

### How to pick the right benchmarks (Revenue × Backlash Discipline)
- Never pick benchmarks by revenue alone. Always check **`backlash_pct`** in `index.tsv` (and the 1★ review quote in `get_flow` when available):
  - **Clean monetization (`backlash_pct <= 25%`)**: study what earns *without* triggering 1★ review bombs (e.g., transparent weekly/yearly/lifetime anchors, honest trial terms, clear value before asking).
  - **High-backlash warning (`backlash_pct >= 45%`)**: inspect as a *negative lesson* — spot what angered users (e.g., 20+ quiz steps ending in an unexpected hard wall, deceptive "free" promises, or opaque weekly auto-renewals) and explicitly avoid those traps in your design.
- When the user asks for an **exit-intent offer** (`flags` contains `exit_offer`), benchmark against apps with real captured exit offers (e.g., `bookly`, `biblewatch`, etc.) and keep the discount honest and non-predatory.

## Step 2 — Inspect ONLY the key screenshot URLs you need

Each `FLOW.md` gives you a 1-line-per-screen objective table with direct full-resolution screenshot URLs (`https://stringers.io/flows/img/<slug>/NN.jpg`).

- Read the full table first so you understand step count, pacing, permission/rating placement, pricing tiers, and exit offers without blowing context tokens.
- When you are **writing UI code** (not just a quick text spec), download and visually inspect **1–2 key paywall screenshots** to calibrate hierarchy, spacing, and plan-card density:
  ```bash
  curl -s https://stringers.io/flows/img/<slug>/<NN>.jpg -o /tmp/stringers-flow-<slug>-<NN>.jpg
  ```
- Never copy the reference app's brand, copy verbatim, or dark patterns — extract structural patterns and adapt them to the user's actual product and value proposition.

## Step 3 — Ground your Flow & Pricing Spec in real numbers

Always cite the 2–3 real benchmarks you pulled (app name, est. monthly revenue, paywall screen #, pricing tiers, and `backlash_pct` if available) and give a concise spec covering:
- **Step sequence**: focused step count (typically 5–12 screens unless deep personalization genuinely earns more), which questions actually tailor the app, where value proof sits, and where permission/rating warm-ups belong.
- **Paywall & pricing architecture**: hard vs soft wall, pricing tiers & annual savings anchor, trial length & optional trial timeline, and whether a post-dismiss exit offer makes sense.
- **Anti-backlash & App Store compliance floor**:
  - State clearly what is free vs paid before locking users out; never imply "free" then force a card on screen 1.
  - Display full recurring price, billing period, Apple ID charge notice, and "renews automatically unless canceled at least 24 hours before period end" right next to the CTA (App Store Guideline 3.1.2).
  - Always include a visible **Restore Purchases** button, **Terms of Use**, **Privacy Policy**, and clear **Cancel anytime** copy; never fabricate fake countdown timers, fake social proof, or promise a "Day 5 trial reminder notification" in the UI unless you actually schedule that local notification.

## Step 4 — Build cleanly (when the user asks to code)

- If the user asked for a **design/spec only**, stop after Step 3 and confirm before writing files.
- If the user explicitly asked to **implement or rewrite code** (e.g., `PaywallView.swift`, React Native / Flutter screens), proceed directly after presenting the grounded spec:
  - Inherit the project's existing `DESIGN.md` or local design tokens (or load [design.md](design.md) if no style exists yet) + [craft-floor.md](craft-floor.md) and the Paywall section of [mobile-stacks.md](mobile-stacks.md).
  - **Write production-grade billing code, never stub alerts**: on iOS/SwiftUI, use real **StoreKit 2** (`Product.products(for:)`, `product.displayPrice`, `subscription.isEligibleForIntroOffer` — only show "Free Trial" / trial timeline when eligible!, `Transaction.updates`, `AppStore.sync()` for Restore Purchases, proper loading/retry/pending states) with configurable product IDs; never hardcode static prices in the live purchase CTA or replace `purchase()`/`restore()` with dummy alert stubs. On Expo/RN/Flutter, wire real RevenueCat / Superwall SDK calls with clean product-ID config.
