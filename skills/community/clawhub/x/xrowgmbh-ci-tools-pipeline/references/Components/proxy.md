# proxy component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/proxy@stable
  inputs:
    http_proxy: <value>
    https_proxy: <value>
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>http_proxy</td><td>Sample value http://proxynoauth.example.com:8080</td><td></td><td>string</td></tr>
<tr><td>https_proxy</td><td>Sample value http://proxynoauth.example.com:8080</td><td></td><td>string</td></tr>
<tr><td>no_proxy</td><td>Comma-separated list of hosts that should be excluded from proxying.</td><td>.local,127.0.0.1,localhost</td><td>string</td></tr>
</table>
