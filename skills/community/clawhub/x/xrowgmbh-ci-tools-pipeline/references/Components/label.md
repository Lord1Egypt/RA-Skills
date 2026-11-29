---
title: Label component
hide_title: true
---

# Label component

Synchronize GitLab project labels from CI. By default, the component creates
missing labels, updates declared metadata and preserves unrelated labels.

Use this component from the default branch with a service account token stored in `GITLAB_TOKEN` or another masked CI/CD variable. The token needs permission to manage project labels. See [group service account setup](https://ci-tools.xrow.de/gitlab-token/).
The required sync job runs in `.pre` on the default branch. A missing token or
GitLab API error fails the job and pipeline; it is not an optional warning.
Override `stage` when a project needs a different placement.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/label@stable
    inputs:
      labels:
        - bug
        - name: documentation
          color: '#428bca'
          description: Issues related to documentation updates.
        - needs-triage
```

Labels can be plain strings or structured entries. Structured entries support
`name`, `color`, and `description`; entries without a `color` use `#6699cc`.

After a successful default sync, declared labels exist with the requested
metadata and other project labels remain present. No preservation or required-job
override is needed.

Set `prune: true` only when this component should own the complete project label
set. It deletes every existing project label absent from `labels`, including
unrelated custom labels. Review that list before explicitly enabling pruning.

## Using default labels

The [GitLab Agent Skill](https://gitlab.com/xrow-public/helm-openclaw/-/blob/main/profile/eugene-harold-krabs/skills/gitlab-agent/SKILL.md?ref_type=heads) describes the use of the set of  default labels of type `workflow::*`

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>labels</td><td>Labels to keep on the current project.</td><td>[&#123;"name":"priority::low","description":"Low priority issues that can be worked on when time allows."&#125;,&#123;"name":"priority::medium","description":"Medium priority issues that should be worked on after high priority issues are resolved."&#125;,&#123;"name":"priority::high","description":"High priority issues that should be worked on as soon as possible."&#125;,&#123;"name":"priority::blocker","description":"Blocker issues that prevent progress and should be worked on immediately."&#125;,&#123;"name":"type::hotfix","description":"Issues that require an immediate fix in production."&#125;,&#123;"name":"type::bug","description":"Issues related to bugs in the codebase that need to be fixed."&#125;,&#123;"name":"type::fix","description":"Existing behavior or configuration that needs to be fixed."&#125;,&#123;"name":"type::feature","description":"Issues related to new features or enhancements that need to be implemented."&#125;,&#123;"name":"type::support","description":"Issues related to support requests from users or customers."&#125;,&#123;"name":"type::security","description":"Security findings that require a tracked fix."&#125;,&#123;"name":"size::small","description":"Issues that are small in scope and can be completed quickly."&#125;,&#123;"name":"size::medium","description":"Issues that are medium in scope and may require some time to complete."&#125;,&#123;"name":"size::large","description":"Issues that are large in scope and may require significant time to complete."&#125;,&#123;"name":"size::xlarge","description":"Issues that are very large in scope and may require a lot of time to complete."&#125;,&#123;"name":"workflow::stale","description":"Issues that have not had any activity for a while and may need attention."&#125;,&#123;"name":"workflow::backlog","description":"Issues that are in the backlog and have not been started yet."&#125;,&#123;"name":"workflow::forbidden","description":"Agent work is forbidden because the project assignment failed a security check."&#125;,&#123;"name":"workflow::in-progress","description":"Issues that are currently being worked on or have recent activity."&#125;,&#123;"name":"workflow::review","description":"Issues that are currently under review."&#125;,&#123;"name":"workflow::paused","description":"Issues that are currently paused and not being worked on."&#125;,&#123;"name":"workflow::blocked","description":"Issues that are currently blocked and cannot be worked on."&#125;,&#123;"name":"workflow::need-human","description":"Issues that require human intervention to proceed."&#125;,&#123;"name":"workflow::done","description":"Issues that are completed and no further action is required."&#125;]</td><td>array</td></tr>
<tr><td>name</td><td>The name of the label sync job.</td><td>project-labels</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>prune</td><td>Explicitly remove project labels that are not present in the labels input.</td><td>false</td><td>boolean</td></tr>
<tr><td>rules</td><td>Rules controlling when the label sync job runs.</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage where the label sync job runs.</td><td>.pre</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>token-variable</td><td>Name of the CI/CD variable containing a GitLab token allowed to manage project labels.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
</table>
