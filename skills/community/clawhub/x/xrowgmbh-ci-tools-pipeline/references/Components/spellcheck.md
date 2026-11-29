---
title: Spellcheck component
tags:
  - quality
hide_title: true
---

# Spellcheck component

The `spellcheck` component checks Markdown files with
[Vale](https://vale.sh). It reports suggestions in the job log and fails when
Vale finds an error-level spelling problem.

The job runs when the repository contains at least one Markdown file. Scheduled
pipelines skip the job. By default, findings are allowed to fail so teams can
introduce the component without blocking an existing pipeline.

## Usage

Add the common component before the spellcheck component in `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/spellcheck@stable
```

The job uses the `lint` stage by default. Set `stage` when the pipeline uses a
different stage name:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/spellcheck@stable
    inputs:
      stage: test
```

Use the `needs` input to make the spellcheck job wait for other jobs:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/spellcheck@stable
    inputs:
      needs:
        - job: generate-documentation
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td></td><td>lint</td><td>string</td></tr>
</table>
