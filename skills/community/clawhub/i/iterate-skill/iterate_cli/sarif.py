"""SARIF 2.1.0 output for ``iterate report``.

``iterate report`` already renders Markdown (for humans/PRs) and JSON (for
scripts). Neither can be uploaded to GitHub's **Code scanning** UI, which is
where a team's existing security/quality findings live. This module turns the
same doctor findings into a SARIF 2.1.0 document so CI can do:

    iterate report --format sarif --out iterate.sarif
    # then uses: github/codeql-action/upload-sarif@v3 with sarif_file: iterate.sarif

Results mirror the report exactly: ``error`` → SARIF ``error``, ``warn`` →
``warning``; passing (``ok``) checks produce no result. Each finding points at
the same file the ``--annotate`` workflow commands already use, so the Code
scanning alert and the PR annotation agree on location.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from iterate_cli.annotate import _ITERATE_MD_CHECKS

SCHEMA_URI = "https://json.schemastore.org/sarif-2.1.0.json"
TOOL_URI = "https://github.com/jingzhao-l/iterate-skill"

_LEVELS = {"error": "error", "warn": "warning"}


def _location_uri(check: str) -> str:
    """Return the project-relative file a finding belongs to.

    Same mapping as the GitHub annotation output: ITERATE.md checks are about
    the generated document, everything else anchors on the config.
    """
    return "ITERATE.md" if check in _ITERATE_MD_CHECKS else "iterate.config.yaml"


def _fingerprint(finding: dict[str, Any]) -> str:
    """Stable per-finding hash used by Code scanning to track alerts.

    Built from the semantic content (check + message + detail), never from
    timestamps or project paths, so a re-run in a different checkout still
    matches the existing alert instead of opening a duplicate.
    """
    material = "\x1f".join(
        str(finding.get(key, "")) for key in ("check", "message", "detail")
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:32]


def build_sarif(report: dict[str, Any]) -> dict[str, Any]:
    """Build a SARIF 2.1.0 document from a ``build_report`` payload."""
    doctor = report.get("doctor") or {}
    findings = doctor.get("findings") or []
    version = str(report.get("skill_version") or "0")

    rules: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for finding in findings:
        scale = str(finding.get("severity", ""))
        level = _LEVELS.get(scale)
        if level is None:
            continue
        check = str(finding.get("check", ""))
        message = str(finding.get("message", "")).strip()
        detail = str(finding.get("detail", "")).strip()
        if detail:
            message = f"{message}\n{detail}" if message else detail
        if not message:
            message = "iterate diagnostic finding"

        rules.setdefault(
            check,
            {
                "id": check,
                "name": check,
                "shortDescription": {"text": check},
                "helpUri": TOOL_URI,
                "properties": {"tags": ["iterate", "project-health"]},
            },
        )
        results.append(
            {
                "ruleId": check,
                "level": level,
                "message": {"text": message},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": _location_uri(check)},
                            "region": {"startLine": 1},
                        }
                    }
                ],
                "partialFingerprints": {"iterate/v1": _fingerprint(finding)},
            }
        )

    summary = report.get("summary") or {}
    invocation: dict[str, Any] = {
        "executionSuccessful": not bool(summary.get("blocking")),
        "commandLine": "iterate report --format sarif",
    }
    return {
        "$schema": SCHEMA_URI,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "iterate",
                        "informationUri": TOOL_URI,
                        "version": version,
                        "rules": [rules[key] for key in sorted(rules)],
                    }
                },
                "invocations": [invocation],
                "results": results,
                "properties": {
                    "project": report.get("project"),
                    "generatedAt": report.get("generated_at"),
                    "health": summary.get("health"),
                },
            }
        ],
    }


def render_sarif(report: dict[str, Any]) -> str:
    """Render the report as a pretty-printed SARIF JSON document (trailing newline)."""
    return json.dumps(build_sarif(report), ensure_ascii=False, indent=2) + "\n"
