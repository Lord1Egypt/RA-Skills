---
title: Tofu module component
hide_title: true
---

# Tofu module component

## Variables

| Name | Required | Default | Hints |
| --- | --- | --- | --- |
| CI_TOFU_RUNTIME | no | tofu | Can be set to use the Terraform CLI |

## Usage

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/workflow@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/trivy@stable
  inputs:
    path: .
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/tofu-module@stable
  inputs:
    name: my-module
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/semantic-release@stable
```

References:

- [GitLab OpenTofu module registry documentation](https://docs.gitlab.com/user/packages/terraform_module_registry/)

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>Name for the pipeline jobs.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>path</td><td>Path to the directory containing Container sources / context.</td><td>.</td><td>string</td></tr>
<tr><td>provider</td><td>The system or provider your OpenTofu module targets (ex. local, aws, google).</td><td>local</td><td>string</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG =~ $CI_PATTERN_SEMVER","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>release</td><td>string</td></tr>
<tr><td>version</td><td>Internal version of the nested component to use.</td><td>main</td><td>string</td></tr>
</table>
