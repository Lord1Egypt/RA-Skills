# gitops component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/gitops@stable
  inputs:
    image: <value>
    patch-file: <value>
    repo: <value>
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>branch</td><td></td><td>main</td><td>string</td></tr>
<tr><td>image</td><td>The image name to be replaced like </td><td></td><td>string</td></tr>
<tr><td>name</td><td></td><td>deploy</td><td>string</td></tr>
<tr><td>patch-file</td><td>The file to be patched like *.yml</td><td></td><td>string</td></tr>
<tr><td>repo</td><td>The git repository to push the changes to</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>Set your rules array</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"if":"$CI_COMMIT_BRANCH != $CI_DEFAULT_BRANCH","when":"manual"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td></td><td>deploy</td><td>string</td></tr>
</table>
