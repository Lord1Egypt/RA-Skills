---
title: Pipeline generator component
hide_title: true
---

# Pipeline generator component

This component generates a GitLab pipeline file and executes it in your pipeline. It will create an automatic commit when the content of the file changes.

## Usage

* Create an empty pipeline file in your repository, for example `pipeline.generated.yml`:
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/pipeline-generator@stable
    inputs:
      file: pipeline.generated.yml
      script: |-
        ci_log "[info] Generating pipeline"
        mkdir -p $(dirname $PIPELINE_FILE) || true
        echo "" > $PIPELINE_FILE
        echo "somejob:" >> $PIPELINE_FILE
        echo "  stage: test" >> $PIPELINE_FILE
        echo "  script:" >> $PIPELINE_FILE
        echo "    - echo Hello, World!" >> $PIPELINE_FILE
  - local: pipeline.generated.yml
    rules:
      - exists:
          - pipeline.generated.yml
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>file</td><td></td><td>pipeline.generated.yml</td><td>string</td></tr>
<tr><td>name</td><td></td><td>pipeline</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>script</td><td></td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>.pre</td><td>string</td></tr>
</table>
