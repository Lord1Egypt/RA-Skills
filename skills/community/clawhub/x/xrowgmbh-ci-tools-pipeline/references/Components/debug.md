# debug component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/debug@stable
  inputs:
    name: <value>
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>Name for the debug job.</td><td></td><td>string</td></tr>
<tr><td>timeout</td><td>The timeout for the debug sleep job in seconds</td><td>1200</td><td>string</td></tr>
</table>
