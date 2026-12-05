# Connect data

Connect one modality at a time. Do not ask for everything at once, and do not assume any modality. Build the menu from `GET /capabilities`, then connect ready-to-upload sources (biomarkers, genetics, behavioral) one at a time. Run a first useful analysis as soon as one source is available. Offer wearables last by opening [Connect a wearable](flow_wearable.md). Never onboard a modality the user left off. If the user arrives specifically to connect a wearable, honor that and still avoid asking for unrelated data first.

Check existing state before any upload or new analysis:

- `GET /onboarding/status` (or `get_onboarding_status` on MCP) for live status across modalities, phone sync, and DNA jobs
- `GET /sources`
- `GET /analyses`
- `GET /genetics/jobs` or `GET /genetics/jobs/:id` (or `get_genetics_job` on MCP) for any queued or capacity-waiting genetics interpretation
- `GET /analyses/:id/genetic-slice` (or `query_genetic_slice` on MCP) for gene or rsID lookups without downloading the full artifact

Reuse completed work when it is still fresh. A user whose data is already uploaded should never see a duplicate upload, a redundant WGS job, or an identical re-analysis. "I already uploaded this" means reuse the existing source IDs.

## Genetics

If `GET /sources` already shows a completed genetics source for this user, reuse it and skip the upload entirely. For any new VCF/VCF.GZ or large SNP-array export (including 23andMe or AncestryDNA `.txt`, `.tsv`, `.csv`, `.snp`, or `.raw`, optionally gzipped), do not base64 encode it, do not use `upload_health_data`, and do not send it to `/imports/file` (including multipart). Create a session with `POST /genetics/uploads` using `user_id`, `organization_id`, `filename`, and `byte_length`. PUT the original file to the returned private `upload.url` using its exact `method` and `headers`. Then call `POST /genetics/uploads/:source_id/complete`. The signed URL is time-limited, object-scoped, and bypasses Cloudflare and the API server. MCP agents use `start_genetics_upload`, the returned `upload.url`, and `complete_genetics_upload`. Keep the genetics `source.id`, wait for `upload_status: "complete"`, then call `POST /genetics/analyze` or `POST /genetics/ancestry`. For small text exports only, use `/imports/file` with category `genetics`. Genetics and biomarker source IDs are separate. Pass both in `source_ids` only for a multimodal analysis.

### What each genetics finding carries

A completed genetics analysis returns per-trait findings, each grouped under one of eleven health domains (`domain`): cardiovascular, metabolic, cognitive_mood, longevity_aging, nutrition_response, sleep_circadian, immunity_inflammation, physical_performance, sensory_traits, pharmacogenomics, and hereditary. Every finding surfaces its evidence: the `genes` analyzed, the `rsids` (variant IDs), the number of `risk_loci`, the trait `heritability_pct` (how much of the trait is inherited), a plain-language `consumer_value` describing what the result means and what to do, and primary-study `references`. Present these together, and lead with the domain grouping so the user sees their genome organized by what it affects. Heritability is context, not destiny: a 32% heritable trait is still mostly shaped by measured inputs, so pair any strong genetic tendency with the user's own biomarker or wearable value when one exists (see the `cross_modality` array from `POST /users/{id}/health-context`).

