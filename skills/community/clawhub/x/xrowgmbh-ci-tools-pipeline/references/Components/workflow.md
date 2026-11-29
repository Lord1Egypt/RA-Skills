---
title: Workflow component
tags:
  - workflow
hide_title: true
---

# Workflow component

This component manages pipeline execution. By default the component skips duplicate merge request pipelines, any pipeline with an explicit `skip` marker, and merge request pipelines whose titles are documentation/maintenance-only conventional commit titles such as `docs:`, `docs(scope):`, `chore:`, and `chore(scope):`.

## Usage

### Example to skip branches

This will skip pipelines executed in the branch `develop`.

* Create a new pipeline file

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/workflow@stable
  inputs:
    name: project
    pattern-branch-skip: '/^develop\$/'
```

Other examples of regex patterns to skip branches:

* `'/^(dev|main)$/'` - skip all branches named `dev` or `main`

## Enable CVE tracking in Trivy scans

Set `workflow-security-enabled: true` to create tracking issues and expiring
ignores for new CVE findings in Trivy scans. The default is `false`.
`workflow-security-ignore-expiration` defaults to `2d`; use a positive number
of days (`d`) or weeks (`w`). Set `CI_WORKFLOW_SECURITY_ENABLED` to `true` or
`false` to override the component setting for a pipeline. See the
[Trivy component](./trivy.md#track-new-cve-findings-with-temporary-ignores) for
token, label, branch, and scan behavior.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>pattern-branch-interruptible</td><td>Regex pattern to mark the pipeline as interruptible based on the branch name. Use https://github.com/google/re2/wiki/Syntax</td><td>/^(feat|fix|hotfix)\//</td><td>string</td></tr>
<tr><td>pattern-branch-skip</td><td>Regex pattern to skip the pipeline based on the branch name. Use https://github.com/google/re2/wiki/Syntax</td><td></td><td>string</td></tr>
<tr><td>pattern-commit-message-skip</td><td>Regex pattern to skip the pipeline based on the commit message.</td><td>/\[.*skip.*\]/</td><td>string</td></tr>
<tr><td>workflow-security-enabled</td><td>Enable tracked, expiring CVE ignores in Trivy branch scans.</td><td>false</td><td>boolean</td></tr>
<tr><td>workflow-security-ignore-expiration</td><td>Lifetime of generated CVE ignores, as days or weeks.</td><td>2d</td><td>string</td></tr>
</table>
