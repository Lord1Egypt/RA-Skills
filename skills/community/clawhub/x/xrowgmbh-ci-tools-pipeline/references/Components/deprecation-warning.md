---
title: Deprecation warning component
hide_title: true
---

# Deprecation warning component

Print a configurable warning when a component is deprecated and should no longer be used. The job exits with status `1` and is allowed to fail by default, so downstream projects see a visible warning without breaking existing pipelines.

Use it when a catalog component is renamed, replaced, or scheduled for removal.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/deprecation-warning@stable
    inputs:
      message: "This template is deprecated. Please use the optimized $CI_SERVER_FQDN/xrow-public/ci-tools/workflow template instead."
```

By default, the job runs on the default branch and prints the message with the `[error]: 🚨` prefix:

```text
[error]: 🚨 This template is deprecated. Please use the optimized gitlab.com/xrow-public/ci-tools/workflow template instead.
```

Override `prefix`, `rules`, or `stage` when a component needs a different rollout policy.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Allow the deprecation warning job to fail without failing the pipeline.</td><td>true</td><td>boolean</td></tr>
<tr><td>message</td><td>The deprecation message to print.</td><td></td><td>string</td></tr>
<tr><td>name</td><td>The name of the deprecation warning job.</td><td>warning</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>prefix</td><td>The prefix prepended to the deprecation message.</td><td>[error]: 🚨</td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when the deprecation warning job runs.</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"always"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage where the deprecation warning job runs.</td><td>.pre</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
