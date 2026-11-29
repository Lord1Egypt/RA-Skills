---
title: OCP Mirror component
---

# OCP Mirror component

Mirrors OpenShift Container Platform release content into a registry with
`oc-mirror --v2`.

The component writes an `ImageSetConfiguration` for one OCP release and invokes
the oc-mirror v2 workflow against the configured repository URL. It does not
select OLM operators or build an operator catalog. Use the separate
[mirror-operator](https://ci-tools.xrow.de/Components/mirror-operator) component
for each operator package, including the documented MariaDB and helm-operator
workflow. Including both components creates independent jobs, not a combined
platform/operator catalog.

## Inputs

| Name | Required | Default | Description |
| --- | --- | --- | --- |
| `repository-url` | yes | | Target mirror registry repository, for example `registry.example.com/ocp/mirror`. |
| `ocp-version` | no | `4.22` | OpenShift Container Platform release version to mirror. |
| `architecture` | no | `amd64` | oc-mirror architecture name. |
| `channel` | no | `stable-4.22` | OpenShift update channel included in the image set configuration. |
| `auth-file` | no | | Optional path to a containers auth file passed to `oc-mirror --authfile`. |
| `dry-run` | no | `false` | Generate and validate the mirror configuration without pushing images. |
| `oc-image` | no | `registry.gitlab.com/xrow-public/ci-tools/tools:main` | Container image providing oc-mirror v2 and Python 3. |

## Usage

Create a GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@main
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/mirror-ocp@main
    inputs:
      repository-url: registry.example.com/ocp/mirror
      ocp-version: "4.20.34"
      channel: stable-4.20
      architecture: amd64
```

The job is manual by default because an OCP release mirror can push a large
payload into the destination registry. Set `dry-run: true` for validation-only
test pipelines.

When `repository-url` points at the current project's GitLab Container Registry,
the component automatically writes a temporary registry auth file using its
configured GitLab credentials. Configure credentials with the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

After a successful real mirror, download `oc-mirror-output/cluster-resources/`
from the job artifacts. Review the generated platform mirror resources and apply
them through the cluster's normal installation/update process. Ensure cluster
nodes can pull from the destination registry with the required trust and pull
credentials. Image transfer alone does not install OpenShift or update a cluster.
A dry run contacts source metadata but does not produce deployable mirror proof.
For a new disconnected cluster, use the generated resources with the supported
[OpenShift installation procedure](https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/html/disconnected_environments/index).

## Migration from oc-tools

Replace `xrow-public/oc-tools/oc-ocp-mirror` with
`xrow-public/ci-tools/mirror-ocp` in the include. The inputs and `mirror:<name>`
job name remain compatible. The default image now uses CI Tools, which includes
oc-mirror v2. Custom `oc-image` overrides must provide `oc-mirror` and Python 3.
The v2 invocation uses `--authfile` and a workspace under the project directory;
see the [upstream oc-mirror interface](https://github.com/openshift/oc-mirror).

`ocp-version` and `channel` keep the source component defaults. The architecture
default is now `amd64`, the oc-mirror name for x86-64 releases; migrate an explicit
`x86_64` value to `amd64`.
Set a complete published release version and its matching channel explicitly for
an actual mirror. Source registry credentials, network access and sufficient
workspace/destination capacity remain prerequisites. A dry run does not push
images but can still contact registries and fetch release metadata.

Generated GitLab registry credentials use a private temporary file removed on
success or failure. An explicit `auth-file` remains caller-owned. Only the image set configuration and generated cluster resources are retained
as job artifacts, never credentials or the mirror workspace. Include the `common` component when using the CI Tools shared setup.

## Validation

The internal test compiles and executes the component automatically with a local
oc-mirror process fixture. It validates release selection, destination, v2 flags,
and dry-run behavior without contacting a registry. Separate contract regressions
exercise explicit and generated authentication, cleanup on failure, and quoting.
A real CLI availability check runs before the fixture. These tests do not claim a
complete OpenShift release was mirrored; the production job remains manual by
default because it transfers a large payload.

## Component input reference

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>architecture</td><td>oc-mirror architecture name, for example amd64 or arm64.</td><td>amd64</td><td>string</td></tr>
<tr><td>auth-file</td><td>Optional path to a containers auth file used by oc mirror.</td><td></td><td>string</td></tr>
<tr><td>channel</td><td>OpenShift update channel to include in the image set configuration.</td><td>stable-4.22</td><td>string</td></tr>
<tr><td>dry-run</td><td>Generate and validate the mirror configuration without pushing images.</td><td>false</td><td>boolean</td></tr>
<tr><td>name</td><td>Job name suffix.</td><td>ocp-release</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>oc-image</td><td>Container image providing oc-mirror v2 and Python 3.</td><td>registry.gitlab.com/xrow-public/ci-tools/tools:main</td><td>string</td></tr>
<tr><td>ocp-version</td><td>OpenShift Container Platform release version to mirror.</td><td>4.22</td><td>string</td></tr>
<tr><td>repository-url</td><td>Target mirror registry repository, for example registry.example.com/ocp/mirror.</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when the mirror job runs.</td><td>[&#123;"when":"manual","allow_failure":false&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>Pipeline stage for the mirror job.</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>Runner tags for the mirror job.</td><td>[]</td><td>array</td></tr>
</table>
