![ARTEX RED TEAM](1798377470133.jpg)

<div align="center">

# ARTEX // RED TEAM

**AUTHORIZED SECURITY ASSESSMENT · AGENT ORCHESTRATION · EVIDENCE**

![OpenClaw](https://img.shields.io/badge/OpenClaw-SKILL-B91C1C?style=for-the-badge)
![ARTEX](https://img.shields.io/badge/ARTEX-v2.2-171717?style=for-the-badge)
![GitHub](https://img.shields.io/github/last-commit/levomm/artex-red-team?style=for-the-badge&color=B91C1C)

![Python](https://img.shields.io/badge/Python-3.9%2B-72212B?style=for-the-badge)

[SKILL](SKILL.md) · [REVIEW CHECKLIST](references/review.md) · [REPORT TEMPLATE](references/report.md)

</div>

---

## Mission

Independent OpenClaw skill for authorized red team assessments, controlled adversary simulation, threat modeling, evidence triage and ARTEX agent coordination.

![Capabilities](assets/capabilities.webp)

## Capabilities

| Module | Purpose |
| --- | --- |
| SCOPE | Authorization, asset inventory and exclusions |
| MODEL | Threat modeling and assessment objectives |
| VALIDATE | Controlled, non-destructive lab validation |
| ORCHESTRATE | Bounded worker tasks and resource budgets |
| REVIEW | Isolation, approvals and provider configuration |
| REPORT | Evidence, remediation and retest criteria |

![Arsenal Kit](assets/arsenal.webp)

## Offline Arsenal Kit checks

Use the bundled [Python CLI](scripts/artex_audit.py) for requested checks of a supplied local file. Requires Python 3.9+ with no external packages. Run from the skill folder.

```sh
python3 scripts/artex_audit.py selftest
python3 scripts/artex_audit.py secrets < report.txt
python3 scripts/artex_audit.py rules < rules.json
```

Pass one authorized UTF-8 file up to 2 MB via stdin. Never execute input or interpolate untrusted paths into commands. Use secrets for text and rules for a JSON array or an object containing a rules array. Skip active workflows. If local execution is unavailable, state that checks were not run.

Exit 0 means no alerts, 1 means review the JSON results, 2 means invalid input. Report only line numbers and categories or rule status and changed fields. Flag the 500-alert cap. Pattern checks can miss secrets or flag examples. Compare six named definitions including priorities, matching criteria, actions and timeouts. Extra rules and display messages are ignored. Matching configuration cannot prove enforcement.

The CLI adapts 11 secret patterns and six policy definitions from [ARTEX Arsenal Kit](https://github.com/JoasASantos/artex-arsenal-kit). MIT notice included in source.

## Arsenal Kit review

[Six-control worksheet and coverage limits](references/arsenal.md) · Read-only · No additional credentials

Supply redacted records or a dashboard screenshot. Try “Compare the approval log with the execution log and show which decisions lack evidence.” For costs, provide task counters, caps and provider rates.

The review checks six policy categories, correlates decisions with execution records, separates task usage from dashboard totals and tracks remediation. It never installs upstream tools or changes ARTEX settings. The worksheet lists excluded components.

![System architecture](assets/architecture.webp)

## System architecture

[![ARTEX operator, agents, approval decisions and offline reporting](assets/system-architecture.webp)](assets/system-architecture.webp)

ARTEX produces the records. The OpenClaw skill reviews files supplied by the operator. The local Python checks have no live connection to ARTEX.

<details>
<summary>View detailed architecture and data sources</summary>

```mermaid
flowchart TD
  subgraph platform["ARTEX · runtime"]
    direction TB
    P["Planner"] --> M["Main agent"]
    M --> W["Workers"]
    W --> G{"Approval gates"}
    G -->|Allowed| X["Tool execution"]
    G -->|Held or denied| A["Approval records"]
    X --> L["Execution and traffic logs"]
    W --> F["Exploration graph and findings"]
  end
  A --> E["Operator-selected evidence"]
  L --> E
  F --> E
  subgraph local["OpenClaw · read-only review"]
    direction TB
    E --> S["ARTEX Red Team skill"]
    T["Local text file"] --> C["Secret pattern check"]
    J["Rules JSON"] --> D["Six-rule comparison"]
    C -->|Line numbers and categories| S
    D -->|Configuration differences| S
    S --> R["Evidence and remediation report"]
  end
  R --> H["Human review and sign-off"]
  classDef accent fill:#40151b,stroke:#e05858,color:#fff
  classDef neutral fill:#1b1d23,stroke:#848995,color:#f4f4f5
  class P,M,W,X,A,L,F,E,T,J,H neutral
  class G,S,C,D,R accent
  style platform fill:#151419,stroke:#90333b,color:#ffffff
  style local fill:#151419,stroke:#90333b,color:#ffffff
```

</details>

## Workflow

```mermaid
flowchart TD
 A[Authorized scope] --> B[Asset inventory]
 B --> C[Threat model]
 C --> D{Approval and isolation}
 D -->|Verified| E[Controlled validation]
 D -->|Unverified| F[Stop and review]
 E --> G[Evidence correlation]
 G --> H[Remediation report]
```

![Evidence and reporting](assets/evidence.webp)

## Evidence and reporting

Use the [report template](references/report.md) to link observations to redacted evidence. Record severity and confidence separately. Assign a remediation owner and specify what would demonstrate closure.

| Input | Output |
| --- | --- |
| Local file | Line numbers and alert categories |
| Rules export | Missing, duplicate or changed controls |
| Approval and execution records | Decision timeline and unresolved conflicts |

## ClawHub import

Repository URL:

```text
https://github.com/levomm/artex-red-team
```

Select the root [SKILL.md](SKILL.md) in the GitHub import interface.

## Repository layout

- [SKILL.md](SKILL.md) — operating workflow
- [references/review.md](references/review.md) — deployment checklist
- [references/report.md](references/report.md) — assessment report
- [Offline audit CLI](scripts/artex_audit.py)
- [Social preview](assets/social-preview.jpg)

## Security

Authorized environments only. No private manual, credentials or customer evidence are distributed.

---

<div align="center"><b>ARTEX RED TEAM</b> · Independent community skill · <a href="https://github.com/levomm">levomm</a></div>

![OSX01 — We attack what they can reach.](assets/osx01.webp)
