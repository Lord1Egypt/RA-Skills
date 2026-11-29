---
title: CODEOWNERS component
tags:
  - compliance
  - review
---

# CODEOWNERS

Ensure that a project has a valid `CODEOWNERS` file. By default, the
component creates the file or updates it when the configured content differs.
It then checks GitLab syntax, verifies that path patterns match tracked files,
and confirms that referenced users, groups, group aliases, and email addresses
are eligible for the project. Role owners (`@@developer`, `@@maintainer`, and
`@@owner`, including their plural forms) are checked for valid syntax only;
they do not require a current direct project member with that role. GitLab
resolves role-based ownership when it evaluates a merge request.

Store a token with `api` scope in a protected, masked CI/CD variable named
`GITLAB_TOKEN`. The token must be allowed to commit to the default branch and
read the project, its eligible users and groups, and member email addresses when
email owners are used.

The job reports errors but does not block the pipeline by default, as ownership
bootstrap is advisory. Set `allow-failure: false` to make it required. Errors
remain visible in the job log and as a pipeline warning; they are not discarded.

There is no automatic job-token fallback for API writes. GitLab job tokens do
not support creating repository files through the Files API. Git pushes using a
job token require an explicit project setting and appropriate branch permission;
they do not provide the API access needed for owner validation. Keep using the
configured API token rather than substituting `CI_JOB_TOKEN`.

## Add default ownership

Include the component in `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/codeowners@stable
```

The first default-branch pipeline writes this file to `CODEOWNERS`:

```codeowners
# Specify Code Owners, read more at https://docs.gitlab.com/user/project/codeowners/
[Default]
* @@maintainer @@owner
```

The API commit starts another default-branch pipeline. That pipeline finds the
same content and does not create another commit.

The default `ref` is `$CI_DEFAULT_BRANCH`, including in tag pipelines where
`CI_COMMIT_BRANCH` is empty. The job writes before validating the effective
content, even when the checkout predates the generated file. Set `ref` to another
branch or tag to validate it without writing to that ref.

## Configure ownership

Set `codeowners` to the complete file content. Set `path` to use
`docs/CODEOWNERS` or `.gitlab/CODEOWNERS` instead of the repository root.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/codeowners@stable
    inputs:
      codeowners: |
        /docs/ @documentation
        /src/ @application-team
      path: .gitlab/CODEOWNERS
```

The default `override: true` updates an existing file when it differs. Set
`override: false` to preserve existing content and only create a missing file.
The preserved file is still validated.

Set `token-variable` to use a differently named CI/CD variable. Set
`check-paths: false` when intentionally declaring ownership for files that do
not exist yet.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Report CODEOWNERS errors without blocking the pipeline.</td><td>true</td><td>boolean</td></tr>
<tr><td>check-paths</td><td>Require every non-exclusion CODEOWNERS path pattern to match a tracked file.</td><td>true</td><td>boolean</td></tr>
<tr><td>codeowners</td><td>CODEOWNERS file content written to the default branch.</td><td># Specify Code Owners, read more at https://docs.gitlab.com/user/project/codeowners/
[Default]
* @@maintainer @@owner
</td><td>string</td></tr>
<tr><td>name</td><td>Name of the CODEOWNERS job.</td><td>project</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs required before validation.</td><td>[]</td><td>array</td></tr>
<tr><td>override</td><td>Replace an existing CODEOWNERS file when its content differs.</td><td>true</td><td>boolean</td></tr>
<tr><td>path</td><td>Repository-relative CODEOWNERS path to ensure and validate.</td><td>CODEOWNERS</td><td>string</td></tr>
<tr><td>ref</td><td>Repository branch or tag containing the CODEOWNERS file.</td><td>$CI_DEFAULT_BRANCH</td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when CODEOWNERS validation runs.</td><td>[&#123;"if":"$CI_COMMIT_REF_PROTECTED == \"true\"","when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>Stage where CODEOWNERS validation runs.</td><td>lint</td><td>string</td></tr>
<tr><td>tags</td><td>Runner tags for the validation job.</td><td>[]</td><td>array</td></tr>
<tr><td>timeout</td><td>GitLab API timeout in seconds.</td><td>30</td><td>number</td></tr>
<tr><td>token-variable</td><td>Protected CI/CD variable containing a GitLab token with api scope.</td><td>GITLAB_TOKEN</td><td>string</td></tr>
</table>
