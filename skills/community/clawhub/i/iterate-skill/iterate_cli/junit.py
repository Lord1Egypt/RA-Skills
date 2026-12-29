"""JUnit XML output for ``iterate report``.

``iterate report`` renders Markdown (for humans/PRs), JSON (for scripts),
SARIF (for GitHub Code scanning) and now JUnit XML (for CI test dashboards).
Most CI systems — GitLab CI, Jenkins, CircleCI, Buildkite and GitHub Actions
test reporters — already parse JUnit XML to show a test tab, annotate failed
tests and track results across runs, but iterate's project-health checks had
no way to appear there.

The mapping mirrors the report exactly, so dashboards and the CLI gate agree:

* every doctor finding becomes one ``<testcase>`` (``classname``
  ``iterate.doctor``, ``name`` = the check id),
* ``ok`` → passing testcase,
* ``warn`` → ``<failure type="warning">``,
* ``error`` → ``<error type="error">``.

Thus ``tests`` = all checks, ``failures`` = warnings and ``errors`` = errors —
the same three counts the Markdown summary prints. Exit codes are unchanged
(``--strict`` still makes warnings blocking), and text is stripped of control
characters that would make JUnit XML 1.0 unparseable.
"""

from __future__ import annotations

import re
from typing import Any
from xml.etree import ElementTree as ET

TOOL_NAME = "iterate"
SUITE_NAME = "iterate.doctor"

#: Characters that are illegal (or lone surrogates) in XML 1.0. Doctor output
#: comes from arbitrary project files, so a stray NUL or ANSI escape in a
#: finding must never turn the uploadable report into malformed XML.
_INVALID_XML_CHARS = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]"
)


def _clean(value: Any) -> str:
    """Coerce ``value`` to text safe for XML 1.0."""
    return _INVALID_XML_CHARS.sub("", str(value))


def build_junit(report: dict[str, Any]) -> ET.Element:
    """Build a ``<testsuites>`` element from a ``build_report`` payload."""
    doctor = report.get("doctor") or {}
    raw_findings = doctor.get("findings") or []
    findings = [f if isinstance(f, dict) else {} for f in raw_findings]
    summary = report.get("summary") or {}

    tests = len(findings)
    failures = sum(1 for f in findings if str(f.get("severity", "")) == "warn")
    errors = sum(1 for f in findings if str(f.get("severity", "")) == "error")

    root = ET.Element(
        "testsuites",
        {
            "name": TOOL_NAME,
            "tests": str(tests),
            "failures": str(failures),
            "errors": str(errors),
            "time": "0",
        },
    )
    suite_attrs = {
        "name": SUITE_NAME,
        "tests": str(tests),
        "failures": str(failures),
        "errors": str(errors),
        "skipped": "0",
        "time": "0",
    }
    generated = report.get("generated_at")
    if isinstance(generated, str) and generated:
        suite_attrs["timestamp"] = _clean(generated)
    suite = ET.SubElement(root, "testsuite", suite_attrs)

    properties = ET.SubElement(suite, "properties")
    for name, value in (
        ("iterate.project", report.get("project")),
        ("iterate.skill_version", report.get("skill_version")),
        ("iterate.health", summary.get("health")),
        ("iterate.strict", report.get("strict")),
        ("iterate.blocking", summary.get("blocking")),
    ):
        if value is None:
            continue
        if isinstance(value, bool):
            value = "true" if value else "false"
        ET.SubElement(
            properties,
            "property",
            {"name": name, "value": _clean(value)},
        )

    for index, finding in enumerate(findings, start=1):
        check = str(finding.get("check") or f"check-{index}")
        message = str(finding.get("message") or "").strip()
        detail = str(finding.get("detail") or "").strip()
        body = "\n".join(part for part in (message, detail) if part)
        if not body:
            body = "iterate diagnostic finding"
        case = ET.SubElement(
            suite,
            "testcase",
            {"classname": SUITE_NAME, "name": _clean(check), "time": "0"},
        )
        severity = str(finding.get("severity", ""))
        if severity == "error":
            node = ET.SubElement(
                case,
                "error",
                {"type": "error", "message": _clean(message or body)},
            )
            node.text = _clean(body)
        elif severity == "warn":
            node = ET.SubElement(
                case,
                "failure",
                {"type": "warning", "message": _clean(message or body)},
            )
            node.text = _clean(body)

    return root


def render_junit(report: dict[str, Any]) -> str:
    """Render the report as a pretty-printed JUnit XML document (trailing newline)."""
    root = build_junit(report)
    ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return body.decode("utf-8") + "\n"
