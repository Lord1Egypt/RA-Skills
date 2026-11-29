---
title: Housekeeping component
---

Manage GitLab project housekeeping from the default branch. The component cleans up obsolete terminal pipelines, applies a default container registry cleanup policy, stops stale environments, and schedules deletion for old stopped review app environments.

The token in `GITLAB_TOKEN` requires project Owner access to update pipeline-retention settings and delete pipelines. By default, old pipelines are eligible for deletion after 7 days, the container registry cleanup policy is enabled with `(?:[0-9]+\.[0-9]+\.[0-9]+|main|latest)` kept, and stopped review app environments older than 30 days are scheduled for deletion.

[Configure `GITLAB_TOKEN` with a group service account](https://ci-tools.xrow.de/gitlab-token/) and grant it Owner access to the managed project.

The job reads existing cleanup settings first. Matching settings cause no project
settings write; otherwise it sends only changed settings and reads them back.
Denied necessary changes, incomplete state or a mismatched result stop the job
before cleanup. This avoids a redundant Owner-only write without relaxing the
permission or retention requirements for actual changes and deletion.

# Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/housekeeping@stable
```

The job only runs on the default branch unless you override `rules`.

## Transport failures and progress

The job logs each phase and API request before waiting, followed by its HTTP
result. API connections and stalled reads time out after 30 seconds of
inactivity. A timeout or transport failure stops the job without retrying that
request or starting later cleanup. A timed-out write may already have happened;
inspect the project state before manually rerunning the job. Incomplete pipeline
inventory never authorizes deletion.

## Guarded pipeline cleanup

`pipeline-retention-seconds` is the minimum age for cleanup (default: seven
days, or 604800 seconds). The job processes all eligible pipelines without a
per-run deletion limit. Both creation and last-update timestamps must be older
than the cutoff, so a recently retried old pipeline is retained.

The job retains all active/manual/unknown-status pipelines, its own pipeline,
the latest pipeline and latest successful pipeline for every ref, and pipelines
for the latest ref SHA. Tag and child pipelines are retained. Candidates are
inventoried with pagination before deletion, then their state and latest ref are
rechecked. If a candidate detail read or deletion returns HTTP 404, that candidate
is absent or unavailable: no deletion is counted and other work continues.
Inventory failures, authentication/permission errors, rate limits, server errors,
incomplete age/SHA data, or a latest-pipeline response for a different ref still
fail the job before that candidate is deleted.

The component disables GitLab's age-only background cleanup before guarded
cleanup. [GitLab documents](https://docs.gitlab.com/ci/pipelines/settings/#automatic-pipeline-cleanup)
that the background policy can delete pipelines regardless of status, including
the latest pipeline for a branch or tag. The job verifies that it is disabled;
an insufficient token or unsupported response fails before pipeline deletion.

Only terminal `success`, `failed`, `canceled`, and `skipped` pipelines can be
deleted. [Pipeline deletion](https://docs.gitlab.com/api/pipelines/#delete-a-pipeline)
permanently removes associated logs and artifacts. Do not run concurrent manual
retries or independent deletion jobs during cleanup: GitLab has no atomic
compare-and-delete API, so state rechecks cannot lock a pipeline against an
external change between the final read and delete.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>The name of the housekeeping job.</td><td>project</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>pipeline-retention-seconds</td><td>Minimum age for guarded pipeline cleanup. Active and current pipelines are retained.</td><td>604800</td><td>number</td></tr>
<tr><td>registry-cleanup-cadence</td><td>Cadence for the GitLab container registry cleanup policy.</td><td>7d</td><td>string</td></tr>
<tr><td>registry-cleanup-keep-n</td><td>Minimum number of container tags to keep.</td><td>100</td><td>number</td></tr>
<tr><td>registry-cleanup-name-regex</td><td>Container tag regex selected by the cleanup policy.</td><td>.*</td><td>string</td></tr>
<tr><td>registry-cleanup-name-regex-keep</td><td>Container tag regex always kept by the cleanup policy.</td><td>(?:[0-9]+\.[0-9]+\.[0-9]+|main|latest)</td><td>string</td></tr>
<tr><td>registry-cleanup-older-than</td><td>Delete container tags older than this value.</td><td>14d</td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when the housekeeping job runs.</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage where the housekeeping job runs.</td><td>.post</td><td>string</td></tr>
<tr><td>stale-environment-days</td><td>Stop environments last modified before this many days. GitLab requires at least 7 days.</td><td>30</td><td>number</td></tr>
<tr><td>stopped-review-app-days</td><td>Schedule deletion for stopped review app environments older than this many days.</td><td>30</td><td>number</td></tr>
<tr><td>stopped-review-app-limit</td><td>Maximum number of stopped review app environments to schedule for deletion in one run.</td><td>100</td><td>number</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>token-variable</td><td>Name of the CI/CD variable containing a GitLab token allowed to manage project settings and environments.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
</table>
