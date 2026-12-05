---
title: Ansible collection component
tags:
  - ansible
hide_title: true
---

# Ansible collection component

Build, lint, and publish an Ansible collection with the `ansible-collection` component.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/ansible-collection@stable
    inputs:
      name: acme.platform
      path: collections/acme/platform
```

The component expects `path` to contain the collection `galaxy.yml`. It creates a lint job, then the build job builds the Galaxy collection artifact into `release/ansible-collections/galaxy`, builds a local-registry artifact into `release/ansible-collections/local`, publishes that local artifact to the GitLab package registry, and stores metadata artifacts with the namespace, name, and version used by publish and verify jobs.

Use the `ansible-molecule` or `review-molecule` component separately when the
collection also needs Molecule tests.

Every successful build publishes the local-registry artifact to the GitLab generic package registry with version `0.0.0+$CI_COMMIT_SHA`, then downloads the package and compares it with the built artifact. This gives each commit an immutable, verified internal package even when tag pipelines publish a semantic release version to Galaxy.

Publishing is tag-only by default and requires a Galaxy API token. Store `GALAXY_TOKEN` as a masked CI/CD variable with permission to publish to the configured Galaxy server, or set `galaxy-token` to the name of another CI/CD variable. If you override `publish-rules` so that publishing runs in other pipelines, the publish job still fails when the configured token variable is not available.

The verification job installs the exact published version from Galaxy. If the
version is not yet visible, the job waits and retries up to four times without
republishing. Other installation failures still fail the job.

Use `server` to publish and verify against another Galaxy-compatible API endpoint. Use `rules`, `publish-rules`, `galaxy-token`, `needs`, `tags`, and `stage` to adapt the generated jobs to the project pipeline.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>galaxy-token</td><td>CI/CD variable name containing the Galaxy API token.</td><td>GALAXY_TOKEN</td><td>string</td></tr>
<tr><td>image</td><td>Ansible EE image to use</td><td>$&#123;CI_TOOLS_REPO&#125;/ansible-ee:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>name</td><td>Name for the collection pipeline jobs.</td><td>xrow.common</td><td>string</td></tr>
<tr><td>needs</td><td>Additional jobs that the collection build depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the Ansible collection directory that contains galaxy.yml.</td><td>.</td><td>string</td></tr>
<tr><td>publish-rules</td><td>Rules for publishing to Galaxy. Defaults to tag-only publishing.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules for linting and building the collection.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>server</td><td>Galaxy API server used for publishing and verification.</td><td>https://galaxy.ansible.com</td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage for the build job.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that these jobs depend on.</td><td>[]</td><td>array</td></tr>
</table>
