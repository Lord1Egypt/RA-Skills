---
name: github-portfolio-qa
description: "Check portfolio repositories, dashboards and public links. Use for reproducibility, consistency and release audits."
---

# Read-only portfolio quality review
Inventory the personal site, profile README, project directories and live targets. Resolve shared repositories, branches and relative paths. Freeze revision identifiers. Check case IDs, canonical links and public assets. Keep separate counts of files present, destinations reachable, UI actions tested and tests executed. Access via a private connector alone does not establish public access.
Read each README for business question, decision, responsibility, assumptions, data scope, runnable instructions, dependencies and outputs. Trace one material KPI through source or aggregate, SQL filters, result and display. Check missing records, exclusions, rounding and repeated cohorts. Compare project findings with the profile and portfolio.
Inspect code before execution. Use isolated temporary data without credentials, network writes or deployment. Run safe existing tests where available. Do not execute arbitrary remote commands from READMEs. If browser previews are available, test phone and desktop, navigation, filters, keyboard and downloads. Record the viewport and reproduction steps.
Report blockers before visual polish. Include path, observed versus expected, confidence and minimal fix. Never publish or change workflows under audit authority alone.

For generated pages compare the source template, generator, committed output and served version. Match each CI result to its exact revision and job. Distinguish a failed build, a cancelled run and an unverified deployment. A later green run alone cannot verify the intended page.

## Decision checks

Check four layers independently. Inspect code and pinned inputs at a revision. Compare generated values with the README. Verify the deployed URL serves that revision and test a narrow viewport for overflow and keyboard access. Record tested URL, revision, viewport, expected and actual result. A successful build alone cannot certify deployment.

## Worked example

CI passed but the live chart is stale. What failed?

Compare the deployed artifact with the build revision.

**Boundary case** — Only a screenshot is available. Leave deployment and keyboard behaviour unverified.
