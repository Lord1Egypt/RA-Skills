---
name: clinical-trial-research
description: Search and compare public ClinicalTrials.gov study records by condition, intervention, sponsor, location, status, and protocol fields. Use for registry research, not medical advice or a personal eligibility or participation recommendation.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# ClinicalTrials.gov research

Build a source-attributed comparison from the public ClinicalTrials.gov
registry through Crawlora's read-only API. Keep each record's NCT number, study
URL, retrieval time, and registry data timestamp with the findings.

## Find relevant records

1. Clarify the condition or intervention, location, sponsor, recruitment
   status, time period, and study features the user wants to compare. Do not
   infer a condition or treatment from a person's symptoms or circumstances.
2. Use `/clinicaltrials/suggest` when an exact condition, intervention, sponsor,
   or facility phrase would help. The `dictionary` values are `Condition`,
   `InterventionName`, `LeadSponsorName`, and `LocationFacility`. Use
   `/clinicaltrials/studies/search-areas` to see which fields a query area
   searches.
3. Search with `/clinicaltrials/studies`, using only the relevant query areas:
   `cond`, `intr`, `spons`, `lead`, `locn`, `titles`, `outc`, `id`, `patient`,
   or `term`. Add `overall_status`, location, date, age, or other filters only
   when they match the user's request. Check `/clinicaltrials/studies/enums`
   for accepted status and enum values instead of guessing them.
4. Start with a bounded page, normally 10 records. Preserve the returned
   `next_page_token` exactly and keep all other parameters unchanged when
   fetching another page. Stop when the requested comparison is covered; do
   not download the entire registry.
5. Use `/clinicaltrials/studies/facets` when the user asks for result counts,
   available filters, or the registry's matched synonyms. Facet counts are
   specific to that exact query and filter set. Do not treat a count as the
   number of eligible or currently available participants.
6. Fetch selected records with `/clinicaltrials/study` and their NCT numbers.
   Use `fields` to limit large records to the protocol, eligibility, location,
   or results sections needed for the comparison. If the response reports an
   NCT alias redirect, retain both the requested and current NCT numbers.

## Compare and report

- Compare the registry's stated study type, phase, status, sponsor, condition,
  interventions, outcomes, eligibility text, locations, and relevant dates.
  Mark missing fields as missing; do not fill gaps with assumptions.
- Keep `data_timestamp` (when ClinicalTrials.gov processed the data),
  `fetched_at`, `source_url`, and `terms_url` with the result. Display the data
  timestamp and link to the source study page for each record.
- Treat the record as sponsor-submitted registry information. A `RECRUITING`
  status does not confirm open slots, current availability, or that a person is
  eligible. Phase, enrollment, and posted results do not establish safety or
  effectiveness.
- Summarize posted results as the registry reports them. Do not recommend a
  treatment, rank trials for a person's medical situation, predict outcomes,
  assess individual eligibility, or advise whether someone should participate.
  Direct personal medical or participation questions to a clinician and the
  study contact listed on the official record.
- Follow ClinicalTrials.gov's attribution terms: name ClinicalTrials.gov as
  the data source, keep the processed-data date visible, and state any
  modifications. Do not use email addresses from registry records for
  marketing. This skill is for bounded, user-requested study research; it does
  not perform bulk extraction or create training datasets.

```sh
scripts/crawlora.sh /clinicaltrials/suggest input="glioblastoma" dictionary=Condition
scripts/crawlora.sh /clinicaltrials/studies cond="glioblastoma" overall_status=RECRUITING page_size=10 count_total=true
scripts/crawlora.sh /clinicaltrials/studies/facets cond="glioblastoma" overall_status=RECRUITING
scripts/crawlora.sh /clinicaltrials/study nct_id=NCT04368728 fields=NCTId,BriefTitle,EligibilityModule,LocationsModule
scripts/crawlora.sh /clinicaltrials/version
```
