---
title: Renovate lint component
tags:
  - renovate
  - lint
hide_title: true
---

# Renovate lint component

Validate your project's renovate configuration.

## Usage

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-renovate@stable
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>config</td><td>Path to the Renovate configuration file. E.g. renovate.json</td><td></td><td>string</td></tr>
<tr><td>flags</td><td>Extra flags to pass to renovate-config-validator such as --log-level=debug</td><td>--strict</td><td>string</td></tr>
<tr><td>name</td><td>Name for the lint job (prefixed by 'lint:')</td><td>renovate</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage to run the job in</td><td>lint</td><td>string</td></tr>
</table>