Read `calculation_state` before you describe a polygenic trait. `reference_relative` at 95% observed coverage or higher is a precise population percentile. Observed coverage counts genotypes read from the file. Sites filled from the reference are not coverage. A new score does not return `coverage_range`. If an older result still has that state, say the range is unvalidated and is not a personal rank, and let the current lab or wearable value lead. Do not read the low and high ends as the person's percentile. `raw_score_only` has a weighted sum and no population comparison. `insufficient_coverage` means too few genotypes were read to report a percentile. `not_applicable` on a single marker is the observed genotype, not a score. `research_only` names the published gene and trait association, the source citation when the model records one, and the marker coverage, including when coverage is below 95%. It is not a personal rank, percentile, or higher/lower label. Do not invent a percentile, a supplement, or a weight for a trait that has no published scoring file. Hereditary findings stay with ClinVar. When the file reports zygosity, one pathogenic allele in a recessive gene is carrier context, and a ClinVar label is not a diagnosis. A CPIC diplotype names the gene, the SNP-only allele pair, and the published phenotype when every core rsID was assayed. A clinician decides any medication change. The note is not a dose. Copy number is not inferred, and a missing rsID is not called as reference. A GRCh38 upload is lifted onto the GRCh37 positions in the scoring file. The model itself stays GRCh37. A microarray header is not treated as whole-genome reference coverage.

### Do not re-queue genetics work

Before calling `POST /genetics/analyze` or including a genetics source ID in `POST /analyses`, always check `GET /analyses` and `GET /genetics/jobs` first. If that source already has a completed genetics analysis or if a WGS job is queued, waiting for worker capacity, or running for it (`genetics.jobs.read` / `get_genetics_job`), do not submit it again. Biomarker and wearable analyses (`POST /biomarkers/analyze`, `POST /wearables/analyze`, `POST /analyses`, `GET /analyses/:id/action-plan`, and `GET /analyses/:id/recommendations`) automatically run in context of the user's latest completed genetics analysis and attach `genetics_context` without re-queuing WGS work. Use the existing genetics analysis results, or wait for the running job and re-read the analysis afterward. Submit a new genetics analysis only when the source has never been analyzed, or when the user explicitly requests a re-analysis with different parameters (for example `annotation_depth`).

The hosted capability registry reports full dbSNP as available only when the operator has enabled the provisioned GRCh37 worker reference. The default is the compact ClinVar-derived reference. To request the deeper, slower path, obtain explicit confirmation and send `annotation_depth: "full_dbsnp"` with a genetics source. If the worker is not provisioned, use `annotation_depth: "compact"` and explain that the broader reference is currently unavailable. The worker uses the shared encrypted NCBI GRCh37 reference and never downloads dbSNP in the request path.

For ancestry on a raw whole-genome file, wait until the annotated artifact exists, then follow [Ancestry](flow_ancestry.md).

## Biomarkers

`POST /imports/file` (category `biomarkers`) for CSV, JSON, text, or PDF/table export, plus an optional previous panel for trends. Keep the `source.id`. If `upload_health_data` returns `warnings`, say the warning and stop. A lab PDF that extracts no readings is not a successful upload. Read `lab_coverage` on the analysis. Say how many markers were measured, and mention unrecognized or unconfirmed units when those counts are above zero. A domain is scored only when its required markers were measured. Findings still appear when the domain is not scored. PDF and photo units stay unconfirmed until the user confirms them, and they do not move the healthspan score.

## Behavioral

`POST /imports/file` (category `behavioral`) for structured supplements, medications, nutrition, symptoms, goals, or protocol notes. JSON is preferred. CSV or plain text is also accepted. Keep the `source.id`.

## Wearables

Open [Connect a wearable](flow_wearable.md) for OAuth and Health Connect. For any wearable without a live connector, ask for a CSV/JSON export and upload it with `POST /imports/file` (category `wearables`).

## Missing modality

If the user wants a modality they cannot connect yet, do not dead-end. Run [Find providers](flow_providers.md) (`GET /providers?modality=...`) so they can order a kit, book a draw, or pick a device, then continue with whatever connected.

## Analyze only the connected data

Track exactly which modalities connected. Everything downstream runs on that set only. Pass just those source IDs to `POST /analyses`. A user who connects only a wearable gets a wearable-only analysis. Unconnected modalities render "Not connected" rather than being fabricated. Analyze each connected modality independently before combining signals, and prioritize measured biomarker and behavioral evidence over genetic predisposition when both exist. Present a plain-language plan with provenance, citations, and retest windows.
