---
title: Ansible collection component
tags:
  - ansible
hide_title: true
---

# Ansible collection component

Use `ansible-collection` to lint a collection from source and build a tarball when you need one. Linting does not need a tarball. Building does not by itself prove the archive contains every file users need.

## Lint merge requests and build on packaging changes

Set `path` to the directory containing `galaxy.yml`. For example, this pipeline lints every merge request, but builds only when the merge request changes the collection metadata or when a release tag is pushed. Add other packaging inputs to `changes` if your collection uses them.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/ansible-collection@stable
    inputs:
      name: acme.platform
      path: collections/acme/platform
      rules:
        - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
        - if: '$CI_COMMIT_TAG'
      build-rules:
        - if: '$CI_COMMIT_TAG'
        - if: '$CI_PIPELINE_SOURCE == "merge_request_event"'
          changes:
            - collections/acme/platform/galaxy.yml
        - when: never
```

On a packaging merge request, download the artifacts from `build:collection:acme.platform`. After extracting the job artifacts, list the contents of the Galaxy tarball:

```sh
tar -tzf release/ansible-collections/galaxy/*.tar.gz
```

Check that a required role or plugin is present and that files excluded by `build_ignore` are absent. This pipeline does not publish on merge requests. On a release tag, it publishes the built tarball to Galaxy and the GitLab generic package registry.

## Rule order and defaults

- `rules` selects when lint runs. By default, lint runs on non-scheduled pipelines.
- The build job evaluates `build-rules` first, then falls back to `rules` if nothing matches. By default it excludes merge request and scheduled pipelines, including child pipelines of merge requests. Supply your own rules to opt in to packaging changes, and end with `when: never` to disable fallback in other pipelines.
- `publish-rules` selects when publish and verify run. The default is tag pipelines only. Include lint wherever you include build, and build wherever you include publish: each job requires its predecessor.
- Merge request and scheduled builds produce only the Galaxy tarball. Outside those pipelines, a successful build also uploads and verifies a commit-versioned snapshot in the GitLab generic package registry.

## Publish and verify a release

Use a collection-compatible semantic version for the tag. Before pushing it, store a Galaxy API token with publish permission in a masked `GALAXY_TOKEN` CI/CD variable. To use a different variable, set `galaxy-token` to its **name**, not its value. Use `server` to select another Galaxy-compatible API endpoint.

The verification job installs the exact published version from Galaxy. If the version is not yet visible, the job waits and retries up to four times without republishing. Other installation failures still fail the job.

For Molecule tests, add the `ansible-molecule` or `review-molecule` component separately.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>build-rules</td><td>Build-only rules evaluated before rules. Defaults to no build on merge requests or schedules.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\" || $CI_MERGE_REQUEST_IID || $CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;]</td><td>array</td></tr>
<tr><td>galaxy-token</td><td>CI/CD variable name containing the Galaxy API token.</td><td>GALAXY_TOKEN</td><td>string</td></tr>
<tr><td>image</td><td>Ansible EE image to use</td><td>$&#123;CI_TOOLS_REPO&#125;/ansible-ee:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>name</td><td>Name for the collection pipeline jobs.</td><td>xrow.common</td><td>string</td></tr>
<tr><td>needs</td><td>Additional jobs that the collection build depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the Ansible collection directory that contains galaxy.yml.</td><td>.</td><td>string</td></tr>
<tr><td>publish-rules</td><td>Rules for publishing to Galaxy. Defaults to tag-only publishing.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules for linting and building the collection.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>server</td><td>Galaxy API server used for publishing and verification.</td><td>https://galaxy.ansible.com</td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage for the build job.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that these jobs depend on.</td><td>[]</td><td>array</td></tr>
</table>
