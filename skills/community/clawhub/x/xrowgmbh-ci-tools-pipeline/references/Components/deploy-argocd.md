# Deploy Argo CD

Synchronizes an existing Argo CD `Application` from a GitLab pipeline and waits for the application to become `Synced` and `Healthy`.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/deploy-argocd@$CI_COMMIT_SHA
    inputs:
      application: my-app
      server: argocd.example.com
      token-variable: ARGOCD_AUTH_TOKEN
```

The component uses the `argocd` CLI from the ci-tools `tools` image, reads the token from `ARGOCD_AUTH_TOKEN`, and runs `argocd app sync` only when automated sync is not enabled on the Application. It always waits for `Synced` and `Healthy` unless `wait-enabled: false` is set.

Set `insecure: true` for internal or self-signed Argo CD API servers where certificate validation is intentionally skipped.

## Setup

Create a dedicated Argo CD local account for GitLab CI and allow it to read and sync the target Applications.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
  namespace: argocd
data:
  accounts.gitlab-ci: apiKey
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
  namespace: argocd
data:
  policy.csv: |
    p, role:gitlab-deploy, applications, get, default/my-app, allow
    p, role:gitlab-deploy, applications, sync, default/my-app, allow
    g, gitlab-ci, role:gitlab-deploy
```

Generate a token with `argocd account generate-token --account gitlab-ci` and store it as the masked CI/CD variable `ARGOCD_AUTH_TOKEN`. Set `ARGOCD_SERVER` or the component `server` input to the Argo CD API server hostname.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>application</td><td>The Argo CD Application name.</td><td></td><td>string</td></tr>
<tr><td>insecure</td><td>Skip Argo CD server TLS certificate verification.</td><td>false</td><td>boolean</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules that control when the deployment job runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>server</td><td>Argo CD API server. Defaults to ARGOCD_SERVER when unset.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage for the deployment job.</td><td>deploy</td><td>string</td></tr>
<tr><td>sync-enabled</td><td>Run an explicit Argo CD sync before waiting.</td><td>true</td><td>boolean</td></tr>
<tr><td>tag</td><td>Runner tag for the deployment job.</td><td></td><td>string</td></tr>
<tr><td>timeout</td><td>Timeout for sync and wait operations.</td><td>15m</td><td>string</td></tr>
<tr><td>token-variable</td><td>Environment variable that contains an Argo CD auth token.</td><td>ARGOCD_AUTH_TOKEN</td><td>string</td></tr>
<tr><td>wait-enabled</td><td>Wait for the Argo CD Application to become synced and healthy.</td><td>true</td><td>boolean</td></tr>
</table>
