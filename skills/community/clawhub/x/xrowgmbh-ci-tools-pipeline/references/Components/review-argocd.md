# Review Argo CD

Deploys a review environment as an Argo CD `Application` and removes it when the GitLab review environment stops.

The component creates or updates an Argo CD `Application` from the `manifest` input after expanding CI variables such as `$CI_COMMIT_SHA`. It looks up the Application in the Argo CD project declared by the manifest (default: `default`). The token must be able to read that project’s Applications. Creation, sync and removal use the `argocd` CLI.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/helm@$CI_COMMIT_SHA
    inputs:
      name: my-app
      path: chart
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/review-argocd@$CI_COMMIT_SHA
    inputs:
      server: argocd.example.com
      token-variable: ARGOCD_AUTH_TOKEN
      environment: int
      needs:
        - job: build:helm:my-app
          artifacts: true
      manifest: |
        apiVersion: argoproj.io/v1alpha1
        kind: Application
        metadata:
          name: my-app-$CI_COMMIT_SHORT_SHA
          namespace: argocd
          annotations:
            argocd.argoproj.io/compare-options: ServerSideDiff=true
        spec:
          project: default
          sources:
            - repoURL: oci://$CI_REGISTRY_IMAGE/charts
              chart: my-app
              targetRevision: $CI_HELM_RELEASE_TAG
          destination:
            name: "cluster-001"
            namespace: review-my-app
          syncPolicy:
            automated:
              prune: true
              selfHeal: true
            syncOptions:
              - CreateNamespace=false
      url-script: scripts/review-argocd-url.sh
```

The start job publishes a `review.env` dotenv report for the review host.

The stop job runs in GitLab's built-in `.post` stage after all ordinary
stages, even if a test fails. Put tests in an earlier stage because jobs in
`.post` can run in parallel. Custom `rules` still control when the jobs run.

**Deprecated:** Remove `needs-stop` to use stage ordering. A nonempty list
still lets cleanup start as soon as the start job and the listed jobs finish,
and adds a non-blocking deprecation warning. An empty list adds no warning.

Set `server` or the `ARGOCD_SERVER` CI/CD variable to the Argo CD API server hostname. Generate an Argo CD API token and store it in the variable named by `token-variable`, which defaults to `ARGOCD_AUTH_TOKEN`. Set `insecure: true` for internal or self-signed Argo CD API servers where certificate validation is intentionally skipped.

If a resource stays `OutOfSync` because Kubernetes fills in defaults, try the optional `ServerSideDiff=true` annotation shown above. Argo CD compares existing resources against a server-side dry run. This does not change how Argo CD applies resources or skip the sync check. To include changes made by mutating webhooks, use [`ServerSideDiff=true,IncludeMutationWebhook=true`](https://argo-cd.readthedocs.io/en/stable/user-guide/diff-strategies/#mutation-webhooks).

Stop accepts both `NotFound` and `PermissionDenied`: Argo CD can return either response for an absent Application. Authentication, connection, and other API failures still fail the stop job. A suppressed `PermissionDenied` is not confirmation that an existing Application was deleted.

If `url-script` exists and is executable, it must print the review URL. Otherwise, the component uses the first URL reported in the Argo CD Application summary.

Set `wait-enabled: false` only for smoke tests or clusters where another validation step proves the Application reconciled. Production review environments should keep the default so the start job waits for Argo CD to report `Synced` and `Healthy`.

During sync and readiness checks, the start job reports progress every 30 seconds. Look for resources that are not synced or not healthy. Each update lists up to ten resources. For example, a bound volume can be healthy while its configuration still differs:

```text
Waiting for argocd/my-app: sync=OutOfSync health=Healthy operation=Succeeded
  PersistentVolumeClaim/review/data: sync=OutOfSync health=Healthy
```

## Pass CI variables to a Helm chart

Use `$CI_COMMIT_SHA` for a normal placeholder. For a required value, use
`${REVIEW_API_KEY:?}` so the job stops if the variable is missing or empty.
Define `REVIEW_API_KEY` as a masked GitLab CI/CD variable, not in Git.
Both start and stop render the manifest, so both jobs need the variable.

Add the following block to the chart entry under `spec.sources` in the
manifest above. This example assumes the chart uses `image.tag` for the
image version and `secrets.apiKey` to populate a Kubernetes Secret.
Use the keys defined by your chart.

```yaml
helm:
  valuesObject:
    image:
      tag: "$CI_COMMIT_SHA"
    secrets:
      apiKey: "${REVIEW_API_KEY:?}"
