---
title: pre-commit Component
tags:
  - quality
hide_title: true
---

# pre-commit Component

Run the same pre-commit hooks locally and in your GitLab pipeline. The component checks all tracked files by default and prints a diff when a hook changes a file.

## Run hooks in a pipeline

1. [Install pre-commit locally](https://pre-commit.com/#install) and add a [`.pre-commit-config.yaml`](https://pre-commit.com/#quick-start) at the repository root.
2. Add the component to `.gitlab-ci.yml`:

   ```yaml
   include:
     - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
     - component: $CI_SERVER_FQDN/xrow-public/ci-tools/pre-commit@stable
   ```

3. Check the hooks locally before pushing:

   ```bash
   pre-commit run --all-files --show-diff-on-failure
   ```

The pipeline uses `--all-files --show-diff-on-failure` when `opts` is omitted. If a hook rewrites a tracked file, pre-commit exits with a failure and shows the changes in the job log. This can happen even when the rewritten file has no remaining lint errors. Apply the fix locally and commit it; the component does not commit or push changes.

## Override the options

Set `opts` on the component to replace the entire default option string. For example, to check one file and still show a hook's changes:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/pre-commit@stable
    inputs:
      opts: '--files path/to/file --show-diff-on-failure'
```

A custom `opts` value does not inherit `--all-files` or `--show-diff-on-failure`. Include `--show-diff-on-failure` explicitly if you want diff output with an override.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>config-file</td><td>Path to the pre-commit configuration file</td><td>.pre-commit-config.yaml</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>opts</td><td>Options passed to pre-commit. Replaces the default; include --show-diff-on-failure in overrides to display changes.</td><td>--all-files --show-diff-on-failure</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage to run the job in</td><td>.pre</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
