---
title: ORAS push component
hide_title: true
---

# ORAS push component

## Usage

The component publishes the ORAS artifact with the commit SHA tag and the same release tags as the container build helpers:

- `$CI_CONTAINER_RELEASE_TAG`
- `latest` for Git tags whose commit is contained in the default branch
- the normalized branch name for default-branch and stable semver branch pipelines

- Create a new project
- Create a `Containerfile`.

```yaml
FROM alpine
```

- Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_HOST/xrow-public/ci-tools/common@main
- component: $CI_SERVER_HOST/xrow-public/ci-tools/oras-push@main
  inputs:
    name: myapplication
    path: .
```

## Registry authentication

For private job images and OCI client credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>dependencies</td><td>The dependencies that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>name</td><td>Name for the pipeline jobs and the container.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the directory containing Container sources / context.</td><td>.</td><td>string</td></tr>
<tr><td>registry</td><td>Registry to store container image releases in</td><td>$CI_REGISTRY</td><td>string</td></tr>
<tr><td>repository-path</td><td>Repository to store container image releases in</td><td>$CI_REGISTRY_PROJECT_PATH</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
