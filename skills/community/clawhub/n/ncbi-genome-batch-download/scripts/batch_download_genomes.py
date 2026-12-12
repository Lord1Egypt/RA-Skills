#!/usr/bin/env python3
"""Batch download representative genomes from NCBI Datasets v2.

For each organism name, selects one assembly (prefer RefSeq reference/representative,
then complete genome, then latest) and downloads the genomic FASTA as "<name>.fna".
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

BASE = "https://api.ncbi.nlm.nih.gov/datasets/v2"
LEVEL_RANK = {"Complete Genome": 4, "Chromosome": 3, "Scaffold": 2, "Contig": 1}
REFSEQ_RANK = {"reference genome": 2, "representative genome": 1}


def log(msg: str) -> None:
    print(msg, flush=True)


def fetch_json(url: str, params: dict[str, Any] | None = None, timeout: int = 60, retries: int = 5) -> dict[str, Any]:
    for attempt in range(retries):
        r = requests.get(url, params=params, timeout=timeout)
        if r.status_code == 429:
            wait = min(30, 3 * (attempt + 1))
            log(f"  [rate-limited 429] sleeping {wait}s (attempt {attempt+1}/{retries})")
            time.sleep(wait)
            continue
        if r.status_code >= 500:
            wait = min(30, 2 * (attempt + 1))
            log(f"  [server {r.status_code}] sleeping {wait}s (attempt {attempt+1}/{retries})")
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"Failed after {retries} retries: {url}")


def pick_assembly(reports: list[dict[str, Any]], prefer: str = "reference") -> dict[str, Any] | None:
    if not reports:
        return None

    def score(rep: dict[str, Any]) -> tuple:
        acc = rep.get("accession", "")
        is_refseq = 1 if acc.startswith("GCF_") else 0
        refseq_cat = (rep.get("assembly_info", {}).get("refseq_category") or "").lower()
        ref_rank = REFSEQ_RANK.get(refseq_cat, 0)
        level = rep.get("assembly_info", {}).get("assembly_level") or ""
        level_rank = LEVEL_RANK.get(level, 0)
        # release_date can be YYYY-MM-DD or full ISO
        date_str = rep.get("assembly_info", {}).get("release_date") or ""
        # normalize to comparable string
        date_key = date_str[:10] if date_str else ""

        if prefer == "latest-complete":
            # prioritize complete+latest over reference label
            return (is_refseq, level_rank, date_key, ref_rank, acc)
        # default: reference
        return (is_refseq, ref_rank, level_rank, date_key, acc)

    return max(reports, key=score)


def extract_genomic_fna(zip_bytes: bytes) -> tuple[str, bytes]:
    z = zipfile.ZipFile(io.BytesIO(zip_bytes))
    members = [m for m in z.namelist() if m.endswith(".fna")]
    if not members:
        raise RuntimeError(f"No .fna found in zip. Members: {z.namelist()[:10]}")
    pick = None
    for m in members:
        ml = m.lower()
        if "genomic.fna" in ml and "rna" not in ml and "cds" not in ml and "protein" not in ml:
            pick = m
            break
    if not pick:
        # fallback: any genomic
        for m in members:
            if "genomic" in m.lower() and "rna" not in m.lower() and "cds" not in m.lower():
                pick = m
                break
    if not pick:
        pick = members[0]
    with z.open(pick) as f:
        return pick, f.read()


def safe_filename(name: str, style: str) -> str:
    # keep letters, numbers, space, underscore, dot, dash; drop others
    cleaned = "".join(ch for ch in name if ch.isalnum() or ch in " ._-").strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if style == "underscore":
        cleaned = cleaned.replace(" ", "_")
    if not cleaned:
        cleaned = "unnamed"
    return cleaned + ".fna"


def download_one(name: str, outdir: Path, prefer: str, name_style: str, accession_override: str | None, dry_run: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "query_name": name,
        "status": "pending",
        "accession": None,
        "ncbi_organism_name": None,
        "assembly_level": None,
        "refseq_category": None,
        "release_date": None,
        "output_file": None,
        "warnings": [],
    }

    try:
        if accession_override:
            acc = accession_override.strip()
            log(f"[{name}] using forced accession {acc}")
            report_url = f"{BASE}/genome/accession/{acc}/dataset_report"
            data = fetch_json(report_url, timeout=60)
            reports = data.get("reports", [])
            rep = reports[0] if reports else {"accession": acc}
        else:
            url = f"{BASE}/genome/taxon/{requests.utils.quote(name, safe='')}/dataset_report"
            data = fetch_json(url, params={"page_size": 200}, timeout=60)
            reports = data.get("reports", [])
            total = data.get("total_count")
            if not reports:
                result["status"] = "not_found"
                result["warnings"].append(f"No genome reports found for taxon name '{name}' (total_count={total}).")
                log(f"[{name}] NOT FOUND")
                return result
            rep = pick_assembly(reports, prefer=prefer)
            acc = rep.get("accession")
            if len(reports) > 1:
                result["warnings"].append(f"Selected 1 of {total or len(reports)} assemblies by '{prefer}' rule.")

        result["accession"] = acc
        result["ncbi_organism_name"] = rep.get("organism", {}).get("organism_name")
        result["assembly_level"] = rep.get("assembly_info", {}).get("assembly_level")
        result["refseq_category"] = rep.get("assembly_info", {}).get("refseq_category")
        result["release_date"] = rep.get("assembly_info", {}).get("release_date")

        out_name = safe_filename(name, name_style)
        out_path = outdir / out_name
        result["output_file"] = str(out_path)

        if dry_run:
            result["status"] = "dry_run"
            log(f"[{name}] -> {acc} ({result['refseq_category']}, {result['assembly_level']}) [dry-run]")
            return result

        if out_path.exists() and out_path.stat().st_size > 1000:
            result["status"] = "skipped_exists"
            log(f"[{name}] SKIP existing {out_path.name} ({out_path.stat().st_size} bytes)")
            return result

        dl_url = f"{BASE}/genome/accession/{acc}/download"
        log(f"[{name}] downloading {acc} ...")
        # download with retry
        zip_bytes = None
        for attempt in range(5):
            r = requests.get(dl_url, params={"include_annotation_type": "GENOME_FASTA"}, timeout=300)
            if r.status_code == 429:
                wait = min(30, 3 * (attempt + 1))
                log(f"  [rate-limited 429] sleeping {wait}s")
                time.sleep(wait)
                continue
            if r.status_code >= 500:
                wait = min(30, 2 * (attempt + 1))
                log(f"  [server {r.status_code}] sleeping {wait}s")
                time.sleep(wait)
                continue
            r.raise_for_status()
            zip_bytes = r.content
            break
        if zip_bytes is None:
            raise RuntimeError(f"Download failed for {acc}")

        member, content = extract_genomic_fna(zip_bytes)
        out_path.write_bytes(content)
        result["status"] = "downloaded"
        result["zip_member"] = member
        result["bytes"] = len(content)
        log(f"[{name}] saved {out_path.name} ({len(content)} bytes) from {member}")
        return result

    except Exception as e:
        result["status"] = "error"
        result["warnings"].append(str(e))
        log(f"[{name}] ERROR: {e}")
        return result


def read_names(args: argparse.Namespace) -> list[str]:
    names: list[str] = []
    if args.names_file:
        for line in Path(args.names_file).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            names.append(line)
    if args.names:
        names.extend(args.names)
    # de-dup while preserving order
    seen = set()
    out = []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Batch download genomes from NCBI Datasets by organism name.")
    p.add_argument("--names-file", help="Text file with one organism name per line.")
    p.add_argument("--names", nargs="*", help="Organism names (inline).")
    p.add_argument("--outdir", default="genomes", help="Output directory (default: ./genomes).")
    p.add_argument("--manifest", help="Manifest JSON path (default: <outdir>/manifest.json).")
    p.add_argument("--prefer", choices=["reference", "latest-complete"], default="reference",
                   help="Selection rule preset (default: reference).")
    p.add_argument("--accession", help="JSON file mapping organism name -> accession to force.")
    p.add_argument("--name-style", choices=["space", "underscore"], default="space",
                   help="Filename style (default: space).")
    p.add_argument("--dry-run", action="store_true", help="Resolve/select only, no download.")
    args = p.parse_args()

    names = read_names(args)
    if not names:
        p.error("Provide --names-file and/or --names")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    manifest_path = Path(args.manifest) if args.manifest else outdir / "manifest.json"

    acc_map: dict[str, str] = {}
    if args.accession:
        acc_map = json.loads(Path(args.accession).read_text(encoding="utf-8"))

    results = []
    for i, name in enumerate(names, 1):
        log(f"=== ({i}/{len(names)}) {name} ===")
        res = download_one(
            name=name,
            outdir=outdir,
            prefer=args.prefer,
            name_style=args.name_style,
            accession_override=acc_map.get(name),
            dry_run=args.dry_run,
        )
        results.append(res)
        time.sleep(0.4)  # be polite

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tool": "ncbi-genome-batch-download",
        "base_url": BASE,
        "prefer": args.prefer,
        "name_style": args.name_style,
        "outdir": str(outdir.resolve()),
        "total": len(results),
        "counts": {
            "downloaded": sum(1 for r in results if r["status"] == "downloaded"),
            "skipped_exists": sum(1 for r in results if r["status"] == "skipped_exists"),
            "not_found": sum(1 for r in results if r["status"] == "not_found"),
            "error": sum(1 for r in results if r["status"] == "error"),
            "dry_run": sum(1 for r in results if r["status"] == "dry_run"),
        },
        "items": results,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"\nManifest written: {manifest_path}")
    log(f"Summary: {manifest['counts']}")

    # non-zero if any hard failures
    if manifest["counts"]["error"] or manifest["counts"]["not_found"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
