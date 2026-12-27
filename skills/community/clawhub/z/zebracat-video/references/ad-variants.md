# Several ad versions from a product page

The user pastes a product page and wants ads to A/B test. Zebracat reads the page (about a minute),
then starts one normal video plan per variant, each with its own hook: problem and solution, demo,
testimonial-style, offer, scroll-stopping hook. Only facts the page states are used: no invented
claims, prices or reviews.

| Step | MCP | REST (`/api/v1/public`) |
|------|-----|-------------------------|
| Start | `plan_ad_variants(url, variants=3)` | `POST /videos/from-link {"url", "variants"}` → `202 {job_id}` |
| Wait for the plans | `get_ad_variants(job_id)` until each variant has a `task_id` | `GET /videos/from-link/{job_id}` (every `poll_after_s`) |
| Each variant | a normal video: `get_video(task_id)`, `get_plan`, `quote_video`, `edit_plan`, `generate_video` | the `/videos/{task_id}` calls |

- `variants`: 1–5 (a free plan makes one). `brand_id` (zebracat-brand) puts the brand kit on every variant.
- Planning is free. Each Generate costs its own price: show every variant's brief and quote, and ask
  which ones to make. Never generate all of them on one yes unless the user said so.
- CLI: `zebracat video from-link`. Without it, use REST with an API key.
