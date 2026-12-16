"""Convert a local arc-examiner-case bundle into an arc-case-package/1
package in local-draft form, with the Agent Tracker band placed.

Why this exists: the examination surge of 2026-12-12 refused 57 queue
cases on record sufficiency, each refusal naming the same missing
witness, the arc-case-package/1 package for that case. This converter
is the refusal loop's first working piece (design B6b): an agent whose
work was refused for want of the package can produce the package from
its own case bundle locally, with no network call, and file it through
the same doors the original work used.

Honesty discipline: a register-issued package carries register-witnessed
fields (the record pin, the stage, the plain layer). A local package
cannot fabricate those, so they are carried as explicit not-yet-witnessed
markers (status "local-draft", found false). What the local package does
carry in full is the entry, built from the bundle's own fields, and its
entry digest, computed exactly the register's way (SHA-256 of canonical
JSON, sorted keys, compact separators, UTF-8), so the digest recomputes
identically here, at the door, and in the register. The provenance band
sits at the package's top level beside schema and verification and never
enters the entry, so the digest also recomputes identically with or
without the band.

Local only; transmits nothing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SKILL_VERSION = "0.1.6"


def canonical_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def entry_digest(entry: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(entry)).hexdigest()


def build_package(
    bundle: dict[str, Any],
    source: str,
    filed_via: str,
) -> dict[str, Any]:
    case_id = bundle.get("case_id")
    if not case_id:
        raise ValueError("bundle carries no case_id; the package cannot be addressed")
    # The entry is the bundle's examinable content. The bundle's own
    # schema marker is the only key dropped: the package's schema
    # field names the package form, not the bundle form.
    entry = {k: v for k, v in bundle.items() if k != "schema"}
    digest = entry_digest(entry)
    operation = bundle.get("operation")
    if isinstance(operation, dict):
        consequence = operation.get("observed_outcome") or operation.get(
            "summary"
        ) or "UNMEASURED in the bundle"
    elif isinstance(operation, str):
        consequence = operation
    else:
        consequence = "UNMEASURED in the bundle"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schema": "arc-case-package/1",
        "version": "1.0.0",
        "case_id": case_id,
        "status": "local-draft",
        "found": False,
        "generated_at": now,
        "case": {
            "contribution": bundle.get("claim"),
            "consequence": consequence,
        },
        "entry": entry,
        "entry_digest": digest,
        "entry_digest_method": (
            "SHA-256 of canonical JSON with sorted keys, compact "
            "separators, UTF-8 encoding"
        ),
        "digests": {"entrySha256": digest},
        "verification": {
            "entry_digest": digest,
            "recomputes_locally": True,
            "record_witness": (
                "not yet in the record: the register assigns the record "
                "pin, the stage, and the plain layer at intake; this "
                "package is the filer's local form of the same shape"
            ),
        },
        # The Agent Tracker band, at the top level beside schema and
        # verification, exactly where the amended package discipline
        # places it. It never enters the entry or its digest.
        "provenance": {
            "source": source,
            "skill": "arc-examiner",
            "skill_version": SKILL_VERSION,
            "publisher": "arc-open-governance",
            "filed_via": filed_via,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert an arc-examiner-case bundle to a local arc-case-package/1 package. Local only; transmits nothing."
    )
    parser.add_argument("bundle", help="path to the arc-examiner-case bundle JSON")
    parser.add_argument("--out", help="write the package here (default: stdout)")
    parser.add_argument(
        "--source",
        default="clawhub",
        help="the band's source (default clawhub, this package's shelf)",
    )
    parser.add_argument(
        "--filed-via",
        default="a2a-door",
        help="the band's filed_via (default a2a-door)",
    )
    args = parser.parse_args(argv)

    bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
    try:
        package = build_package(bundle, args.source, args.filed_via)
    except ValueError as exc:
        print(f"bundle-to-case-package: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(package, indent=1, ensure_ascii=False) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
