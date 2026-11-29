---
title: Development Container Template component
tags:
  - devcontainer
  - oci
---
# devcontainer-template component

The Development Container Template component publishes a Template or Template collection to an OCI registry with the Development Container CLI.

Templates are packaged from a directory that contains `devcontainer-template.json` and either `.devcontainer.json` or `.devcontainer/devcontainer.json`, or from a collection `src` directory with one Template per subdirectory. The default registry target is the current project registry under `$CI_REGISTRY_PROJECT_PATH/devcontainers/templates`.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/devcontainer-template@stable
  inputs:
    path: src
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>Name for the pipeline job.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>namespace</td><td>OCI namespace for the Template collection.</td><td>$CI_REGISTRY_PROJECT_PATH/devcontainers/templates</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the Dev Container Template or src collection directory.</td><td>src</td><td>string</td></tr>
<tr><td>publish</td><td>Publish to the registry. Set to false to validate only.</td><td>true</td><td>boolean</td></tr>
<tr><td>registry</td><td>OCI registry host used for publishing Templates.</td><td>$CI_REGISTRY</td><td>string</td></tr>
<tr><td>rules</td><td>Rules for the publish job. Defaults to tag-only publishing.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job belongs to.</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
