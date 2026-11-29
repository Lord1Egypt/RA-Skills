---
title: Helm component
tags:
  - kubernetes
hide_title: true
---

# Helm component

## Usage

* Create a new chart `helm create my-chart && mv my-chart chart`
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/helm@stable
  inputs:
    name: my-chart
    path: chart
```

The component includes `helm-docs` automatically. If you only need documentation generation, use the separate `helm-docs` component.

For private OCI chart dependencies and publishing credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

When the chart contains `schema.json` or `values.schema.json`, the packaged chart README receives an appended `Schema` section with property path, type, default, allowed values, and description columns.

Use `needs` to add extra upstream jobs to the Helm package job:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/helm@stable
  inputs:
    name: my-chart
    path: chart
    needs:
    - job: build:assets
      artifacts: true
```

### Using automatic versioning in a chart template

Automatic versioning injects the version into files that follow the working agreement.

* The key `version` in `chart/Chart.yaml` to `0.0.0` indicates automatic versioning.
* The key `appVersion` in `chart/Chart.yaml` to `main` indicates automatic versioning.
* Any key `*.image.tag` in `values.yaml` to `main` indicates automatic versioning.

Development versions include the branch name as SemVer build metadata. Characters that SemVer does not permit in build metadata, including `/`, `_`, and `+`, are replaced with hyphens automatically.

Example `chart/Chart.yaml`

```yaml
version: 0.0.0
appVersion: main
```

Example `chart/values.yaml`

```yaml
image:
  ...
  tag: main

sidecar:
  image:
    ...
    tag: main
```

If you have container build job with the name `build:<chart-name>` you can use `appVersion` to reference to them.

Automatic versioning will also work for sub charts. Add them as a dependency to the parent chart in the `Chart.yaml`.

```yaml
dependencies:
  - name: subchart
    version: x.x.x
```

Option 1 without a dependency:

`chart/values.yaml`:

```yaml
image:
  registry: registry.gitlab.com
  repository: xrow-public/helm-somechart/somechart
  # tag: ""
  pullPolicy: IfNotPresent
```

`chart/templates/deployment.yaml`:

```yaml
  image: "{{ .Values.image.registry }}/{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
  imagePullPolicy: {{ .Values.image.pullPolicy }}
```

Option 2 with a dependency on [`common`](https://gitlab.com/xrow-public/helm-schema/-/tree/main/schema-test/charts/common?ref_type=heads):

As you can see in the example below, the `image` is built using the `common.images.image` helper from the `common` chart. This helper will automatically inject the version from the build job if it exists.

`chart/Chart.yaml`:

```yaml
dependencies:
- name: common
  repository: oci://registry.gitlab.com/xrow-public/helm-schema/charts
  version: x.x.x
```

`chart/values.yaml`:

```yaml
image:
  registry: registry.gitlab.com
  repository: xrow-public/helm-somechart/somechart
  # tag: ""
  pullPolicy: IfNotPresent
```

`chart/templates/deployment.yaml`:

```yaml
  image: {{ include "common.images.image" ( dict "imageRoot" .Values.image "global" .Values.global "chart" .Chart ) | quote }}
  imagePullPolicy: {{ .Values.image.pullPolicy }}
```

### Inject app version from a container into the chart

This is a build job example to inject the app version into the chart. `container` and `buildah` components have already the capability. The working agreement is that the container image populates the file `/tmp/appversion`.

```yaml
build:my-chart:
  stage: .pre
  script: |
    mkdir release || true
    echo "1.0.0" > release/appversion
  artifacts:
    paths:
      - release/appversion
    when: always
  rules:
  - when: always
```

### Automated Tests

The helm component will automatically run automated tests in a temporary namespace if configured.

For this to work you need to configure.

* One or more test values files in `chart/tests/*.yaml` or `chart/tests/*.yml`. When multiple files exist, they are executed one after another in the same job. See [`azure-devops-agent`](https://gitlab.com/xrow-public/helm-azure-devops-agent/-/blob/main/chart/tests/test.yaml?ref_type=heads) for an example.
* A `KUBECONFIG` GitLab variable in the CI/CD variables with a [`kubeconfig` File](https://kubernetes.io/docs/concepts/configuration/organize-cluster-access-kubeconfig/) to access the cluster in which you want to run the tests.
* Optional: A valid helm test that can be executed with `helm test`. See the [helm test documentation](https://helm.sh/docs/helm/helm_test/) for more information.

When Kubernetes credentials are not available or cannot create and delete namespaces, the test job logs a warning and exits successfully. This keeps merge request pipelines useful on runners without cluster access while still running the live chart tests wherever a valid `KUBECONFIG` or runner service account is available.

After the chart and its Helm test hooks succeed, the job inspects every running Pod in the temporary namespace. It prints each container's current CPU and memory usage together with its configured requests and limits. The cluster must expose the Kubernetes Metrics API used by `kubectl top pod`. The job retries unavailable metrics for up to two minutes.

The resource check fails when current memory usage exceeds a configured memory request. Containers without a memory request are listed but do not participate in that comparison. Charts that do not create running Pods skip the resource check.

## Additional helm hints

Given a values.yaml and the Chart.yaml above Bitnami common chart will inject the proper tag from the `appVersion` into your resulting container URI.

```yaml
{{ include "common.images.image" ( dict "imageRoot" .Values.image "global" .Values.global "chart" .Chart ) }}
```

```yaml
image:
  repository: path/to/image
  tag: ""
```

Given you desire in certain places in the current chart or container tags you can user the magic env variables `CI_CONTAINER_RELEASE_TAG` or `CI_HELM_RELEASE_TAG`.

```yaml
image:
  repository: path/to/image
  tag: $CI_CONTAINER_RELEASE_TAG
```

```yaml
apiVersion: v2
name: test
description: A Helm chart for Kubernetes
type: application
version: 0.0.0
appVersion: $CI_CONTAINER_RELEASE_TAG
```

## Trouble shooting

### Helm Deployment

If a helm deployment fails because of a timeout, it's useful to rerun the deployment and look at the logs of the problematic containers in the namespace or even the event logs. In most cases you will find there the cause for the failure.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline fail if the linting fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>environment</td><td></td><td>test</td><td>string</td></tr>
<tr><td>name</td><td>The name of the Helm Chart.</td><td>helm</td><td>string</td></tr>
<tr><td>needs</td><td>Additional jobs that the Helm package job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Relative path to the Helm Chart.</td><td>chart</td><td>string</td></tr>
<tr><td>review-domain</td><td>Domain name to use for access to the review application.</td><td>review.xrow.net</td><td>string</td></tr>
<tr><td>stage</td><td>The name of the stage.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>test-context</td><td></td><td>default</td><td>string</td></tr>
<tr><td>test-enabled</td><td>Should the Helm Chart be tested?</td><td>true</td><td>boolean</td></tr>
</table>
