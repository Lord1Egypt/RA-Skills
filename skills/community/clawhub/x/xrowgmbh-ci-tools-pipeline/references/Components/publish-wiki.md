# Publish wiki component

This pipeline pushes project's markdown files into the wiki repository for documentation purposes.

Relative links to Markdown pages are rewritten for GitLab Wiki page URLs. For example, `[my page](./my-page.md)` becomes `[my page](./my-page)`, with anchors and query strings preserved.

## Variables

| Name | required | Hints |
| --- | --- | --- |
| GITLAB_TOKEN | no | Personal access token of a [group service account](https://ci-tools.xrow.de/gitlab-token/). |

Limitations of `CI_JOB_TOKEN`:

* [`CI_JOB_TOKEN`](https://github.com/semantic-release/gitlab?tab=readme-ov-file#using-a-ci-job-token) can't push to the wiki repository.

### Setup

* Create a new folder `docs`
* Create [Markdown](https://docs.gitlab.com/user/markdown) files in the folder `docs`
* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/publish-wiki@stable
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>dependencies</td><td>The dependencies that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>name</td><td>Name of the job</td><td>wiki</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Path to the documentation files</td><td>docs</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$GITLAB_TOKEN == null || $GITLAB_TOKEN == \"\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage to run the job in</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
