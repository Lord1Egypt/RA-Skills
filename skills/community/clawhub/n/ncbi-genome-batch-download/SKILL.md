---
name: ncbi-genome-batch-download
description: Batch-download bacterial/organism genomes from NCBI Datasets (v2) by taxon name list and save as "<Organism>.fna". Use when a user gives species names and wants representative genome FASTA files downloaded in bulk, with stable selection rules (prefer RefSeq GCF reference/representative, then complete assembly), rate-limit retry, and a manifest of chosen accessions. Trigger for requests like "批量下载基因组", "download genomes from NCBI datasets for these species", or "按菌名命名fna".
---

# NCBI Genome Batch Download

Download one representative genome FASTA per organism name from NCBI Datasets and save it as `<organism name>.fna`.

## What it does
- Resolves each input organism name via NCBI Datasets v2 `genome/taxon/<name>/dataset_report`.
- Picks one assembly per name using deterministic rules (see below).
- Downloads genome FASTA zip (`include_annotation_type=GENOME_FASTA`) and extracts the genomic `.fna`.
- Writes `<outdir>/<Organism name>.fna` (spaces preserved by default).
- Emits a JSON/TSV manifest recording the chosen accession, assembly level, refseq category, and any warnings.

## Default selection rules (in order)
1. Prefer `GCF_` (RefSeq) over `GCA_` (GenBank).
2. Prefer `refseq_category` = `reference genome`, then `representative genome`.
3. Prefer assembly level: `Complete Genome` > `Chromosome` > `Scaffold` > `Contig`.
4. Prefer latest `release_date`.
5. Tie-break: accession string descending.

These rules give a stable, defensible "representative genome" for most species. If the user specifies a different rule (e.g. "latest complete genome" or explicit accessions), follow the user.

## Usage

### 1) Prepare a names file (one organism per line)
```text
Sphingobacterium multivorum
Sphingobacterium detergens
Chryseobacterium arachidis
```

### 2) Run the batch downloader
```bash
python scripts/batch_download_genomes.py --names-file names.txt --outdir genomes
```

Or pass names inline:
```bash
python scripts/batch_download_genomes.py --outdir genomes --names "Aeromonas hydrophila" "Aeromonas dhakensis"
```

Useful options:
- `--outdir DIR` output directory (created if missing). Default: `./genomes`
- `--manifest manifest.json` write selection manifest (default: `<outdir>/manifest.json`)
- `--prefer {reference,latest-complete}` selection preset (default: `reference`)
- `--accession MAP.json` optional JSON map `{"Organism name": "GCF_..."}` to force specific accessions
- `--name-style {space,underscore}` filename style (default: `space`, e.g. `Aeromonas hydrophila.fna`)
- `--dry-run` resolve + select only, do not download

## Handling common issues
- **HTTP 429 / rate limit**: the script retries with backoff automatically.
- **Name not found (e.g. GTDB-style `Aeromonas veronii_A`)**: report clearly in manifest; use `--accession` to force a known accession, or confirm the intended NCBI taxon with the user.
- **Multiple assemblies**: selection is automatic per rules; manifest records what was picked so it’s auditable.
- **Synonyms/renamed taxa (e.g. Phaeospirillum molischianum -> Magnetospirillum molischianum DSM 120 on NCBI)**: download proceeds but manifest records the NCBI organism name.

## Output
- FASTA files: `<outdir>/<Organism name>.fna`
- Manifest: `<outdir>/manifest.json` with per-item status, chosen accession, assembly metadata, download path, and warnings.

## Notes
- Uses only public NCBI Datasets v2 REST endpoints (no API key required, but be polite / rate-limited).
- Requires Python 3 with `requests` installed.
- Script is at `scripts/batch_download_genomes.py`.
