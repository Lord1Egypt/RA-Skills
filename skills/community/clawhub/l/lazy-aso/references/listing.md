# Writing and shipping the listing

## The fields Apple indexes for search

| Field | Limit | What goes there |
|---|---|---|
| Name | 30 characters | The best door first, reading like a name: `Sky Map - Star Tracker`, not `Stellar: Sky Map`. |
| Subtitle | 30 characters | The next most important search, as a phrase a person would read. |
| Keyword field | 100 characters | Comma separated, no spaces after commas, no words already in the name or subtitle, no plurals of words already there, no brands. |

The description is not indexed for App Store search, but AI assistants read it and retell it when they recommend apps. Write it in plain sentences: what the app is, who it is for, what only it does. Up to 4,000 characters.

## Localizations are extra keyword space

- Each App Store localization has its own name, subtitle and keyword field.
- A storefront can index more than one localization. That makes a second localization extra room for searches in that country, not just a translation.
- Translate the name per country, in every language that country uses. A name taken in the US is often free in Germany or Brazil.
- Measured: new apps that rank in many countries at once tend to have the name translated per storefront, for example a video editor named `Video-Editor` in Germany.

## Before you change a live listing

1. Read the current listing first. With Lazy ASO: `current_listing`.
2. List what the change loses: searches the app ranks for now whose words leave the name, subtitle or keyword field. With Lazy ASO: `check_listing`, which returns lose / may_drop / cut / new per word.
3. Weigh the trade with the user. Never decide it alone. A rename can drop positions the app already holds.
4. Save the agreed version, then upload only after the user says yes. With Lazy ASO: `save_draft`, then `upload_draft` dry run, show before → after, then `apply=true` with the confirm code. Nothing is submitted for review; the user does that in App Store Connect.

## What doesn't move rank

Measured on new apps in the top 10 across 87 countries:

- **Screenshot count.** 3–4 screenshots: 12% in the top 3; 9 or more: 8%. Make screenshots to sell the install, not to rank.
- **Update frequency.** From under 2 weeks to 4+ months since the last update: 9.4–10.7% in the top 3, noise.
- **App age between 1 and 6 months.** Flat. Only the first month is lower.

## Screenshots and A/B tests

- The first two or three screenshots carry the install decision in search results. Lead with the job the searcher typed, not a logo.
- Test with Apple's Product Page Optimization, one variable at a time (icon, or first screenshot), and let it run until Apple shows a result. With Lazy ASO: `create_ab_test` makes a draft. `ab_test_action` submits or starts it, and only after the user says so.

## Rules

- No other companies' brands in any field (guideline 2.3.7).
- No claims the app can't back ("#1", "best") in the name or subtitle.
