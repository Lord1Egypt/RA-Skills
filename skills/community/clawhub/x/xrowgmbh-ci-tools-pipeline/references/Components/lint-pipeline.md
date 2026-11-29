---
title: Pipeline lint component
tags:
  - gitlab
  - quality
hide_title: true
---

# Pipeline lint component

The `lint-pipeline` component validates either the current project's compiled
GitLab CI configuration or a pipeline YAML file in the repository. It creates
a job named `lint:pipeline:<name>` and reports the CI Lint API response when the
configuration is invalid.

## Validate the current project configuration

Leave `template` empty to validate the configuration for the current commit.
This mode checks the expanded configuration without simulating job creation,
so it does not consume the project's active-job quota.

For merged-result and merge-train pipelines, GitLab rejects the detached
synthetic commit in static lint requests. The component first compares its
entire Git tree with the immutable MR source commit. Only identical trees may
use that reachable source commit for validation; no different or older source
configuration is substituted. Both commit trees must be present in the checkout.
If the trees differ, use `git rebase` against the MR target and run a new pipeline.
Missing source identity or checkout objects fail before any lint request.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-pipeline@stable
    inputs:
      name: project
```

The default rules require `GITLAB_TOKEN` and run the lint job only on protected
refs. Store the token as a masked, protected CI/CD variable with `read_api`
access to the project.

## Validate a pipeline file in merge requests

Set `template` to a project-relative YAML path to validate that file with a CI
Lint dry run. In merge request pipelines, the component evaluates the file in
the target branch context. Override `rules` when the check should also run for
merge requests.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-pipeline@stable
    inputs:
      name: deployment
      template: .gitlab/ci/deployment.yml
      rules:
        - if: '$GITLAB_TOKEN == null || $GITLAB_TOKEN == ""'
          when: never
        - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
        - if: '$CI_COMMIT_REF_PROTECTED == "true"'
```

The job fails before calling the API when the configured file does not exist.
The dry run requests the expanded configuration and compiled jobs, which also
catches invalid includes, inputs, rules, and job dependencies.

## Validate a generated pipeline

Use `needs` when another job produces the pipeline file as an artifact. The
lint job can run in any existing stage.

```yaml
generate:pipeline:
  stage: build
  script:
    - ./scripts/generate-pipeline > generated-pipeline.yml
  artifacts:
    paths:
      - generated-pipeline.yml

include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-pipeline@stable
    inputs:
      name: generated
      stage: test
      template: generated-pipeline.yml
      needs:
        - job: generate:pipeline
          artifacts: true
```

Each inclusion must use a unique `name`, because the value is part of the
generated job name.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>The name of the pipeline to lint</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$GITLAB_TOKEN == null || $GITLAB_TOKEN == \"\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_REF_PROTECTED == \"true\"","when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The name of the stage.</td><td>lint</td><td>string</td></tr>
<tr><td>template</td><td>The path to the pipeline template. Leave empty to validate the existing project configuration.</td><td></td><td>string</td></tr>
</table>
