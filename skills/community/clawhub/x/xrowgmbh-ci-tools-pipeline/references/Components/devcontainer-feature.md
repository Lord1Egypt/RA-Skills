---
title: Development Container Feature component
tags:
  - devcontainer
  - oci
---
# devcontainer-feature component

The Development Container Feature component publishes a Feature or Feature collection to an OCI registry with the Development Container CLI.

Features are packaged from a directory that contains `devcontainer-feature.json` and `install.sh`, or from a collection `src` directory with one Feature per subdirectory. The default registry target is the current project registry under `$CI_REGISTRY_PROJECT_PATH/devcontainers/features`.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/devcontainer-feature@stable
  inputs:
    path: src
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>Name for the pipeline job.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>namespace</td><td>OCI namespace for the Feature collection.</td><td>$CI_REGISTRY_PROJECT_PATH/devcontainers/features</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the Dev Container Feature or src collection directory.</td><td>src</td><td>string</td></tr>
<tr><td>publish</td><td>Publish to the registry. Set to false to validate and package only.</td><td>true</td><td>boolean</td></tr>
<tr><td>registry</td><td>OCI registry host used for publishing Features.</td><td>$CI_REGISTRY</td><td>string</td></tr>
<tr><td>rules</td><td>Rules for the publish job. Defaults to tag-only publishing.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job belongs to.</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
