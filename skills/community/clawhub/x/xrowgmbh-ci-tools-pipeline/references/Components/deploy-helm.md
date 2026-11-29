---
title: Helm deployment component
hide_title: true
---

# Helm deployment component

Deploy an OCI Helm chart to a Kubernetes namespace. Configure cluster access
before running the deployment job. For private chart registries, follow the
central [registry authentication](https://ci-tools.xrow.de/registry-authentication/)
guide.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/deploy-helm@stable
    inputs:
      release: application
      namespace: application
      chart: oci://registry.example.com/charts/application
      version: 1.0.0
```

The component validates the chart before deployment. On the default branch,
start the manual deployment job to install or update the release. Merge request
pipelines do not deploy with the default rules.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>chart</td><td>The URL of the Helm Chart in an OCI registry (that is, beginning with oci://)</td><td>oci://registry.gitlab.com/xrow-shared/helm-ezplatform/charts/ibexa</td><td>string</td></tr>
<tr><td>configuration</td><td>Points to Helm values files. Entries are relative file paths.</td><td>[]</td><td>array</td></tr>
<tr><td>namespace</td><td>The Kubernetes namespace that the Helm Chart will deploy to.</td><td></td><td>string</td></tr>
<tr><td>namespace-annotations</td><td>Kubernetes namespace annotations as key=value entries.</td><td>[]</td><td>array</td></tr>
<tr><td>namespace-labels</td><td>Kubernetes namespace labels as key=value entries.</td><td>[]</td><td>array</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>release</td><td>The name of the Helm chart release.</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH &amp;&amp; $CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"manual"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>set-parameters</td><td>Helm --set parameters as key=value entries.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td></td><td>deploy</td><td>string</td></tr>
<tr><td>tag</td><td></td><td></td><td>string</td></tr>
<tr><td>timeout</td><td>Timeout for the deployment job.</td><td>20m</td><td>string</td></tr>
<tr><td>type</td><td>The type of deployment to perform.</td><td>deploy</td><td>string</td></tr>
<tr><td>version</td><td>The version of the chart to deploy. Pick 0.0.0=latest, 0.0.0+CI_COMMIT_SHA, current=tag or hash.</td><td>0.0.0</td><td>string</td></tr>
</table>
