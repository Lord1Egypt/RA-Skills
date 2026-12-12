---
title: Helm Mirror component
hide_title: true
---

# Helm Mirror component

Mirrors a Helm chart together with every workload image found in its rendered Kubernetes manifests. The job publishes the chart below the target OCI namespace and copies discovered images into a deterministic `images/` tree. It also saves the rendered manifests and a source-to-target mapping as job artifacts.

Use an `oci://` source for an OCI chart. For a chart from a Helm repository, prefix the HTTPS URL with `helm+` and append the chart name, for example `helm+https://charts.example.com/stable/example`. The target must use an `oci://` reference. The chart is published as `<target>/<chart>:<version>` and images as `<target>/images/<image-name>:<tag>`; no `charts/` prefix is added. Plain HTTP repositories and local chart directories are unsupported.

## Registry authentication

Configure source and destination credentials with the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/helm-mirror@stable
    inputs:
      name: cert-manager
      source: oci://quay.io/jetstack/charts/cert-manager
      version: v1.18.2
      target: oci://$CI_REGISTRY_IMAGE/disconnected
      value-files:
        - deploy/cert-manager-values.yaml
      set-parameters:
        - startupapicheck.enabled=false
```

For the example above, the chart is published as `$CI_REGISTRY_IMAGE/disconnected/cert-manager:v1.18.2`. Images are copied below `$CI_REGISTRY_IMAGE/disconnected/images/` using the last source repository segment, as native `skopeo sync` does. The `helm-mirror/images.json` artifact records every exact source and target reference so deployment configuration can point the chart at the mirrored images.

To mirror a chart from a Helm repository, keep the same target and replace the source and version:

```yaml
source: helm+https://raw.githubusercontent.com/DefectDojo/django-DefectDojo/helm-charts/defectdojo
version: 1.9.53
```

The component adds `https://raw.githubusercontent.com/DefectDojo/django-DefectDojo/helm-charts` as a temporary Helm repository and pulls its `defectdojo` chart. The chart is still published to the configured OCI target.

Entries in `set-parameters` expand `$VAR` and `${VAR}` from the job environment
before rendering. Unset variables expand to empty strings. Do not pass secrets
through these parameters: rendered manifests are saved as job artifacts.

Only images represented by scalar `image:` fields in rendered Kubernetes resources are discovered. Use `value-files` and `set-parameters` to render optional workloads that must be included. Images embedded in command arguments, ConfigMaps, hooks disabled by values, or other free-form strings are not inferred.

Set `dry-run: true` to validate chart rendering and inspect the generated mapping without copying artifacts. Source signatures are removed from workload images by default because many destination registries cannot store them; set `remove-signatures: false` when they must be preserved and the target supports signature attachments.

## Inspect mirror execution

The job reports chart download, image selection, each source and destination,
and chart publication. Set the CI variable `CI_DEBUG_TRACE` to `true` to enable
`skopeo --debug` output for both Helm and OCI mirrors.

Download `helm-mirror/skopeo-sync.yaml` to inspect or reproduce the complete
selection. One native `skopeo sync --all --src yaml --dest docker` copies every
selected tag and digest, including all image platforms, before the chart can be
published. There are no per-image `skopeo` processes or copy adapters. The
`images.json` artifact records every exact source and destination. Neither
artifact contains registry credentials.

### Migrate destination references

Batch sync uses native destination names. Source registry hosts and repository
parents are not included: `quay.io/team/app:release` becomes
`<target>/images/app:release`, not `<target>/images/team/app:release`.
Digest-only sources retain `@sha256:...`; no synthetic `sha256-*` tag is created.
Update chart image overrides and consumers that used the previous destinations.
The component does not rewrite the chart automatically.

Different source repositories that would produce the same destination reference
are rejected before any image or chart is published. For example,
`registry.test/team/app:v1` and `registry.test/other/app:v1` cannot share one
batch destination. Render a non-conflicting image selection or run them as
separate mirror jobs with different targets. Canonical aliases of the same
source, such as `busybox:latest` and `docker.io/library/busybox:latest`, select
one copy rather than a conflicting destination.

## Mirror references with a tag and digest

Use a tag-only or digest-only reference when configuring a workload image.
If a rendered image contains both, the component emits this warning:

```text
Docker references with both a tag and digest are currently not supported
```

