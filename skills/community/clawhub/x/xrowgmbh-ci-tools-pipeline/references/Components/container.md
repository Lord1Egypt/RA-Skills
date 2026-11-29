---
title: Container component (deprecated)
tags:
  - oci
hide_title: true
---

# Container component (deprecated)

Use the [Buildah component](https://ci-tools.xrow.de/Components/buildah) for new
pipelines. `container` forwards its existing inputs to Buildah and emits a
deprecation warning. Existing job names and build/scan inputs remain available.
The legacy `runtime` input is accepted for configuration compatibility but no
longer selects a builder: both accepted values use Buildah.

Change the component reference from `/container@` to `/buildah@` and remove the
legacy `runtime` input. Keep `name` explicit: the old component defaults to the
project name, while Buildah defaults to `container`. Use a catalog version that
contains this migration. See the Buildah guide for usage, registry credentials,
build secrets, external sources, entitlement mounts, CA trust and build timeouts.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>args</td><td>Arguments to pass to the builder.</td><td></td><td>string</td></tr>
<tr><td>cache-enabled</td><td>Should registry-backed build cache be used?</td><td>false</td><td>boolean</td></tr>
<tr><td>containerfile-path</td><td>Alternate path to the Containerfile, if either Dockerfile or Containerfile in the conect directory.</td><td></td><td>string</td></tr>
<tr><td>dependencies</td><td>The dependencies that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>name</td><td>Name for the pipeline jobs and the container.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the directory containing Container sources / context.</td><td>.</td><td>string</td></tr>
<tr><td>registry</td><td>Registry to store container image releases in</td><td>$CI_REGISTRY</td><td>string</td></tr>
<tr><td>repository-path</td><td>Repository to store container image releases in</td><td>$CI_REGISTRY_PROJECT_PATH</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>runtime</td><td>Legacy input accepted for compatibility; all builds use Buildah.</td><td>podman</td><td>string</td></tr>
<tr><td>scanners</td><td>Scanners to use. none, vuln, license, secret, misconfig</td><td>["vuln","secret","license","misconfig"]</td><td>array</td></tr>
<tr><td>scanning-allow-failure</td><td>Should the pipeline fail if scanning the built container image fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>scanning-enabled</td><td>Should the built container image be scanned?</td><td>true</td><td>boolean</td></tr>
<tr><td>scanning-ignore-unfixed</td><td>Exclude vulnerabilities that do not have a fix available.</td><td>true</td><td>boolean</td></tr>
<tr><td>scanning-severity</td><td>What level of severity should cause scanning of the built container to fail?</td><td>CRITICAL</td><td>string</td></tr>
<tr><td>scanning-timeout</td><td>How long should the scanning process be allowed to run before timing out? Use format e.g. 5m0s</td><td>30m0s</td><td>string</td></tr>
<tr><td>secrets</td><td>Array of native build secret sources, each with a GitLab CI/CD variable name.</td><td>[]</td><td>array</td></tr>
<tr><td>signing-enabled</td><td>Should the built container image be signed?</td><td>true</td><td>boolean</td></tr>
<tr><td>source-repository</td><td>Optional git+https repository to clone; path and containerfile-path are relative to its root. Empty uses the job checkout.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>version</td><td>Internal version of the nested component to use.</td><td>main</td><td>string</td></tr>
</table>
