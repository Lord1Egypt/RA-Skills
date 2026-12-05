# Severity Mapping

How each AWS alert source's severity maps to the normalized
`CRITICAL | HIGH | MEDIUM | LOW | INFORMATIONAL` scale.

## Table of contents

- [Security Hub ASFF](#security-hub-asff)
- [Inspector v2](#inspector-v2)
- [CloudWatch Alarms](#cloudwatch-alarms)

---

## Security Hub ASFF

Direct mapping from `Severity.Label`:

| ASFF Label      | Normalized       |
|-----------------|------------------|
| `CRITICAL`      | CRITICAL         |
| `HIGH`          | HIGH             |
| `MEDIUM`        | MEDIUM           |
| `LOW`           | LOW              |
| `INFORMATIONAL` | INFORMATIONAL    |

If `Label` is missing, the parser falls back to the numeric
`Severity.Normalized` score (0-100):

- 90-100: CRITICAL
- 70-89:  HIGH
- 40-69:  MEDIUM
- 1-39:   LOW
- 0:      INFORMATIONAL

---

## Inspector v2

Inspector v2 uses a direct label:

| Inspector severity | Normalized       |
|--------------------|------------------|
| `CRITICAL`         | CRITICAL         |
| `HIGH`             | HIGH             |
| `MEDIUM`           | MEDIUM           |
| `LOW`              | LOW              |
| `INFORMATIONAL`    | INFORMATIONAL    |
| `UNTRIAGED`        | INFORMATIONAL    |

`UNTRIAGED` maps to INFORMATIONAL because it represents a finding that
hasn't been scored yet — not a meaningful priority signal on its own.
If you want UNTRIAGED findings to trigger downstream handling, filter
for them explicitly before handing to this skill.

Inspector v2 findings also carry `inspectorScore` (CVSS-derived 0.0-10.0).
The parser extracts this as a separate `inspector_score` field in the
normalized output, useful for threshold-based routing (e.g. "alert on
anything ≥7.5" rather than relying on the categorical label).

---

## CloudWatch Alarms

CloudWatch alarms do not carry severity in the event payload. The parser
emits `INFORMATIONAL` as the default.

The parser does NOT infer severity from alarm names. Name-based
heuristics are unreliable — real-world alarm names contain tokens like
`AlarmHigh` and `AlarmLow` that denote autoscaling direction, not
severity.

To get explicit severity into the pipeline:

- *Tag the alarm with a `severity` tag* (CRITICAL / HIGH / MEDIUM / LOW /
  INFORMATIONAL). Caveat: this parser does NOT read AWS tags — tags are
  not present in the event payload and reading them requires an AWS API
  call. Tag-based enrichment must happen in a separate step (e.g. a
  Lambda that enriches the SNS message before it reaches your webhook).
- *Override downstream.* `incident-triage` applies its own
  classification logic on top of the normalized severity and can upgrade
  urgency based on context (environment, service tier, recent changes).

---

## Alarm routing

Names do not establish operational importance. All valid state changes are reported. Apply separately authorized routing policy after verification.
