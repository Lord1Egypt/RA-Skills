---
title: Generator component
hide_title: true
---

# Generator component

This component generates a file and commits it to the repository. It will create an automatic commit when the content of the file changes.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/generator@stable
    inputs:
      script: |-
        ci_log "[info] Generating content"
        echo "${CI_COMMIT_SHA}" > generated-sha.yaml
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>dependencies</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>message</td><td>Commit message to use when committing the generated file.</td><td>chore: Update generated content</td><td>string</td></tr>
<tr><td>name</td><td></td><td>$&#123;CI_PROJECT_NAME&#125;</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td></td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>script</td><td></td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>.pre</td><td>string</td></tr>
</table>
