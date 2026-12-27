---
tags:
  - review
---

# Review

Runs project-owned scripts to create and stop a GitLab review environment.

Use this component when the application already has executable start and stop scripts in the repository. The component wires those scripts into GitLab environments, adds `on_stop`, and keeps both jobs on the same `resource_group` so start and stop actions do not overlap.

## Basic review app

Create executable scripts in the application repository:

```sh
mkdir -p scripts
cat > scripts/start-review.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail

kubectl create namespace "$CI_ENVIRONMENT_SLUG" --dry-run=client -o yaml | kubectl apply -f -
kubectl config set-context --current --namespace="$CI_ENVIRONMENT_SLUG"
helm upgrade "$CI_PROJECT_NAME" chart --install --wait --timeout "${HELM_TIMEOUT:-10m}"

host="${CI_ENVIRONMENT_SLUG}.apps.example.com"
printf 'CI_ENVIRONMENT_HOST=%s\n' "$host" > review.env
SH

cat > scripts/stop-review.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail

kubectl config set-context --current --namespace="$CI_ENVIRONMENT_SLUG"
helm uninstall "$CI_PROJECT_NAME" --wait --ignore-not-found || true
kubectl delete namespace "$CI_ENVIRONMENT_SLUG" --wait=false --ignore-not-found=true
SH

chmod +x scripts/start-review.sh scripts/stop-review.sh
```

Then include the component:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/review@$CI_COMMIT_SHA
    inputs:
      environment: review
      review-subdomain: apps.example.com
      review-start-script: scripts/start-review.sh
      review-stop-script: scripts/stop-review.sh
```

The start script can write `CI_ENVIRONMENT_HOST=<hostname>` to `review.env` when the hostname is discovered at runtime. If it does not, the environment URL uses `review-domain`.

## Waiting for tests before stop

The stop job runs in GitLab's built-in `.post` stage after all ordinary
stages, even if a test fails. Put tests in an earlier stage because jobs in
`.post` can run in parallel. Custom `rules` still control when the jobs run.

**Deprecated:** Remove `needs-stop` to use stage ordering. A nonempty list
still lets cleanup start as soon as the start job and the listed jobs finish,
and adds a non-blocking deprecation warning. An empty list adds no warning.

## Custom image and dependencies

Use `needs-start` to fetch build artifacts and `image` when the review scripts need project-specific tooling:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/review@$CI_COMMIT_SHA
    inputs:
      image: "$CI_REGISTRY_IMAGE/review-tools:$CI_COMMIT_SHA"
      needs-start:
        - job: build:application
          artifacts: true
```

## Script contract

The start script should:

- create or update the review application;
- write `review.env` when it computes a dynamic `CI_ENVIRONMENT_HOST`;
- exit non-zero when deployment fails.

The stop script should:

- remove the same resources created by the start script;
- tolerate already-removed resources;
- avoid deleting shared namespaces or shared infrastructure unless the start script created them for this review environment.

## Registry authentication

For private job images and OCI client credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>environment</td><td>GitLab environment prefix for the review application.</td><td>test</td><td>string</td></tr>
<tr><td>environment-identifier</td><td>GitLab environment suffix like `/$CI_PIPELINE_IID-$CI_COMMIT_SHORT_SHA`. CI variables are expanded before use.</td><td></td><td>string</td></tr>
<tr><td>image</td><td>Container image used to run the review scripts.</td><td>$&#123;CI_TOOLS_REPO&#125;/tools:main</td><td>string</td></tr>
<tr><td>name</td><td>Name of the review job. Used to name the start and stop jobs.</td><td>review</td><td>string</td></tr>
<tr><td>needs-start</td><td>Jobs that the start job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>needs-stop</td><td>Deprecated. Omit this input to wait for all ordinary stages before cleanup.</td><td>[]</td><td>array</td></tr>
<tr><td>review-context</td><td>Optional context value for project-owned review scripts.</td><td></td><td>string</td></tr>
<tr><td>review-domain</td><td>Domain name to use for access to the review application.</td><td>$CI_ENVIRONMENT_SLUG.$CI_REVIEW_SUBDOMAIN</td><td>string</td></tr>
<tr><td>review-start-script</td><td>Path to a script in the application that creates a review namespace and installs the application.</td><td>scripts/start-review.sh</td><td>string</td></tr>
<tr><td>review-stop-script</td><td>Path to a script in the application that destroys the review namespace and application.</td><td>scripts/stop-review.sh</td><td>string</td></tr>
<tr><td>review-subdomain</td><td>Subdomain name to create and access review applications.</td><td>apps.02.xrow.net</td><td>string</td></tr>
<tr><td>rules</td><td>The rules to determine when to run the review process.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG =~ $CI_PATTERN_SEMVER","when":"never"&#125;,&#123;"when":"always"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>Pipeline stage for the start job.</td><td>test</td><td>string</td></tr>
<tr><td>tag</td><td>Runner tag for review jobs.</td><td></td><td>string</td></tr>
<tr><td>timeout</td><td>Review job timeout and environment auto-stop interval.</td><td>2h</td><td>string</td></tr>
</table>
