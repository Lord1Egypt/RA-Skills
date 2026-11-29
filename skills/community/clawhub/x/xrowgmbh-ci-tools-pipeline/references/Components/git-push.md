# git-push component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/git-push@stable
  inputs:
    path: <value>
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>branch</td><td></td><td>main</td><td>string</td></tr>
<tr><td>message</td><td></td><td>Push example project to GitLab</td><td>string</td></tr>
<tr><td>name</td><td></td><td>example</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td></td><td></td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>deploy</td><td>string</td></tr>
<tr><td>target</td><td></td><td>git@gitlab.com:xrow-public/ibexa-example.git</td><td>string</td></tr>
</table>
