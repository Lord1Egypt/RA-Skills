# lint-catalog component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-catalog@stable
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The rules that control when this job runs.</td><td>[&#123;"if":"$GITLAB_TOKEN == null || $GITLAB_TOKEN == \"\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_REF_PROTECTED == \"true\"","when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The name of the stage.</td><td>lint</td><td>string</td></tr>
</table>
