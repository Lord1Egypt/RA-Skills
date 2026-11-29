---
title: Trigger pipeline component
hide_title: true
---

# Trigger pipeline component

This component triggers a downstream pipeline in a target project and waits until it finishes. The `project` input is required and accepts either a numeric project ID or a full project path. The token must be allowed to trigger pipelines and read pipeline status in the target project.

The wait timeout is derived from GitLab `CI_JOB_TIMEOUT` with a 60-second safety buffer.

When the downstream pipeline fails or times out, the job output includes the downstream pipeline URL and a color-coded list of downstream jobs with their current status and URL.

## Pipeline access token

The pipeline access token must have read and write permissions.

By default the component uses the `CI_JOB_TOKEN` token, but you can specify a custom token by setting the `CI_PIPELINE_TRIGGER_TOKEN` variable in the pipeline configuration.

## Usage

* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/trigger-pipeline@stable
  inputs:
    project: "xrow-public/test-projects/catalog-pipeline"
    inputs:
      - version: "$CI_COMMIT_SHA"
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>branch</td><td>The downstream branch or ref to trigger</td><td>main</td><td>string</td></tr>
<tr><td>inputs</td><td>Pipeline inputs to pass to the downstream pipeline. Each item can be a single-key map, a key/value map, or key=value text.</td><td>[]</td><td>array</td></tr>
<tr><td>name</td><td>The name of the job</td><td>pipeline</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>project</td><td>The project to trigger. Use either the numeric project ID or the full project path.</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The name of the stage</td><td>test</td><td>string</td></tr>
<tr><td>timeout</td><td>The maximum time to wait for the downstream pipeline to complete, in seconds. Defaults to the job's remaining timeout minus a safety buffer.</td><td>1h</td><td>string</td></tr>
<tr><td>token</td><td>The trigger token to use for triggering the downstream pipeline. Defaults to the CI_JOB_TOKEN.</td><td>CI_JOB_TOKEN</td><td>string</td></tr>
</table>