```

**Application readers can see the expanded value.** GitLab masking targets job
logs, not the Argo CD Application. Use this example only for trusted
reviews with a single-line token safe inside YAML double quotes.
Substitution does not escape YAML. If readers must not see the value,
reference an existing Kubernetes Secret by name where the chart supports it.

Neither job uploads the manifest as an artifact.

## Argo CD account

Create a dedicated Argo CD local account for GitLab CI and allow it to read, sync, and delete the review Applications.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-cm
  namespace: argocd
data:
  accounts.gitlab-review: apiKey
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: argocd-rbac-cm
  namespace: argocd
data:
  policy.csv: |
    p, role:gitlab-review, applications, get, default/my-app-*, allow
    p, role:gitlab-review, applications, create, default/my-app-*, allow
    p, role:gitlab-review, applications, update, default/my-app-*, allow
    p, role:gitlab-review, applications, sync, default/my-app-*, allow
    p, role:gitlab-review, applications, delete, default/my-app-*, allow
    g, gitlab-review, role:gitlab-review
```

### Claim a token

* Login to the application controller

```bash
kubectl exec -it pod/argocd-application-controller-0 -n argocd -- bash
```

* Connect to the Argo CD server

```bash
argocd login --core
```

* Generate a token

```bash
argocd account generate-token --account gitlab-review
```

* Store the token as the masked CI/CD variable `ARGOCD_AUTH_TOKEN`:

## Recover an abandoned Application on the next start

Ownership checks run automatically. To reclaim an old Application on the
next start, use a stable Application name and a stable GitLab environment
name (the start and stop resource group).
Use separate slots for different merge requests and for the default
branch. All writers for the Application must use that same lock.
The Argo CD token must be able to read the exact Application and distinguish
a missing Application from denied access.

The component records the owner on the Application. Before replacing it,
start checks that the previous pipeline was canceled or failed and has no
live jobs or downstream triggers. It checks the Application identity again
before cascading deletion. Stop refuses to delete an Application now owned
by a replacement. The destination namespace itself is never deleted.
Existing, unmarked Applications are not reclaimed. If no replacement starts,
this mode does not provide independent cleanup.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>environment</td><td>GitLab environment prefix.</td><td>int</td><td>string</td></tr>
<tr><td>environment-identifier</td><td>GitLab environment suffix like `/$CI_PIPELINE_IID-$CI_COMMIT_SHORT_SHA`. CI variables are expanded before use.</td><td></td><td>string</td></tr>
<tr><td>insecure</td><td>Skip Argo CD server TLS certificate verification.</td><td>false</td><td>boolean</td></tr>
<tr><td>manifest</td><td>Argo CD Application manifest. Variables are expanded before applying.</td><td>apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: "$CI_PROJECT_PATH_SLUG-$CI_PIPELINE_IID-$CI_COMMIT_SHORT_SHA"
  namespace: argocd
  labels:
    app.kubernetes.io/managed-by: gitlab-ci
    app.kubernetes.io/part-of: "$CI_PROJECT_PATH_SLUG"
spec:
  project: default
  sources:
    - repoURL: "$CI_PROJECT_URL.git"
      targetRevision: "$CI_COMMIT_SHA"
      path: chart
  destination:
    server: "https://kubernetes.default.svc"
    namespace: "$CI_ENVIRONMENT_SLUG"
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=false
</td><td>string</td></tr>
<tr><td>name</td><td>The name prefix for review start and stop jobs.</td><td>review-argocd</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that the start job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>needs-stop</td><td>Deprecated. Omit this input to wait for all ordinary stages before cleanup.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The rules to determine when to run the review process.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE != \"schedule\" &amp;&amp; $CI_COMMIT_TAG !~ $CI_PATTERN_SEMVER"&#125;]</td><td>array</td></tr>
<tr><td>server</td><td>Argo CD API server. Defaults to ARGOCD_SERVER when unset.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>Pipeline stage for the start job.</td><td>test</td><td>string</td></tr>
<tr><td>timeout</td><td>Timeout while waiting for the Argo CD Application to sync and become healthy.</td><td>15m</td><td>string</td></tr>
<tr><td>token-variable</td><td>Environment variable that contains an Argo CD auth token.</td><td>ARGOCD_AUTH_TOKEN</td><td>string</td></tr>
<tr><td>url-script</td><td>Optional executable script that prints the review URL after sync.</td><td>scripts/review-argocd-url.sh</td><td>string</td></tr>
<tr><td>wait-enabled</td><td>Wait for the Argo CD Application to sync and become healthy.</td><td>true</td><td>boolean</td></tr>
</table>
