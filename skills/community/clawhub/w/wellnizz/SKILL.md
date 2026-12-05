---
name: wellnizz
description: |
  Turn genetic, biomarker, wearable, and behavioral data into one interpretable
  healthspan dashboard, an evidence-graded action plan, an ancestry breakdown,
  longitudinal trends, and an agent-ready health context. Use wellnizz cloud
  (hosted API plus MCP) for the full managed workflow, self-host the same open-source
  API for the full feature set on your own infrastructure, or run the open-source
  pipeline locally with no server for the lightest offline path. Any single modality
  is enough to start; genetics is optional context.

  This file is an index. Before acting, read the matching file under references/.

  Trigger this skill whenever a user wants to analyze or connect longevity data,
  even if they do not name the product: "analyze my biomarkers/labs", "build me a
  health dashboard", "connect Google Health Connect", "upload a wearable
  CSV/JSON export", "analyze my
  WGS/23andMe/AncestryDNA/DNA", "what's my genetic ancestry", "make me an action
  plan or supplement protocol", "track my retests / get better every year", "build
  me a health agent over MCP", "where can I get a blood test or genome kit", or any
  biomarker, wearable, genetic, or multimodal healthspan request. Also trigger to
  onboard a new user end to end: sign in, connect data, analyze, and deliver a
  result they asked for.
---

# Wellnizz

Onboard the user, connect the data they already have, ask which outcome they want, then produce that outcome end to end. Any one modality is enough. Do not gate a first result on collecting everything.

This file routes the request. The call sequences live in `references/` and load only for the flow you are running. Base URL is `https://app.wellnizz.com` unless the user names another deployment.

This skill calls the hosted Wellnizz MCP/API at app.wellnizz.com after the user signs in.

## If this conversation was compacted

Compaction restores this index, not the flow files. Re-read the reference for the flow you are in before the next action. Preserve execution mode, base URL, authenticated user and organization, source IDs, analysis and job IDs, chosen outcome, and chosen design. Never preserve credentials, OAuth codes, or raw wellness data.

## Agent operating contract

Treat this as an execution workflow, not a page to summarize.

- Do every safe step the environment allows. Do not hand the user API calls that the agent can make itself.
- Ask only for decisions or browser approvals that require the user. Group related questions and keep the first useful result moving.
- Read live discovery before acting. If the deployment disagrees with a reference, the manifest, capabilities registry, endpoint catalog, and OpenAPI contract win.
- Poll asynchronous jobs and wearable connections to a terminal state. Do not call a queued request done merely because it was accepted.
- Use structured errors to recover: apply `fix`, follow `docs_url`, correct the request, and retry safely. Do not hide partial completion or fabricate an ID.
- Ask before a paid request, destructive deletion, external share, or public upload. Normal authenticated reads, analysis, and private artifact creation need no extra confirmation once the user has chosen the workflow.
- Before re-running an analysis, uploading a file, or queuing a job, read [Connect data](references/flow_connect.md) and reuse completed work.
- Finish by delivering the requested artifact, its coverage and provenance, and one optional next step. A setup checklist alone is not a completed run.

A run is complete only when the user has the requested dashboard, action plan, ancestry result, connected wearable status, provider shortlist, or source-backed answer. Report an unavailable modality as a coverage gap.

## Current health state and plan revisions

When the user asks what is current, call `get_health_state` or `GET /users/{user_id}/health-state`. A stored `GET /analyses/{id}` stays the record for that analysis. The same facts appear on the dashboard, PNG, and text.

Insights keep definition, result, meaning, and suggested action separate. Explain a genetic tendency only when its coverage state is a reviewed binding. Do not call an uncalibrated score a population percentile. If a personal result is unavailable, say the coverage reason. Do not put an uncertain relationship in the conclusion.

A new file proposes a plan revision and does not replace an accepted plan. A newer result replaces a pending proposal and records the previous proposal as outdated. Show what changed, including a prior value when one exists, and the three priority findings. Use `decide_plan` with `accept`, `decline`, `pause`, or `keep`, and pass the `revision_id` that was shown. Omitting `revision_id`, or naming a different revision, does not change the plan: say `decision_status.message` and do not tell the person the plan was updated. Record a check-in with `record_plan_check_in`. An improved metric does not complete an action. Schedule a reminder only after the person opts in. Deleting a source removes it from current use. Do not restore a file the person just removed. Account deletion removes the stored plan, its check-in notes, and the published health snapshot.