The component copies both separate forms: the tag-selected image keeps its tag,
and the digest-selected image retains its `@sha256:...` reference. Registry
ports are preserved when separating the source references.
The tag can identify different content from the digest; neither copy claims that
a combined destination reference is supported.

Inspect the separate source/target entries after a successful mirror job:

```bash
jq -r '.[] | [.source, .target] | @tsv' helm-mirror/images.json
```

Choose the appropriate mirrored image when configuring chart values. The
component does not rewrite the workload image reference or publish assumed
destination digests. Dry runs show the mapping and warning without copying.

## Update repository chart dependencies

After a successful mirror, `update-dependencies` defaults to `true`.
The job finds tracked parent `Chart.yaml` files that depend on the mirrored chart.
A match needs both the chart name and its explicit source repository URL, or the
configured target OCI namespace. Dependency aliases are preserved. Bundled
charts below a `charts/` directory are not treated as parent charts.

For each matching parent, the job sets the dependency repository to `target`
and its version to the published chart metadata version. It runs
`helm dependency update --skip-refresh` to refresh `Chart.lock` and replace
bundled subchart archives. Helm may also refresh other dependencies within
that parent's existing version constraints, so use exact versions when those
must remain pinned.

The job then commits only the matching parents' chart metadata, lock files,
and bundled charts, and pushes with GitLab option `ci.skip` to prevent a loop.
It starts from the current remote branch tip in a separate Git checkout, leaving
the pipeline checkout and unrelated staged files unchanged. A concurrent remote
commit causes an ordinary push rejection; the job never force-pushes over it.

Branch pipelines update their branch. Same-project merge request pipelines
update their source branch. Tag pipelines update `CI_DEFAULT_BRANCH`, not the
tag. Cross-project merge request write-back is rejected. Git authentication uses
the first available credential: a nonempty `GITLAB_TOKEN`, a configured
`GIT_SSH_KEY` file, or a nonempty `CI_JOB_TOKEN`. An empty `GITLAB_TOKEN` also
allows the job-token fallback.

To write back without a personal token or SSH key, enable **Allow Git push
requests to the repository** under **Settings > CI/CD > Job token permissions**
in the project running the job. The user who starts the pipeline must have
permission to push to the selected branch. Protected branches still enforce
their normal permissions. See [GitLab's job-token push documentation](https://docs.gitlab.com/ci/jobs/ci_job_token/#allow-git-push-requests-to-your-project-repository).

The job-token fallback always logs a warning with this prerequisite because a
job token cannot inspect the setting through the Projects API. The job does not
change project settings. If the setting is disabled or branch permissions deny
the push, write-back fails; it is not treated as a successful mirror update.

No match or an already identical mirrored dependency produces no commit or push.
A dry run never updates dependencies. Set `update-dependencies: false` to mirror
artifacts without changing the repository:

```yaml
inputs:
  source: oci://quay.io/jetstack/charts/cert-manager
  version: v1.18.2
  target: oci://$CI_REGISTRY_IMAGE/disconnected
  update-dependencies: false
```

Repository aliases such as `@stable` cannot be matched to an explicit source URL.
Use the repository URL in the dependency declaration when you want write-back.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>dry-run</td><td>Discover images and produce the mapping artifact without copying the chart or images.</td><td>false</td><td>boolean</td></tr>
<tr><td>name</td><td>Name suffix for the Helm mirror job.</td><td>chart</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs that the Helm mirror job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>remove-signatures</td><td>Remove source image signatures while copying workload images.</td><td>true</td><td>boolean</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>set-parameters</td><td>Helm --set parameters used when discovering rendered workload images.</td><td>[]</td><td>array</td></tr>
<tr><td>source</td><td>Source Helm chart reference. Use an oci:// reference or a helm+https:// repository URL ending in the chart name.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>Pipeline stage for the Helm mirror job.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>Runners that the Helm mirror job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>target</td><td>Destination OCI namespace, including the oci:// prefix. The chart and an images/ tree are created directly below it, without a charts/ prefix.</td><td></td><td>string</td></tr>
<tr><td>update-dependencies</td><td>Update matching repository chart dependencies and push with ci.skip after mirroring.</td><td>true</td><td>boolean</td></tr>
<tr><td>value-files</td><td>Helm values files used when discovering rendered workload images.</td><td>[]</td><td>array</td></tr>
<tr><td>version</td><td>Source Helm chart version.</td><td></td><td>string</td></tr>
</table>
