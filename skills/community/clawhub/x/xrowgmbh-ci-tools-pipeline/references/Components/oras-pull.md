---
title: ORAS pull component
hide_title: true
---

# ORAS pull component

Download files from an OCI artifact and retain them as job artifacts, or copy the
artifact to another registry without repackaging it.

## Download files

Publish an artifact first, for example with `oras-push`. Give `source` its full
registry reference, including a tag or digest. Configure private registry access
using the [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@main
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/oras-pull@main
    inputs:
      source: registry.example.com/team/artifact:v1
      target: downloads
```

The `pull:oras` job extracts the files into `downloads/` and uploads that directory
as a GitLab job artifact retained for one week. Use a project-relative subdirectory; absolute paths,
checkout-root output and paths escaping the checkout are rejected. Prefix a
local path with `./` if it starts with `oci:`.

## Copy to a registry

Prefix a registry target with `oci://` to distinguish it from a directory:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@main
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/oras-pull@main
    inputs:
      name: mirror
      source: registry.example.com/team/artifact:v1
      target: oci://registry.example.com/team/copy:v1
```

The `copy:mirror` job copies the OCI artifact to the destination reference using
[ORAS copy](https://oras.land/docs/commands/oras_cp/). It does not upload a GitLab
file artifact. Configure credentials for both registries before running it.
References and paths may contain CI variables. The target's `oci://` prefix must
be visible when GitLab evaluates job rules; do not generate it in a job script.
The copy includes the artifact's content graph, not unrelated referrer artifacts.

Use `name` to include this component more than once. `stage` defaults to `build`;
`needs` and `tags` default to empty arrays. `target` defaults to `artifacts`.
Source or destination failures fail the job.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>name</td><td>Suffix for the pull or copy job name.</td><td>oras</td><td>string</td></tr>
<tr><td>needs</td><td></td><td>[]</td><td>array</td></tr>
<tr><td>source</td><td>OCI artifact reference, with an optional oci:// prefix.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td></td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td></td><td>[]</td><td>array</td></tr>
<tr><td>target</td><td>Project-relative output directory, or an oci:// registry reference.</td><td>artifacts</td><td>string</td></tr>
</table>
