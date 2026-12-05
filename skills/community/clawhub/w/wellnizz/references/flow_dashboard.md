# Custom dashboard

Guide: `https://docs.wellnizz.com/use-cases/custom-dashboard`.

First value: a custom dashboard from the smallest useful source.

## Design handoff

Every dashboard outcome includes a design system. After the user picks a design:

1. `GET /design/systems/{id}/implementation` (or MCP `get_design_implementation`)
2. Read the `download.url` field. This is a full compressed handoff ZIP containing every component source file, design token, template, UI-kit starting point, manifest, and asset.
3. Download and extract the ZIP to a working directory.
4. Use the extracted files as context for building the dashboard. Components, tokens, templates, styles, and API bindings are all included.

The wellnizz, Aperture, and Meridian systems all expose this endpoint. For Meridian and wellnizz, the response also includes a `template` section with a ready-to-render dashboard entrypoint.

## Dashboard implementation theme

When building a dashboard for the user, follow this structure:

1. **Render the full template first.** Start from the design system's dashboard template entrypoint. Write the scaffold, HTML structure, and styling from the design handoff exactly as specified. Never skip sections.
2. **Use the canonical dashboard document.** Query `GET /analyses/{analysis_id}/dashboard-document` first. It composes the dashboard spec, complete analysis and genetic catalog, action plan, and measured-first health context into the exact versioned document consumed by hosted templates. Use the component endpoints only for a deliberately custom client. Populate every metric, card, chip, and row only with supplied values.
3. **Placeholder missing data. Never fabricate.** For any section where the user lacks data, render an empty-state card with the design system's empty-state pattern. Include a clear call-to-action: "Connect Google Health Connect", "Upload a wearable export", "Upload blood work", "Add a DNA file". Never invent plausible-looking scores or fabricate metrics. Every number must trace to a measurement the user has actually provided.
4. **Section independence.** Each section (GLI ring, modality coverage, superpower cards, biomarker rows, trait cards, findings cells, action plan, protocols, ancestry) must stand on its own with the data available. A section with partial data should still render what it has.
5. **Five required dashboard tabs.** Every design (Wellnizz, Aperture, and Meridian) must render the complete structure: **Overview**, **Action Plan**, **Genetics**, **Biomarkers**, and **Wearables**. Do not ship a genetics-only, wearable-only, or action-plan-only dashboard. Each tab remains visible with a dedicated add-data CTA when that modality is absent.
6. **Multimodal action plan.** Each action-plan group must name the direct measurements, source modality, date, and relevant inherited context that motivated it. Put measured biomarker and wearable values before genetics. Use `action-plan.sources`, `action-plan.provenance`, and `health-context.cross_modality`.
7. **Voice consistency.** Every dashboard speaks in the design system's voice: evidence-first, empathetic, editorial. Numbers-first, narrative-second. Sentence case. No exclamation marks. No emoji. Risk is communicated through color-coded status pills.
8. **Neutral header, footer attribution.** Keep product branding out of the dashboard header. Lead with the user's longevity, health, performance, and optimization context. Put Wellnizz attribution and the wellness disclaimer in the footer only.

## Call sequence

**Pre-flight:** follow [Connect data](flow_connect.md). If the user says they already uploaded this, reuse existing source IDs. If a recent analysis already covers the needed modalities, use it directly and skip to step 3. When including a genetics source in a multimodal `POST /analyses`, check first whether that source already has a completed genetics analysis or a running WGS job. If it does, use the existing analysis or wait for the running job. Never include a raw VCF source in `POST /analyses` if `POST /genetics/analyze` was already called separately for it. The multimodal analysis will re-queue the WGS worker.

1. `POST /imports/file` (or the genetics upload flow) for the first ready source, only if that source is not already present.
2. `POST /analyses` with that source's IDs and an optional `profile`, only if no existing analysis covers the needed modalities.
3. `GET /analyses/{analysis_id}/dashboard-document` for the canonical render-ready document. It includes cards, coverage, full cited genetics, action-plan provenance, and measured-first cross-modality context. Use `GET /dashboard-specs/{analysis_id}` only when building a deliberately lower-level custom client.
4. `GET /analyses/{id}/recommendations` for tiered core, optimize, and maintain items.
5. `GET /design/systems` then `GET /design/systems/{design_id}`: show the user every design the deployment returns (name, one-line vibe, `best_for`), highlight up to two that fit their goal, and let them pick. The catalog grows over time. Always offer from the live list.
6. **Download the full design handoff.** After the user picks a design, call `GET /design/systems/{design_id}/implementation` (or MCP `get_design_implementation`). Read the `download.url` field and download the ZIP file. Extract it. It contains the complete component source, design tokens, templates, UI-kit starting points, manifest, and binary assets. Use these files as context for building the dashboard. Write them unchanged and wire only the data layer to live API responses. This is the default path for every design system. For Meridian, the response also includes a `production_dashboard` object with pinned dashboard files for direct use.
7. `POST /dashboard-links` with the analysis and chosen design to create a private, persistent (no expiry, revocable), unguessable link. Open the `dashboard_url` in the user's default browser immediately (`open <url>` on macOS, `xdg-open <url>` on Linux, `start "" <url>` on Windows). Do not just print the URL. The user should see their dashboard without copying and pasting.

## Private dashboard links

In cloud mode, create the dashboard link after the user chooses a design. Over MCP call `create_private_dashboard_link`. Over HTTP:

```http
POST /dashboard-links
{"analysis_id":"<analysis id>","design_id":"<design id>"}
```

The link is persistent by default (no expiry, revocable with `DELETE /dashboard-links/{id}`). Pass `expires_in_days` (1 to 90) only if the user wants a link that closes on its own.

Give the returned `dashboard_url` to the user and open it in their default browser immediately. The URL is a private-by-possession dashboard, is not indexed, and stays active until revoked. Do not paste it into public tools or logs. Explain that it stays private until the user shares it, and ask before sending it to any person or external service. The link is bound to the same user, modality, and connected-source scope. Queued completion and later matching re-analyses appear at the same URL. If a deployment does not advertise `POST /dashboard-links`, say so plainly, return the render-ready dashboard spec, and offer a local private preview. Never invent a link or upload wellness data to a public host.

Read [Safety](shared_safety.md) before you deliver the dashboard.
