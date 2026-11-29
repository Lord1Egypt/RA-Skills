---
title: Changelog generator component
tags:
  - release
hide_title: true
---

# Changelog generator component

Generate a Markdown changelog from the repository's complete Git history with
[`git-cliff`](https://git-cliff.org/) and commit the result when its content
changes. The generated file is also retained as a pipeline artifact for one
week.

The component uses the repository's `cliff.toml` configuration when present and
otherwise uses the `git-cliff` defaults. Its output path defaults to
`docs/CHANGELOG.md`; the parent directory must already exist.

Because the job can push an automatic commit back to the source branch, provide
either `GITLAB_TOKEN` or `GIT_SSH_KEY` with write access. The generated commit is
pushed with `ci.skip`, so it does not start another pipeline.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/changelog-generator@stable
```

Choose another output file or pipeline stage with component inputs:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/changelog-generator@stable
    inputs:
      stage: build
      file: CHANGELOG.md
```

By default, the job runs in merge request and branch pipelines and does not run
in scheduled pipelines. Override `rules` when the changelog should be generated
in a different pipeline context, and use `needs` when it depends on another job.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>file</td><td>The Markdown file to generate and commit.</td><td>docs/CHANGELOG.md</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules that control when the changelog job runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job belongs to.</td><td>build</td><td>string</td></tr>
</table>
