---
title: Semantic release component
tags:
  - release
hide_title: true
---

# Semantic release component

Each new commit with a message in the format of [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) triggers a new minor, major or patch release based on [rules](https://github.com/semantic-release/commit-analyzer/blob/master/lib/default-release-rules.js) of the [commit analyzer](https://github.com/semantic-release/commit-analyzer).

The component also adds a merge request validation job that checks the project has a description and validates Conventional Commits before the release pipeline runs. For squash merges it validates the merge request title, including draft titles with `Draft:`, `WIP:`, `[Draft]`, or `[WIP]` prefixes. For no-squash merges it reports the merge request title as advisory and checks that at least one merge request commit subject is a Conventional Commit. The default pattern follows the Conventional Commits 1.0.0 shape for known semantic-release types:

```text
<feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert>[optional scope][optional !]: <description>
```

Use `!` before the colon or a `BREAKING CHANGE:` footer for breaking changes. The validation job prints a result list for every checked merge request title or commit subject. Passing elements are shown as green `PASS` rows and failing elements are shown as red `FAIL` rows on both successful and failed validations. Projects can set `validate-enabled: false` when this validation is not wanted, override `validate-pattern` for stricter local conventions, set `validate-allow-failure` when the validation should be advisory, and override `validate-rules` when validation must run in another merge request pipeline context such as a child pipeline.

This component will also set the regex `([0-9]+\.[0-9]+\.[0-9]+(-hotfix\.[0-9]+)?|latest|main)` as the default for the cleanup policy of the container registry.

After a successful release, the `semantic-release` job publishes the version in
the `release/version` artifact and exports it as `CI_RELEASE_VERSION` through a
dotenv report. A job that needs the release version must declare an artifact
dependency on `semantic-release`:

```yaml
report-release-version:
  stage: .post
  needs:
    - job: semantic-release
      artifacts: true
  script:
    - test "${CI_RELEASE_VERSION}" = "$(cat release/version)"
```

## Customize release rules

Pass `release-rules` as an array of [commit analyzer rules](https://github.com/semantic-release/commit-analyzer#releaserules).
The default `[]` leaves the configured analyzer unchanged. For example, opt this
consumer into minor releases for breaking changes:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/semantic-release@stable
    inputs:
      release-rules:
        - breaking: true
          release: minor
```

Non-empty input replaces the configured commit analyzer's `releaseRules`, including
in an existing `.releaserc.json`. Other analyzer options and plugins are preserved;
a configured commit-analyzer plugin is required. Unmatched commits still use its
default rules. Both workflow components and `pipeline-components` forward this
input. Only consumers that opt in change their release policy.

For example, `feat!: replace API` then releases minor, while `fix: repair API`
remains patch. A minor release does not make a breaking change backward compatible;
communicate migration requirements. Manually created tags are outside this policy.

## Allow semantic-release notes in GitLab push rules

If a release fails when pushing `refs/notes/semantic-release*`, check the
[GitLab commit-message push rule](https://docs.gitlab.com/user/project/repository/push_rules/#validate-commit-messages).
Git can create a separate notes commit with the message `Notes added by 'git notes add'`.
Changing the release commit message does not change the notes commit.

On GitLab Premium or Ultimate, a project Maintainer can open **Settings >
Repository > Push rules** and append this RE2 alternative to the existing
**Require expression in commit messages** expression:

```text
|(?-i:\ANotes added by 'git notes add'(?:\r?\n)?\z)
```

For example, `^(feat|fix|chore): .+$` becomes:

```text
^(feat|fix|chore): .+$|(?-i:\ANotes added by 'git notes add'(?:\r?\n)?\z)
```

Keep the existing expression and stay within GitLab's 511-character limit.
This [temporary workaround](https://github.com/semantic-release/semantic-release/issues/2379#issuecomment-1117933606)
also accepts the exact notes message on ordinary commits: GitLab's built-in
rule cannot limit this exception to notes refs. Leave the merge request
`validate-pattern` unchanged.

With `workflow-trunkbased`, `workflow-gitflow`, or `pipeline-components`,
automatic project configuration always adds this exception to an existing
non-empty required expression. No input is needed. It does not create a
commit-message rule where none exists, and it leaves the negative rule unchanged.
Before retrying a failed release, check whether it already created a tag or
published other release state.

## Bugs

* [CI_JOB_TOKEN](https://github.com/semantic-release/gitlab/issues/891)

## Variables

| Name | required | Hints |
| --- | --- | --- |
| GITLAB_TOKEN | no | Access token of a service account fallback to [`CI_JOB_TOKEN`](https://github.com/semantic-release/gitlab?tab=readme-ov-file#using-a-ci-job-token) with limitations |

REF: [GITLAB_TOKEN via a group service account](https://ci-tools.xrow.de/gitlab-token)

### Access Token Permissions and Security

[!WARNING]
Checklist:

* [ ] Group or project access token has role `Maintainer`
* [ ] Group or project access token has permission `api` to write to the API.
* [ ] Protected branches are set like `main`
* [ ] Protected tags are set with `*` permissions for `Maintainer`

[!NOTE]
Protected branches and tags are required to prevent manual releases by developers to the main branch. This ensures that all changes go through the CI pipeline and are properly released.

[!NOTE]
If the pipeline releases a components catalog in a private or internal repository, you will see tagged pipelines not being triggered.

Take one of the following options for this project:

* [ ] Create a service account with a personal access token. Follow the [group service account and `GITLAB_TOKEN` setup](https://ci-tools.xrow.de/gitlab-token/) for group usage. [Group service accounts](https://docs.gitlab.com/administration/settings/account_and_limit_settings/#allow-top-level-group-owners-to-create-service-accounts) might be unavailable to maintainers of a group.
* [ ] Make the components project public. This is the easiest option, but it may not be suitable for all organizations.
* [ ] Use your personal access token.

[!NOTE]
Ask an internal GitLab administrator to uncheck the external user checkbox for the service account, if you want the use the service account to also access internal resources like the [bash library](https://ci-tools.xrow.de/bash/).

## Usage

* Ensure your projects have a description
* Set `GITLAB_TOKEN` as a masked, protected and hidden variable for your group
* Protect your `main` branch
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/workflow@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/semantic-release@stable
```

Use validation inputs when a project needs a local convention:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/semantic-release@stable
  inputs:
    validate-enabled: true
    validate-pattern: '^(feat|fix|docs|chore)(\([[:alnum:]_.\/-]+\))?!?: .+$'
    validate-allow-failure: false
    validate-rules:
      - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
        when: on_success
      - when: never
```

* Create a new commit with a formatted [message](https://www.conventionalcommits.org/en/v1.0.0/#commit-message-with-both--and-breaking-change-footer):

```yaml
chore!: drop support for Node 6

BREAKING CHANGE: use JavaScript features not available in Node 6.
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>changelog-path</td><td></td><td>docs/CHANGELOG.md</td><td>string</td></tr>
<tr><td>config-file</td><td>The contents of the semantic release configuration file, if none exists.</td><td>&#123;
  "branches": [
    "main"
  ],
  "tagFormat": "$$&#123;version&#125;",
  "plugins": [
    [
      "@semantic-release/commit-analyzer",
      &#123;
        "preset": "conventionalcommits"
      &#125;
    ],
    "@semantic-release/release-notes-generator",
    [
      "@semantic-release/changelog",
      &#123;
        "changelogFile": "$&#123;CI_SEMANTIC_RELEASE_CHANGELOG&#125;"
      &#125;
    ],
    [
      "@semantic-release/gitlab",
      &#123;&#125;
    ],
    [
      "@semantic-release/exec",
      &#123;
        "successCmd": "mkdir -p \"$CI_PROJECT_DIR/release\"; printf '%s\\n' \"$&#123;nextRelease.version&#125;\" &gt; \"$CI_PROJECT_DIR/release/version\"; printf 'CI_RELEASE_VERSION=%s\\n' \"$&#123;nextRelease.version&#125;\" &gt; \"$CI_PROJECT_DIR/release/version.env\""
      &#125;
    ]
  ]
&#125;
</td><td>string</td></tr>
<tr><td>config-file-path</td><td>The path to the semantic release configuration file.</td><td>.releaserc.json</td><td>string</td></tr>
<tr><td>options</td><td>Additional options for the semantic release job.</td><td>--debug</td><td>string</td></tr>
<tr><td>release-rules</td><td>Custom commit-analyzer release rules. An empty array preserves the configured analyzer rules and defaults.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td></td><td>.post</td><td>string</td></tr>
<tr><td>validate-allow-failure</td><td>Should the pipeline continue if conventional commit validation fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>validate-enabled</td><td>Enable merge request validation of conventional commit subjects.</td><td>true</td><td>boolean</td></tr>
<tr><td>validate-pattern</td><td>The extended regular expression used to validate conventional commit subjects.</td><td>^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([[:alnum:]_.\/-]+\))?!?: .+$</td><td>string</td></tr>
<tr><td>validate-rules</td><td>Rules controlling when conventional commit validation runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
</table>
