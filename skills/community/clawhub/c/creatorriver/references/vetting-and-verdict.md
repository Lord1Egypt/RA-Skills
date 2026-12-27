# Creator Vetting & Four-Tier Verdict Guide

Use this reference when evaluating search candidates, comparing creators for a shortlist, or interpreting `get_creator` profiles across YouTube, TikTok, Instagram, and X.

## 1. What Each Stage Exposes (Locked vs. Unlocked Semantics)

Check `identityAccess.unlocked` before interpreting missing evidence. Reading a profile costs zero credits in either state.

| Stage | Evidence available when recorded | Access limits |
| :--- | :--- | :--- |
| Search, browse or similar | Creator ID and name, platform, followers, performance, email availability, saved and campaign status, `hasTikTokShop` and `tiktokShopCategories` | Check `identityUnlocked` and `emailUnlocked` independently. Use the detail call for external identity. |
| Locked `get_creator` | Top audience country, posting cadence, recent post metrics and `tiktokShop`. Check `identityAccess.hasAudience` and `identityAccess.hasPricing` for available detail. | Handle, profile URL, video titles and URLs, audience shares and breakdowns, and estimated prices remain hidden. |
| After `unlock_creator` (0.5 credits once) | Handle, profile URL, video IDs, titles, links, detailed audience and estimated pricing where available | Email requires a separate reveal. An unavailable metric stays unknown. |

### TikTok Shop evidence

- For a product brief, use the closest supported category from `get_search_filters`. If the requested product is narrower than the category, add content terms to `search_creators` and state which details remain unverified. For content alone, use a topic query or niche.
- Check the full `tiktokShopCategories` array. A creator with kitchenware first and baby products second still matches a baby product brief. Report the relevant category.
- `markets` filters creator location. `audienceCountries` filters the largest audience country. Verify the Shop storefront separately with `get_creator` → `tiktokShop.market`.
- For a brief requiring shopping videos, prefer a documented `tiktokShop.videoCount` over a showcase alone. `productCount` and `videoCount` are creator totals. Missing counts are unknown. These fields cannot establish orders, sales revenue or video counts for one category.
- A minimum or maximum 30-day GMV filter requires a reported value and implies a showcase. Use USD for both bounds, even when the Shop uses another currency. For a range within one market, report the original `tiktokShop.videoGmv30d` with `currency`. Compare markets with `videoGmv30dUsd`. A zero is a reported zero. A null value means no reported figure. Video GMV covers the creator’s shoppable videos across categories and cannot establish profit, order count or the performance of a single product.

## 2. Two-Pass Screening Method

1. **Pass 1 — Coarse Triage (List Level):**
   - Filter on hard constraints (`platforms`, `markets`, `languages`, follower band, `lastPostWithinDays`, `hasRecentViral`).
   - Treat search cards as **candidate hypotheses**, not final recommendations. Check `campaignMemberships`, `identityUnlocked`, and `emailUnlocked` on each row so you do not re-pitch active campaign creators or overestimate unlock cost.
   - Only save candidates to a list when requested. A preview can proceed directly to free profile checks.
2. **Pass 2 — Evidence Check (`get_creator`, Free):**
   - **Reach floor vs. outliers:** compare **median views** against **average views** across `latestContentSamples`. If the average is much higher, check for outliers and report the median as typical reach.
   - **Format separation:** check `latestContentSamples[].format` and `durationSeconds`. Do not mix YouTube Shorts reach with long-form integrations, or Instagram static image posts with Reels views.
   - **Engaged audience fit:** start with the top audience country. Use audience percentages, age and gender only when unlocked and available. Creator registration country and audience country often differ (e.g., a UK or Canadian creator with 55% US viewers).
   - **Cadence & sponsorship load:** check `publishedAt` gaps and `sponsored` / `brands` entries. Recent sponsorships indicate past brand work. Flag possible competing sponsors for review.
   - **Null discipline:** distinguish locked from unavailable fields. Never substitute zero for an unknown share or price.

## 3. Four-Tier Scoped Verdict Rubric

Lead every recommendation summary with a scoped verdict tied strictly to the evidence checked:

| Verdict | When to Assign | Recommended Next Step |
| :--- | :--- | :--- |
| **Strong match** | Audience market, recent median views, format, and posting cadence all align with the brief with no major red flags. | Ready for `reveal_contact` (or `unlock_creator` visual check) and personalized outreach. |
| **Workable with caveats** | Core topic and audience fit, but one named risk needs attention (e.g., wide view variance, slower cadence, or borderline market share). | Keep in shortlist (`add_to_list`); surface the caveat and let the user decide whether to unlock. |
| **Needs channel check** | Metrics look promising, or demographic breakdown is partial (`null`), so visual content tone or exact recent topics decide fit. | Suggest unlocking (`0.5` credits) to inspect `@handle`, `profileUrl`, and exact recent video titles/URLs before committing outreach. |
| **Pass** | Material mismatch on target market, format, inactivity, or off-brief content. | Skip (or call `exclude_creator` if the user rules them out for the campaign). |

## 4. Presenting a Shortlist

Keep shortlist summaries scannable and decision-oriented:
- Group shared search assumptions once at the top instead of repeating them per creator.
- For each candidate, show: **Name & Platform**, **Followers & Typical Views (median / recent range)**, **Top Engaged Market**, **Verdict + 1-line Evidence**, and **Access State** (e.g., free to inspect vs. already unlocked).
- Retain exact `creatorId` values in your working state (or local JSON file in CLI mode) so the user can approve selections by name or number without handling raw IDs.