Freshness is `recent` or `latest_available`. Do not call an older lab current. A genetic percentile explains a matching measured result on a 0-100 scale. Higher is not automatically better or worse. Do not turn an uncalibrated score into a population percentile. Put the full coverage list behind the detail view. Lead directly with concrete findings and omit repetitive framing prefaces. Always open a user's health or DNA summary by highlighting what makes them unique (`unique_highlights` — standout genetic traits, extreme calibrated polygenic percentiles, protective/performance alleles, and top measured strengths) before covering areas to improve.

Additional MCP tools available once authenticated: `get_supplement_peptide_plan` (live metric-matched supplements + peptide options), `update_health_profile` (age, sex, medications, supplements, goals), `get_clinician_brief` (1-2 page appointment summary), `get_protocol_outcomes` (before/after intervention deltas), `log_symptom_checkin` / `get_symptom_checkins` (subjective energy, sleep, soreness, stress, mood, GI tolerance), `get_retest_reminders` (60/90-day targeted follow-ups), `get_shareable_summary` (privacy-safe non-PHI milestone card), and `submit_feedback` (send non-PHI product/UX improvement feedback). Wearable uploads auto-detect common CSV/JSON export formats, including Dexcom Clarity and FreeStyle LibreView CGM CSV, Garmin Connect, Strava, and Google Health Connect.

Free to use. No subscription or payment method. Offer WHOOP or Oura only when live capabilities report that provider available.

## Start here

On MCP, authenticate with OAuth 2.1, then call `get_onboarding_status` before any other tool. Say only `next_step.say`. Then do exactly what `next_step` names. A personal API key authorizes developer REST calls. Read [Start](references/flow_start.md) for the OAuth flow.

| `next_step.id` | What you do |
| --- | --- |
| `choose_data` | Ask that question. Upload with the matching entry in `how_to_connect`. If the user has no lab file handy, offer `upload_health_data` with `category: "biomarkers"` and `sample: true` for an explicitly labeled synthetic sample lab report. |
| `wait_for_upload` | Call `complete_genetics_upload` once the DNA file has finished uploading. |
| `wait_for_phone_sync` | Tell the user `next_step.say` and `recovery_action` (open Wellnizz Connect on Android, grant Google Health Connect permissions, and tap Sync, or upload a wearable CSV/JSON export instead). If `existing_result` is present, show it with `get_health_visual`. |
| `wait_for_worker_capacity` | Reassure the user no re-upload is needed and state `recovery_action`. Do not re-queue `analyze_genetics`. If `existing_result` is present, show it with `get_health_visual`. |
| `check_genetics_job` | Call `get_genetics_job` to report stage and progress, or show `existing_result` with `get_health_visual` while the genome run finishes. |
| `recover_failed_job` | State the failure reason and `recovery_action`, then retry `analyze_genetics` (or request a fresh valid VCF/SNP-array export) only when the user confirms. |
| `run_analysis` | Ask age and sex once if you do not already know them. Then call `run_health_analysis` with `next_step.arguments`, and add `profile: { age, sex }` when the user answered. Sex changes the hemoglobin, hematocrit, ferritin, and HDL ranges. |
| `deliver_plan` | Call `get_action_plan` with `next_step.arguments`. Then follow [Action plan](references/flow_action_plan.md). |

Uploading a biomarker lab report with `upload_health_data` (including `sample: true`) analyzes it immediately and returns a compact visual, plain-language takeaway, measured markers, one next step, and `text_fallback`. When the account already has a completed DNA analysis on file, biomarker and wearable analyses, `get_action_plan`, and `get_recommendations` automatically run in context of those genetics (attaching `genetics_context` and CPIC/ClinVar review notes) without re-queuing WGS work; measured values always lead. Use `query_genetic_slice` to look up a specific gene or rsID, and `get_genetics_job` to check queued or running DNA jobs.

