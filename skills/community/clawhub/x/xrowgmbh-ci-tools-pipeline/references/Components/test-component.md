---
title: Test component
hide_title: true
---

# Test component

This component executes test in component catalogs. It executes child pipelines as unit or end to end tests isolated from your main pipeline. In addition it will lint the test pipeline against the GitLab pipeline linter.

Pipeline linting uses `GITLAB_TOKEN`; [configure it with a group service account](https://ci-tools.xrow.de/gitlab-token/).

## Variables

| Name | required | Hints |
| --- | --- | --- |
| CI_UNIT_TEST_TEMPLATE | --- | Is injected with the value of the current tested template e.g. `templates/my-component/test.yaml` into the environment |

## Usage

* Create a new component `my-component` in your new component catalog project `my-catalog` that needs testing
* Create a new pipeline file `templates/my-component/test.yaml` including a usage example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/components/my-catalog/my-component@$CI_COMMIT_SHA
  inputs:
    parameter-01: true
    parameter-02: "string"
```

* Add a test component to your main pipeline file `templates/my-component/test.yml` including a usage example

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@$CI_COMMIT_SHA
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/test-component@$CI_COMMIT_SHA
    inputs:
      stage: test
      name: test-my-catalog
      component: my-component
      template: 'test.yml'
      resource-group: lifecycle/my-component
```

Omit `resource-group` to run tests in parallel. If tests share a resource, use
the same group name for their triggers in this project. The default `mirror`
strategy holds the lock until the child pipeline finishes, including cleanup.
Use a different group for jobs in the child so they do not wait for their own parent.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>If true, the job will not fail the pipeline if it fails</td><td>false</td><td>boolean</td></tr>
<tr><td>component</td><td>The component to test. It should be in the format 'group/name'. The group is optional and defaults to the current project.</td><td></td><td>string</td></tr>
<tr><td>name</td><td>The name of the job</td><td></td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>project</td><td>The project to test</td><td>$CI_PROJECT_PATH</td><td>string</td></tr>
<tr><td>resource-group</td><td>Optional resource group for the trigger. Leave empty to run without a lock.</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;]</td><td>array</td></tr>
<tr><td>skip-allowed</td><td>If true, the job can be skipped, if no changes are detected in the paths.</td><td>true</td><td>boolean</td></tr>
<tr><td>stage</td><td>The name of the stage</td><td>test</td><td>string</td></tr>
<tr><td>strategy</td><td>The trigger strategy</td><td>mirror</td><td>string</td></tr>
<tr><td>template</td><td>The name of the template for the test like test.yaml. The template should be with in the component path.</td><td></td><td>string</td></tr>
<tr><td>version</td><td>The version of the component to test. Usually a branch name or tag. Defaults to the commit hash.</td><td>$CI_COMMIT_SHA</td><td>string</td></tr>
</table>
