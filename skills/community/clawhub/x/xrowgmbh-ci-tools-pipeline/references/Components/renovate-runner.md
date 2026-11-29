---
title: Renovate component
tags:
  - renovate
hide_title: true
---

# Renovate component

Renovate is a tool to automate dependency updates. This component allows you to run Renovate in a GitLab CI pipeline and update dependencies in your projects.

Also see [lint-renovate](https://gitlab.com/xrow-public/ci-tools/-/wikis/Components/lint-renovate)

Use the shared Renovate administrator model by default. See [group service account setup and the isolated group runner option](https://ci-tools.xrow.de/gitlab-token/#renovate-account-model).

## Concept

### Security Model

```mermaid
    C4Context
      title Renovate security model
      Enterprise_Boundary(company, "Company") {
        Person(renovate-owner, "Renovate Admin")
        Person(owner, "Project or Group Owner")

        System_Boundary(gitlab, "GitLab") {
          System_Boundary(b1, "Group Admin") {
            System(project-renovate, "Project Renovate", "Renovate project")
            System(renovate-bot, "Renovate Bot")
          }
          System_Boundary(b2, "Group A") {
            System(group-a, "Group A", "A root group")
            System(project-a, "Project A", "A project")
          }
        }
        System_Boundary(registries, "Artefact Registries") {
          System(r1, "Private OCI Registry")
          System(r2, "Private Package Registry")
        }
        Rel(renovate-bot, r1, "reads")
        Rel(renovate-bot, r2, "reads")
        Rel(renovate-bot, project-renovate, , "has Token")
        Rel(owner, renovate-bot, "assigns role Developer")
        Rel(renovate-bot, group-a,  "is Developer of")
        Rel(renovate-owner, renovate-bot, "Creates")
        Rel(group-a, project-a, "namespace of")
        Rel(owner, group-a, "owner of")
        Rel(renovate-owner, project-renovate, "owner of")
        Rel(project-renovate, project-a, "manages dependencies")
      }
```

### Variables

| Name | required | Hints |
| --- | --- | --- |
| GITLAB_TOKEN | yes | [Permissions](https://docs.renovatebot.com/modules/platform/gitlab/) `api`, `read_api`, `read_registry` |
| GITHUB_TOKEN | optional | deprecated, see below |
| RENOVATE_GIT_PRIVATE_KEY | optional | SSH or PGP private key used by Renovate to sign Git commits. The component can bootstrap an SSH signing key when this is missing. |
| RENOVATE_NODE_ARGS | optional | Custom configuration for the NodeJS process Renovate runs in, see [Configure memory usage](#configure-memory-usage) below |
| CI_RENOVATE_CONFIG | optional | Shared Renovate configuration used when the repository has no config file and the component `config` input is empty. |

### Setup

* Create or reuse the service account called `renovate`
* Create a repository called `renovate-runner`
* Populate variable GITLAB_TOKEN with a token of `renovate`
* Create the pipeline configuration for the repository `renovate-runner`
* Create the pipeline schedule e.g. once a day starting after `0:00` for the repository `renovate-runner`. The schedule must match the [renovate presets-schedule](https://docs.renovatebot.com/presets-schedule/#scheduleweekends).

### Verified commits

The component enables Renovate commit signing by default. When `RENOVATE_GIT_PRIVATE_KEY` contains an SSH
private key, the job derives its public key and checks the authenticated GitLab user's SSH keys. The job adds
the public key with signing scope when it is missing. It stops before Renovate runs when the private key is
invalid, the matching key has authentication-only scope, or the GitLab API cannot verify or register the key.
PGP private keys are passed directly to Renovate.

When `RENOVATE_GIT_PRIVATE_KEY` is missing and `verified-commits` is enabled, the job generates an Ed25519 SSH
signing key, adds the public key to the authenticated GitLab user with signing scope, stores the private key in
the runner project variable `RENOVATE_GIT_PRIVATE_KEY`, and exports it for the current run.

The bootstrap requires the `GITLAB_TOKEN`/`RENOVATE_TOKEN` user to have permission to add SSH keys to its own
account and create or update CI/CD variables in the runner project. The job stops if it cannot register the
public key. A failure to persist a newly generated private key logs a warning, but the current job still uses
that key. To manage the signing key yourself, create `RENOVATE_GIT_PRIVATE_KEY` before the first run. To disable
automatic setup and key validation:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      verified-commits: false
```

```yaml
spec:
  inputs:
    extra-flags:
      description: 'Extra flags to pass to renovate. --autodiscover-filter="xrow-public/example-project" or --autodiscover-namespaces="xrow-public,xrow-shared"'
      default: ""
      type: string
    log-level:
      default: info
      type: string
      options: [debug, info, warn, error, fatal]
    cache:
      default: enabled
      type: string
      options: [enabled, disabled, reset]
---

include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      onboarding-config: '{"$$schema": "https://docs.renovatebot.com/renovate-schema.json", "extends": ["local>mygroup/renovate-config"] }'
      extra-flags: '$[[ inputs.extra-flags ]]'
      log-level: '$[[ inputs.log-level ]]'
      repository-cache: $[[ inputs.cache ]]

```

or

```yaml
...
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      ...
      extra-flags: "--autodiscover-namespaces=mygroup/*"
```

* Create a repository called `renovate-config` with presets according to the [documentation](https://docs.renovatebot.com/config-presets/).

### Shared runner configuration

Set `CI_RENOVATE_CONFIG` as a CI/CD variable on the runner project, its parent group, or the GitLab
instance to provide the same self-hosted Renovate configuration to multiple runner pipelines. The value
must be valid content for the file selected by the `config-file` input, which defaults to `config.js`.
For example:

```javascript
module.exports = {
  extends: ["local>mygroup/renovate-config"],
};
```

The component selects the configuration in this order:

1. The config file already present in the repository.
2. The component's `config` input.
3. The `CI_RENOVATE_CONFIG` CI/CD variable.
4. The component's default configuration.

Use the component's `config` input for a runner-specific override. Keep credentials in separate masked
CI/CD variables and reference them through `process.env` instead of placing secrets directly in
`CI_RENOVATE_CONFIG`, because the generated configuration is printed in the job log.

## `renovate-config` example

You can see [renovate-config](https://gitlab.com/xrow-public/renovate-config) as an example.

The basic renovate workflow of [renovate-config](https://gitlab.com/xrow-public/renovate-config)

* Do not interfere when developers work.
* Renovate will run once a day.
* Renovate will try to merge minor and patch updates on weekends.
* Accept major updates via the dependency dashboard in your project.

## Project onboarding

* Add the `renovate` bot as a maintainer to the root groups. If you want to exclude `renovate` from `automerge`, degrade it to the role developer.
* In GitLab enable Merge checks, ensure "Pipelines must succeed" is checked.
* Configure a `renovate.json` in your project root or accept the onboarding ticket. Each new project will have an onboarding merge request `Configure Renovate`.

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": [
    "gitlab>xrow-public/renovate-config"
  ]
}
```

* The setup is now complete and you will receive a `Dependency Dashboard` and updates from the `renovate` bot.
* Set your `.gitattributes` to define [collapse behavior](https://docs.gitlab.com/user/project/merge_requests/changes/#configure-collapse-behavior-for-a-file-type).

```bash
# Do not collapse package-lock.json
package-lock.json text=auto eol=lf -gitlab-generated
```

### Upgrading arbitrary software dependencies

The [renovate-config](https://gitlab.com/xrow-public/renovate-config) includes some rules for upgrading arbitrary software dependencies. Here are examples on how to use them.

Containerfile example:

```yaml
# renovate: datasource=gitlab-releases depName=gitlab-org/cli
ARG GLAB_VERSION=1.82.0
RUN dnf install -y https://gitlab.com/gitlab-org/cli/-/releases/v${GLAB_VERSION}/downloads/glab_${GLAB_VERSION}_linux_amd64.rpm
```

GitLab CI example:

```yaml
# renovate: datasource=gitlab-releases depName=gitlab-org/cli
variables:
  GLAB_VERSION: 1.82.0
```

### Helm repository example

For projects using the shared `xrow-public/renovate-config` preset, annotate a
chart version in `.gitlab-ci.yml` with the chart name and Helm repository URL.
The job needs Helm installed and a Kubernetes context configured.

```yaml
variables:
  # renovate: datasource=helm depName=trivy-operator registryUrl=https://aquasecurity.github.io/helm-charts/
  TRIVY_OPERATOR_CHART_VERSION: "0.38.1"

deploy-trivy-operator:
  script:
    - helm repo add trivy-operator https://aquasecurity.github.io/helm-charts/
    - helm repo update trivy-operator
    - helm install my-trivy-operator trivy-operator/trivy-operator --version "$TRIVY_OPERATOR_CHART_VERSION"
```

Renovate reads chart versions from the repository's `index.yaml`, independently
of GitHub release tags and the chart's application version. Use the chart name
as `depName`, without the local Helm repository alias. When specifying an
optional `versioning`, put it before `registryUrl`.

## Project offboarding

* Remove the `renovate` bot from your group or project.

## Configure access to GitHub dependencies

* Add variable `GITHUB_TOKEN`

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      host-rules:
      ...
      - matchHost: github.com
        token: "${GITHUB_TOKEN}"
```

## Configure access to your private registry

* Add variable `MY_REGISTRY_USERNAME`
* Add variable `MY_REGISTRY_PASSWORD`

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      host-rules:
      ...
      - matchHost: registry.example.com
        username: "${MY_REGISTRY_USERNAME}"
        password: "${MY_REGISTRY_PASSWORD}"
      - matchHost: registry.redhat.io
        username: "${MY_REDHAT_USERNAME}"
        password: "${MY_REDHAT_PASSWORD}"
```

Example: Configure permission a Harbor read all user.

Add the following permissions for all projects:

* Artifact: List, Read
* Repository: List, Pull, Read
* Tag: List

## Container registries with many tags

The component fetches up to 100 pages of container tags by default. This exceeds the Renovate
default because registries such as the Red Hat Ecosystem Catalog can expose thousands of tags while
limiting each response page. Set `docker-max-pages` if a registry needs a different limit:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/renovate-runner@stable
    inputs:
      docker-max-pages: 150
```

## GitLab package registry access

The default Renovate configuration authenticates against the current GitLab instance for the
package registry types commonly hosted by GitLab. The component configures host rules for the
GitLab platform, container registry, and package registry access for Maven, `npm`, NuGet, PyPI,
Helm, Terraform modules, Ruby gems, and Go packages automatically. Use `host-rules` only when a project needs
different credentials or an additional external registry.

The component resolves the login of the user represented by `GITLAB_TOKEN`, `RENOVATE_TOKEN`, or
`CI_JOB_TOKEN` through the GitLab API, exports it as `CI_RENOVATE_USER_LOGIN`, and uses that login for
the built-in NuGet and container registry host rules.

## Configure memory usage

Sometimes Renovate fails with 'Out of Memory' errors. For example, see [Renovate OOM issues on Kubernetes](https://github.com/renovatebot/renovate/discussions/37835). When this happens, provide more memory with the following at the beginning of your pipeline configuration:

```yaml
variables:
  RENOVATE_NODE_ARGS: "--max-old-space-size=4096"
  KUBERNETES_MEMORY_REQUEST: "4Gi"
  KUBERNETES_MEMORY_LIMIT: "8Gi"
```

Optimize the values according to your needs. The CI/CD variables `KUBERNETES_MEMORY_REQUEST` and `KUBERNETES_MEMORY_LIMIT` are a standard way to [overwrite container resources](https://docs.gitlab.com/runner/executors/kubernetes/#overwrite-container-resources) in the GitLab runner.

## Configuring renovate for projects by example

### Usage in projects with Helm charts

We assume that your project does not contain Helm subchart archives. If it does,
you must enable the [helmUpdateSubChartArchives](https://docs.renovatebot.com/modules/manager/helmv3/#subchart-archives)
feature to ensure these are kept up to date.

To let Renovate update a chart's `appVersion`, add a dependency annotation
immediately before the key:

```yaml
# renovate: datasource=docker depName=docker.io/library/alpine
appVersion: "3.20.0"
```

Add `versioning=<strategy>` to the annotation when the dependency does not use
the default `semver-coerced` versioning strategy.

### Local debugging of renovate

```bash
npm i -g renovate
export LOG_LEVEL=debug
export RENOVATE_GITHUB_COM_TOKEN='XXX'
npx renovate --platform=local --repository-cache=reset
```

## Debug renovate

* Look in the pipeline runs of the runner project.
* Look at the dashboard of your renovated project, see the open PRs and the dependency status.
* Turn on the debug flag

## Registry authentication

For private job images and OCI client credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>autodiscover</td><td>Whether to enable autodiscovery for Renovate</td><td>true</td><td>string</td></tr>
<tr><td>ca-certs-path</td><td>The path to the CA certificates file</td><td></td><td>string</td></tr>
<tr><td>config</td><td>Configuration to configure Renovate</td><td></td><td>string</td></tr>
<tr><td>config-file</td><td>Path to the configuration file for Renovate</td><td>config.js</td><td>string</td></tr>
<tr><td>docker-max-pages</td><td>Maximum number of tag pages Renovate fetches from a container registry</td><td>100</td><td>number</td></tr>
<tr><td>extra-flags</td><td>Extra flags to pass to Renovate such as --autodiscover-filter=group/* or --autodiscover-namespaces=group1,group2</td><td></td><td>string</td></tr>
<tr><td>host-rules</td><td>Global host rules to configure Renovate for private registries</td><td>[]</td><td>array</td></tr>
<tr><td>ignore-pr-author</td><td>Whether to ignore the author of the pull request</td><td>false</td><td>boolean</td></tr>
<tr><td>log-file-level</td><td>The log level to use for Renovate in the log file</td><td>debug</td><td>string</td></tr>
<tr><td>log-level</td><td>The log level to use for Renovate</td><td>info</td><td>string</td></tr>
<tr><td>name</td><td>The name of the job to create</td><td>renovate</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>onboarding-config</td><td>Contents of the Renovate onboarding configuration file</td><td>&#123;"$$schema": "https://docs.renovatebot.com/renovate-schema.json", "extends": ["config:recommended"] &#125;</td><td>string</td></tr>
<tr><td>repository-cache</td><td>Decide if Renovate uses a JSON cache to speed up extractions. See https://docs.renovatebot.com/self-hosted-configuration/#repositorycache</td><td>disabled</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"($CI_PIPELINE_SOURCE == \"web\" || $CI_PIPELINE_SOURCE == \"schedule\")","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage to run the job in</td><td>build</td><td>string</td></tr>
<tr><td>timeout</td><td>Timeout for the Renovate job</td><td>2h</td><td>string</td></tr>
<tr><td>verified-commits</td><td>Validate a configured signing key or bootstrap Renovate SSH commit signing when RENOVATE_GIT_PRIVATE_KEY is not set</td><td>true</td><td>boolean</td></tr>
</table>