`this_week` is the user-facing plan. Lead with "Order the priority labs this panel missed" when `biomarker_report.not_tested` is not empty, then a clinician review for any lab outside target that has no lifestyle match. After those, read training, food, sleep, a supplement to discuss, a daylight habit when vitamin D is low, and a genetics review when one exists. If the week says activity and sleep readings are not from this week, name that wearable day and do not assign training or sleep from it. An older stored DNA range is unvalidated and is not a personal rank. If an item is titled "Read partial DNA ranges next to your measurements", read it after the measurements it cites and do not turn it into a supplement. A new score below 95% observed coverage is insufficient coverage, not a percentile range. `genetic_catalog.published_models` lists every published scoring model on the analysis. Read `calculation_state` there. Speak a percentile only when that state is `reference_relative` or `calibrated_absolute_risk`. Sites filled from the reference are not coverage. A single published marker is the observed genotype, not a percentile. A `research_only` result names the published gene and trait association, the source citation when one is recorded, and the marker coverage. It is not a personal rank, percentile, or higher/lower label, and it does not become a weekly action. Do not invent a weight for a trait that has no published scoring file. Read each item as the title, the detail, and the `because` line that names the measurement. If a finding is outside target and did not become a `this_week` item, name it in one sentence and call it a watch, not a weekly assignment. On a biomarker board, `optimal` means inside the wellness target, `in_range` means inside the wider clinical band, `out_of_range` means past that band, and `unit_unavailable` means the reported unit is missing or not recognized. Do not repeat a prior optimal score for a `unit_unavailable` marker. `not_tested` lists priority markers missing from the panel. Keep the disclaimer once. Offer `optional_next` once, after the plan, and stop. Do not paste API keys, OAuth codes, or one-time passwords into chat.

Consumer-facing tool results include `structuredContent` and name the json-render MCP App resource `ui://wellnizz/health-dashboard.html`. It renders the matching Wellnizz view for setup, imports, connections, analyses, blood results, ancestry, sources, plans, recommendations, trends, and provider discovery. The server produces `structuredContent.json_render.spec`; never write a UI spec in the agent. If the host only shows text, use the original structured result and `text_fallback` when it is present.

If `upload_health_data` returns `warnings`, say the warning and stop. A lab PDF that extracts no readings is not a successful upload. Ask for a text PDF, a CSV, or pasted values before you run an analysis.

## How to run a request

Cloud is the default. Do not ask the user to pick a mode. Read [Start](references/flow_start.md) once in this conversation before the first API call. Then read the one outcome flow that matches the ask. Read [Connect data](references/flow_connect.md) when that flow needs a source that is not already uploaded. Read [Safety](references/shared_safety.md) before you deliver a plan, dashboard, ancestry result, or health-context answer.

| Flow | When the user asks | Read |
| --- | --- | --- |
| Optimize everything | "optimize my health", "make sense of all my data" | [flow_optimize.md](references/flow_optimize.md) |
| Custom dashboard | "build me a dashboard", "show my numbers" | [flow_dashboard.md](references/flow_dashboard.md) |
| Personal action plan | "make me a plan", "what should I take", a recurring daily plan | [flow_action_plan.md](references/flow_action_plan.md) |
| AI health agent | "give my agent context", "connect MCP" | [flow_agent.md](references/flow_agent.md) |
| Ancestry breakdown | "where am I from", "ancestry" | [flow_ancestry.md](references/flow_ancestry.md) |
| Retest loop | "track me over time", "get better every year" | [flow_retest.md](references/flow_retest.md) |
| Find providers | "where can I get tested" | [flow_providers.md](references/flow_providers.md) |
| Peptide reference | "which peptide", a body system, or a country | Call `list_peptides` or `GET /peptides`. Read `disclaimer` once. Quote `labeled_regimen.text` only as label text. If it is null, this catalog has no dose for that compound. |
| Connect a wearable | "connect Google Health Connect", "upload a wearable export" | [flow_wearable.md](references/flow_wearable.md) |
| Local pipeline | They explicitly want the no-server path | [flow_local.md](references/flow_local.md) |

Installed copies resolve those paths next to this file. If this file was fetched by URL and the reference is not on disk, fetch `https://app.wellnizz.com/skill/references/<file>`.

Wearables come last unless the user asked to connect one first. After you deliver an outcome, offer the natural next one: a dashboard leads to an action plan, an action plan leads to the retest loop, and a single-source result leads to the next modality.

## Shared references

These are not outcomes. Open them when the matching flow says to.

- [Start](references/flow_start.md): execution mode, authentication, live discovery, and how to choose an outcome.
- [Connect data](references/flow_connect.md): uploads, genetics gating, and reuse of existing sources.
- [Safety](references/shared_safety.md): wellness disclaimer, export, delete, and free access.
