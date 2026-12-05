# Personal action plan

Guide: `https://docs.wellnizz.com/use-cases/action-protocol`.

**Pre-flight:** follow [Connect data](flow_connect.md). Reuse existing source IDs and analyses.

1. `POST /imports/file` (category `biomarkers`) for labs, and `POST /imports/file` (category `behavioral`) for the user's current supplements and medications.
2. `POST /analyses` (or `POST /biomarkers/analyze`) over both source IDs, with a `profile` (age, sex) when known.
3. `GET /analyses/{id}/action-plan`: lead with `this_week`. Say the missed priority labs first, then a clinician review for a lab outside target with no lifestyle match, then training, food, sleep, supplements to discuss, and a genetics review when present. Skip training and sleep when the week says the wearable file is older than 28 days, and name that day. If an item is titled "Read partial DNA ranges next to your measurements", read it after the measurements it cites. That item is a review of an older unvalidated range. It is not a personal rank. Do not read the range aloud as a percentile, and do not add a supplement from it. Each item has a `because` line naming the measurement. When `biomarker_report` is present, give the counts and the `out_of_range` markers with their feedback before the longer lists. The same response has interventions ranked core vs optimize, an evidence-graded (A to D) supplement discussion list, items the user already takes marked `already_taking`, and cited interaction cautions for logged medications. Always surface the `disclaimer` and `sources`.

On MCP, `get_action_plan` returns the same document. Lead with `this_week`. If `biomarker_report` is present, give the counts, then name the `out_of_range` markers and their feedback. Do not recite every optimal marker.

## Delivery

- **Speak in the design system's voice.** Read `action_plan.voice` from the chosen design system when one was selected. Every recommendation and summary should reflect that persona: Wellnizz's editorial dossier, Aperture's evidence-graded coach, or Meridian's performance athlete-direct voice.
- **Every recommendation cites its source.** Name the measurement, the value, and the date. Example shape: "Your hsCRP of 2.1 mg/L suggests..."
- **Cadence is concrete.** Use the design's cadence labels: Now, Today, This week, This month, Retest.
- **Missing data stays visible.** If a protocol requires a measurement the user has not provided, render it as a connect card with the modality it needs.
- **Safety boundary.** Read [Safety](shared_safety.md). Never diagnose. Never prescribe. Route concerning findings to a qualified clinician. Include the medical disclaimer in every deliverable.

Offer a daily or periodic refresh after the first delivery. Set it up only if the user opts in.
