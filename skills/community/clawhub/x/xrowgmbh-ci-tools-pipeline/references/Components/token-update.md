---
title: Token update component
---

Synchronize one GitLab token value into CI/CD variables across projects and groups. The component reads the token from a CI variable, logs in with `glab`, and updates or creates the configured destination variables.

By default the job runs only on scheduled pipelines on the default branch. Store the source token in `GITLAB_TOKEN` or set `token-variable` to another masked variable.

Follow the [group service account setup](https://ci-tools.xrow.de/gitlab-token/) and restrict this account carefully because it can update other projects' or groups' CI/CD variables.

# Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/token-update@stable
    inputs:
      cicd-variables:
        - location: my-group
          protected: true
          hidden: true
        - location: my-group/my-project
          variable: DEPLOY_TOKEN
          protected: true
          environment: production
```

Each CI/CD variable entry supports:

- `location`: GitLab group path or project path.
- `variable`: destination CI/CD variable name. Defaults to `variable-key`, which defaults to `GITLAB_TOKEN`.
- `protected`: whether the destination variable is protected. Defaults to `false`.
- `hidden`: whether a newly created destination variable should be hidden. Existing variables cannot be made hidden by update.
- `masked`: whether the destination variable is masked. Defaults to `true`.
- `environment`: optional environment scope for project variables.

Native GitLab CI array input syntax is supported. The component normalizes the compiled array representation before parsing the
destination mappings.

Set `self-rotate: true` to also update the same variable in the current project. The component does not generate a new personal access token; it rotates/synchronizes the token value supplied by the configured source variable.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>cicd-variables</td><td>Destination CI/CD variables to update. Each item needs a location and may override variable, protected, hidden, masked, and environment.</td><td>[]</td><td>array</td></tr>
<tr><td>name</td><td>The name of the token update job.</td><td>token-update</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules controlling when the token update job runs.</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH &amp;&amp; $CI_PIPELINE_SOURCE == \"schedule\"","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>self-rotate</td><td>Update the current project variable in addition to configured destinations.</td><td>false</td><td>boolean</td></tr>
<tr><td>stage</td><td>The stage where the token update job runs.</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>token-variable</td><td>Name of the CI/CD variable containing the token value to write.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
<tr><td>variable-key</td><td>Name of the CI/CD variable to update in each destination.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
</table>
