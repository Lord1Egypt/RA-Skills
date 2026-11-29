---
title: GIT Mirror component
hide_title: true
---

# GIT Mirror component

Makes a bare clone and mirrors the result to the destination. Can allow customization during mirroring.

For token-based authentication, [configure `GITLAB_TOKEN` with a group service account](https://ci-tools.xrow.de/gitlab-token/).

## Variables

| Name | required | type | Hints |
| --- | --- | --- | --- |
| GITLAB_TOKEN | optional | string | Is a GitLab Token |
| GIT_SSH_KEY | optional | file | Is a SSH Key. Use when there is no token |

## Setup

## Choice 1: Use GitLab Token

* Add the CI Variable `GITLAB_TOKEN` as string with the access token to the destination repository.

## Choice 2: Use SSH Key

* Setup a [Deploy Key](https://docs.gitlab.com/ee/ssh/#deploy-keys) with access to the destination repository.
* Add the CI Variable `GIT_SSH_KEY` as file with the access key to the destination repository.

## Usage

* Create GitLab pipeline file `.gitlab-ci.yml`:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/git-mirror@stable
  inputs:
    source: https://gitlab.com/xrow-public/ci-tools.git
    destination: git@git.example.com:xrow-public/ci-tools.git
```

## Generate a GitLab SSH Key

`GIT_SSH_KEY` is a variable that can be used in pipelines with certain components to authenticate with GitLab using SSH keys for git operations.

To generate a GitLab SSH key, you can follow these steps:

* Execute the following command in your terminal to generate a new SSH key pair:

```bash
tmp_dir=$(mktemp -d)
ssh-keygen -t ed25519 -f $tmp_dir/your-key-filename -C "gitlab-deployment-key" -N ""
echo "Public Deployment key:"
cat $tmp_dir/your-key-filename.pub
echo "Private Deployment key:"
cat $tmp_dir/your-key-filename
```

* Create a variable `GIT_SSH_KEY` of type file in your GitLab project and paste the private key content into it. Make sure to mark it as a file variable.
* Add the public key as a [deploy key](https://docs.gitlab.com/user/project/deploy_keys/) in your GitLab repository with write access.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>custom-script</td><td>Custom script to run in addition to the default mirroring script.</td><td></td><td>string</td></tr>
<tr><td>destination</td><td>The destination repository to mirror to like git@git.example.com:xrow-public/ci-tools.git.</td><td></td><td>string</td></tr>
<tr><td>git-token</td><td>The token to be used. Provide the variable name.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
<tr><td>name</td><td></td><td>git</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH &amp;&amp; ( $CI_PIPELINE_SOURCE == \"push\" || $CI_PIPELINE_SOURCE == \"web\" || $CI_PIPELINE_SOURCE == \"schedule\" )","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>source</td><td>The source repository to mirror. Like https://gitlab.com/xrow-public/ci-tools.git</td><td></td><td>string</td></tr>
<tr><td>ssh-private-key</td><td>The ssh key to be used. Provide the variable name as file.</td><td>GIT_SSH_KEY</td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>deploy</td><td>string</td></tr>
</table>
