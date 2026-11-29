---
title: Helm docs component
hide_title: true
---

# Helm docs component

## Usage

Generate Helm chart documentation with `helm-docs` when a chart has a `README.md.gotmpl` file.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/helm-docs@stable
  inputs:
    name: my-chart
    path: chart
```

The component creates `build:helm-docs:<name>` and publishes the generated chart `README.md` as an artifact. Use `needs` when documentation generation must wait for another job, for example Helm linting.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>The name of the Helm Chart.</td><td>helm</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Relative path to the Helm Chart.</td><td>chart</td><td>string</td></tr>
<tr><td>stage</td><td>The name of the stage.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
