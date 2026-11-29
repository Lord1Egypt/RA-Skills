---
title: S2I component
hide_title: true
---

# S2I component

## Understanding S2I pipelines

S2I is a process to build images from source code.

### Example Overview of a S2I Pipeline

The pipeline will iterate through the stages in GitLab and stop execution on error.

![Example Flow for a S2I Pipeline](./../images/s2i-pipeline.png "Example Flow for a S2I Pipeline").

### How a pipeline uses S2I Builds

* [General documentation](https://docs.openshift.com/container-platform/4.10/openshift_images/using_images/using-s21-images.html)
* [Specific documentation for PHP](https://github.com/sclorg/s2i-php-container)

![S2I Build](./../images/s2i.png "S2I Build").

S2I Introduction Video

[![Introduction Video S2I](https://img.youtube.com/vi/flI6zx9wH6M/0.jpg)](https://www.youtube.com/watch?v=flI6zx9wH6M)

## Usage

* Create a new project with a node source code in the root.
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/s2i@stable
  inputs:
    name: myapplication
    type: nodejs
    image: registry.access.redhat.com/ubi10/nodejs-22:10.0-1761020302
    path: .
```

## Registry authentication

For private job images and OCI client credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>args</td><td></td><td></td><td>string</td></tr>
<tr><td>containerfile-path</td><td>Alternate path to the Containerfile, if either Dockerfile or Containerfile in the conect directory.</td><td></td><td>string</td></tr>
<tr><td>dependencies</td><td>The dependencies that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>export-enabled</td><td>Should the source code in the working dir be exported as artifacts?</td><td>false</td><td>string</td></tr>
<tr><td>export-source-path</td><td>Export source path inside the container, if export-enabled is true.</td><td>/opt/app-root/src</td><td>string</td></tr>
<tr><td>image</td><td>Base container image from the Red Hat image catalog to use as S2I builder image.</td><td></td><td>string</td></tr>
<tr><td>name</td><td></td><td>container</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the directory containing Container sources / context.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>scanners</td><td>Scanners to use. none, vuln, license, secret, misconfig</td><td>["vuln","secret","license","misconfig"]</td><td>array</td></tr>
<tr><td>scanning-allow-failure</td><td>Should the pipeline fail if scanning the built container image fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>scanning-enabled</td><td>Should the built container image be scanned?</td><td>true</td><td>boolean</td></tr>
<tr><td>scanning-severity</td><td>What level of severity should cause scanning of the built container to fail?</td><td>CRITICAL</td><td>string</td></tr>
<tr><td>scanning-timeout</td><td>How long should the scanning process be allowed to run before timing out? Use format e.g. 5m0s</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>type</td><td></td><td>nodejs</td><td>string</td></tr>
<tr><td>version</td><td>Internal version of the nested component to use.</td><td>main</td><td>string</td></tr>
</table>
