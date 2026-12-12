# ncbi-genome-batch-download

A small, reusable skill/script to **batch download representative genomes from NCBI Datasets** for a list of organism names, and save each as:

```text
<Organism name>.fna
```

Built around the NCBI Datasets v2 REST API. Useful when you have a species list and want one defensible representative genome per name, with an auditable manifest.

## Features

- Input: a text file of organism names (one per line) or inline `--names`
- Deterministic assembly selection (default `reference` preset):
  1. Prefer RefSeq (`GCF_`) over GenBank (`GCA_`)
  2. Prefer `reference genome`, then `representative genome`
  3. Prefer assembly level: Complete Genome > Chromosome > Scaffold > Contig
  4. Prefer latest release date
- Downloads genomic FASTA via NCBI Datasets (`/genome/accession/<acc>/download`)
- Handles NCBI 429 rate limits with retry/backoff
- Writes a `manifest.json` recording what was picked (accession, level, refseq category, status, warnings)
- Supports `--dry-run` (resolve only) and `--accession` overrides for tricky names

## Install

```bash
pip install requests
```

## Usage

```bash
# from a name list
python scripts/batch_download_genomes.py --names-file names.txt --outdir genomes

# inline names
python scripts/batch_download_genomes.py --outdir genomes --names "Aeromonas hydrophila" "Aeromonas dhakensis"

# dry-run (see what would be selected, no download)
python scripts/batch_download_genomes.py --names-file names.txt --outdir genomes --dry-run

# force a specific accession for a name (e.g. GTDB-style name not in NCBI taxonomy)
python scripts/batch_download_genomes.py --names-file names.txt --outdir genomes --accession overrides.json
```

`overrides.json` example:
```json
{
  "Aeromonas veronii_A": "GCF_000820225.1"
}
```

## Output

```text
genomes/
  Aeromonas hydrophila.fna
  Aeromonas dhakensis.fna
  ...
  manifest.json
```

## Skill usage

This repo is also structured as an Agent Skill (`SKILL.md` + `scripts/`). Copy the folder into your skills directory to let an agent trigger it for batch genome download requests.

## Notes / caveats

- NCBI may contain many assemblies per species; the manifest records the exact one selected.
- Some names (e.g. GTDB labels like `Aeromonas veronii_A`) do not exist as NCBI taxon names — use `--accession` to map them explicitly.
- Taxon synonyms may resolve to a differently named NCBI organism record; the manifest keeps both the query name and the NCBI organism name.
- Be polite to NCBI services; the script includes small delays and retry/backoff.

## License

MIT (add a LICENSE file if you publish). Source data is subject to NCBI terms.
