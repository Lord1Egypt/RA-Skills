---
tags:
  - release
---

# Pipeline components component

This pipeline handles the management of a components project. It will create unstable releases, stable releases and provide a stable branch bound to the latest stable version.

[Configure `GITLAB_TOKEN` with a group service account](https://ci-tools.xrow.de/gitlab-token/) before enabling release automation.

```mermaid
    gitGraph
        branch stable
        commit
        checkout main
        commit id: "feat: something" tag: "(1.0.0)"
        commit id: "chore(release): 1.0.0" tag: "1.0.0" type: HIGHLIGHT
        checkout stable
        merge main tag: "1.0.0"
        checkout main
        commit id: "Revert: chore(release): 1.0.0" type: REVERSE
        commit id: "fix: something"
        commit id: "fix: something else"  tag: "(1.0.1)"
        commit id: "chore(release): 1.0.1" tag: "1.0.1" type: HIGHLIGHT
        checkout stable
        merge main tag: "1.0.1"
        checkout main
        commit id: "Revert: chore(release): 1.0.1" type: REVERSE
```

Each commit in `main` will trigger the workflow to create a new release via `semantic-release`. Automatic configuration permits Maintainer pushes and merges to both the default branch and the configured release branch, reconciling their role-level protection while preserving explicit user/group grants. The configuration job creates the release branch from the default branch when it is missing. Other trunk-based consumers keep their no-direct-push default. In the first tagged pipeline a new commit is created with pinned versions in the codebase and then tagged with that version merged to stable. Finally, that commit is reverted in `main` to unpin it from latest version. All pushes are done with `ci.skip` to avoid triggering a new pipeline.

Automatic configuration always applies the
[Git notes workaround](./semantic-release.md#allow-semantic-release-notes-in-gitlab-push-rules)
to an existing non-empty required commit-message expression. No parameter is
needed; an absent expression stays absent and the negative rule is preserved.

## Customize release rules

Use `release-rules` to pass an array of [commit analyzer rules](https://github.com/semantic-release/commit-analyzer#releaserules)
to semantic-release. The default `[]` preserves existing analyzer rules and normal
Conventional Commits behavior: features release minor, fixes patch and breaking
changes major. For squash merges, check the final commit message and its body.

For example, this consumer can release breaking changes as minor:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/pipeline-components@stable
    inputs:
      release-rules:
        - breaking: true
          release: minor
```

Non-empty input replaces `releaseRules` on the configured commit analyzer, including
in an existing `.releaserc.json`, while preserving its other options and plugins.
Commits not matched by a custom rule still use the analyzer's default rules.
Other projects retain their defaults unless they opt in. This does not make a
breaking API compatible or restrict manually created tags.

## Bugs

* [CI_JOB_TOKEN](https://github.com/semantic-release/gitlab/issues/891)

## Variables

| Name | required | Hints |
| --- | --- | --- |
| GITLAB_TOKEN | no | Non-personal access token of a service account fallback to [`CI_JOB_TOKEN`](https://github.com/semantic-release/gitlab?tab=readme-ov-file#using-a-ci-job-token) with limitations |

Limitations of `CI_JOB_TOKEN`:

The current limitations of using `CI_JOB_TOKEN` are so severe that we recommend using GITLAB_TOKEN instead.

* You can't trigger the [wiki publishing](./publish-wiki.md).
* [Create pipeline not working](https://gitlab.com/gitlab-org/gitlab/-/merge_requests/197418), so you need to trigger the pipeline manually after pushing a commit to `main` or use a scheduled pipeline.
* Cannot create comments on merge requests, so no release notes in merge requests.

### Setup

* Create a new [components catalog](https://docs.gitlab.com/ci/components/) project
* The pipeline creates `stable` from the default branch and protects it when automatic configuration is enabled.
* Protect `main` and all tags `*`.
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/pipeline-components@stable
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>autoconfigure-enabled</td><td>Enable or disable the automatic configuration of the pipeline.</td><td>true</td><td>boolean</td></tr>
<tr><td>documentation-path</td><td>Path to the documentation files</td><td>./docs</td><td>string</td></tr>
<tr><td>name</td><td>The name of the project to release</td><td>$&#123;CI_PROJECT_NAME&#125;</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>release-branch</td><td>The branch to release from</td><td>stable</td><td>string</td></tr>
<tr><td>release-rules</td><td>Custom commit-analyzer release rules. An empty array preserves the configured analyzer rules and defaults.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td>The name of the stage</td><td>release</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
