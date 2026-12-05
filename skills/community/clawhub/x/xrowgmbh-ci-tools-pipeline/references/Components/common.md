---
title: Common component
tags:
  - standards
hide_title: true
---

# Common component

This component needs to be present in each pipeline.

Components that perform authenticated GitLab operations use `GITLAB_TOKEN`. [Configure it with a group service account](https://ci-tools.xrow.de/gitlab-token/) when one of those components is included.

When `GITLAB_TOKEN` is set, each job startup summary shows its GitLab username as `Token-User`. If GitLab cannot authenticate the token, the job prints a warning and continues without the username.

## External OCI registry credentials

Configure private job-image pulls and shared OCI client credentials with the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide. It covers additional registries, protected group images, credential precedence, and runtime logins.

Library initialization preserves a configured private `XDG_RUNTIME_DIR` and its contents, including an in-memory runtime. For shared writable storage such as `/dev/shm`, it creates a private child on the same storage without changing the supplied directory. When unset, it creates a private runtime directory under `/tmp`. Shell exit removes only the generated directory. Extracted libraries are not removed by runtime cleanup. Runtime storage is separate from cache and data storage. `TMPDIR` remains `/tmp` unless `XDG_DATA_HOME` is configured, in which case it uses `${XDG_DATA_HOME}/tmp`.

## Usage

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
```

## Common pipeline stages

The following stages are implemented by default:

| Name | Description |
| --- | --- |
| `.pre` | default reserved special stage that is executed before all other stages and is used by some helper tasks |
| `lint` | Linting stage for all linting jobs before build |
| `build` | Build stage for all software builds |
| `test` | Test stage to validate all software builds |
| `deploy` | Deploy stage to ship a build to environments |
| `release` | Release stage to publish software releases |
| `.post` | default post pipeline stage in GitLab used by some helper tasks |

## Automatic retries

Jobs retry transient runner, API, stuck-runner, and server-enforced timeout
failures up to two times. The retry conditions use GitLab's specific failure
reasons introduced in GitLab 19.0 instead of the deprecated
`stuck_or_timeout_failure` and `job_execution_timeout` aliases.

## Validation

When `validate-enabled` is `true`, the `.pre` validation job checks common project settings. If `KUBECONFIG` is set as a file variable or base64 text variable, the job also validates that the credentials can reach the Kubernetes API server and have the namespace permissions required by CI Tools. The Kubernetes check is skipped when `KUBECONFIG` is unset.

## Colored log messages

Use `ci_log "[info] Message"` to print the log-level prefix in blue while keeping
the message in the terminal's normal color. Warning and error log lines are
printed completely in yellow or red.

## npm package proxy

Set the common component input `npm-package-proxy` to route npm package installation through a registry proxy such as Nexus. Components that install npm packages use npm defaults when the input is empty. You can still set `CI_NPM_PACKAGE_PROXY` directly when a project does not include the common component.

## Load the library from a protected repository

A bootloader token is not required when loading the library with the default images in this library.

Set the global variable `CI_BOOTLOADER_TOKEN` in your GitLab instance when the
CI Tools repository is private. Alternatively, pass a different variable
through the common component's `bootloader-token` input. The component stages
that input through an internal variable so child pipelines do not create a
self-reference when the input uses `CI_BOOTLOADER_TOKEN`.

## Trust a private certificate authority

See [private CA trust](../configuration/private-ca.md) to configure `ca-bundle-variable` or
`ca-bundle-path`, run Node.js or Java directly in a job, and compare job
trust with trust inside a Buildah build.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>bootloader</td><td>The internal bootloader to load the CI library. See scripts/bootloader.sh for details.</td><td>IyEvYmluL2Jhc2gKCiMgZ2VuZXJhdGUgaGFzaCBhbmQgcmVwbGFjZSBpbiB0ZW1wbGF0ZS9jb21tb24vdGVtcGxhdGUueW1sCiMgY2F0IHNjcmlwdHMvYm9vdGxvYWRlci5zaCB8IGJhc2U2NCAtdyAwCiMgZGVidWcKIyBDSV9ERUJVR19UUkFDRT10cnVlIC4vc2NyaXB0cy9ib290bG9hZGVyLnNoCgpmdW5jdGlvbiBjaV9sb2coKSB7CiAgbG9jYWwgbWVzc2FnZT0iJCoiCiAgbG9jYWwgY29sb3JfcmVzZXQ9JCdcMDMzWzBtJwogIGxvY2FsIGNvbG9yX2JsdWU9JCdcMDMzWzM0bScKICBsb2NhbCBjb2xvcl9yZWQ9JCdcMDMzWzMxbScKICBsb2NhbCBjb2xvcl95ZWxsb3c9JCdcMDMzWzMzbScKCiAgY2FzZSAiJHttZXNzYWdlfSIgaW4KICAgIFxbaW5mb1xdKikgcHJpbnRmICclcyVzJXMlc1xuJyAiJHtjb2xvcl9ibHVlfSIgIiR7bWVzc2FnZSUlXSp9XSIgIiR7Y29sb3JfcmVzZXR9IiAiJHttZXNzYWdlIypdfSIgOzsKICAgIFxbd2FyblxdKikgcHJpbnRmICclcyVzJXNcbicgIiR7Y29sb3JfeWVsbG93fSIgIiR7bWVzc2FnZX0iICIke2NvbG9yX3Jlc2V0fSIgOzsKICAgIFxbZXJyb3JcXSopIHByaW50ZiAnJXMlcyVzXG4nICIke2NvbG9yX3JlZH0iICIke21lc3NhZ2V9IiAiJHtjb2xvcl9yZXNldH0iIDs7CiAgICAqKSBwcmludGYgJyVzXG4nICIke21lc3NhZ2V9IiA7OwogIGVzYWMKfQoKaWYgW1sgLXYgMSBdXTsgdGhlbgogIGV4cG9ydCBDSV9UT09MU19WRVJTSU9OPSIkezF9IgplbHNlCiAgZXhwb3J0IENJX1RPT0xTX1ZFUlNJT049IiR7Q0lfVE9PTFNfVkVSU0lPTjotbWFpbn0iCmZpCgppZiBbWyAke0NJX0RFQlVHX1RSQUNFOi1mYWxzZX0gPT0gInRydWUiIF1dOyB0aGVuCiAgc2V0IC14CiAgc2V0IC1vIHBpcGVmYWlsCmZpCgpmdW5jdGlvbiBjaV9sb2FkX2xpYiB7CiAgbG9jYWwgYXJjaGl2ZQoKICBpZiBbWyAtbiAiJHtDSV9DQV9CVU5ETEVfUEFUSDotfSIgJiYgKCAhIC1mICIkQ0lfQ0FfQlVORExFX1BBVEgiIHx8ICEgLXIgIiRDSV9DQV9CVU5ETEVfUEFUSCIgfHwgISAtcyAiJENJX0NBX0JVTkRMRV9QQVRIIiApIF1dOyB0aGVuCiAgICBjaV9sb2cgIltlcnJvcl0gQ0lfQ0FfQlVORExFX1BBVEggbXVzdCBuYW1lIGEgcmVhZGFibGUsIG5vbmVtcHR5IFBFTSBidW5kbGUuIgogICAgcmV0dXJuIDEKICBmaQoKICBsb2NhbCB0bXBkaXIKICB0bXBkaXI9IiQobWt0ZW1wIC1kIC1wIC90bXAgY2ktdG9vbHMtbGliLlhYWFhYWFhYKSIgfHwgcmV0dXJuIDEKICBleHBvcnQgQ0lfVE9PTFNfRElSPSIke3RtcGRpcn0iCiAgZXhwb3J0IENJX1NFUlZFUl9GUUROPSIke0NJX1NFUlZFUl9GUUROOi1naXRsYWIuY29tfSIKCiAgIyBLZWVwIHRoZSBjb21wb25lbnQgaW5wdXQgc2VwYXJhdGUgZnJvbSB0aGUgZXhwb3J0ZWQgdG9rZW4gdmFyaWFibGUgc28gYQogICMgZGVmYXVsdCB0aGF0IHJlZmVyZW5jZXMgQ0lfQk9PVExPQURFUl9UT0tFTiBjYW5ub3QgYmVjb21lIHNlbGYtcmVmZXJlbnRpYWwKICAjIHdoZW4gR2l0TGFiIGV4cGFuZHMgY2hpbGQtcGlwZWxpbmUgdmFyaWFibGVzLgogIGlmIFtbIC1uICIke0NJX0JPT1RMT0FERVJfVE9LRU5fSU5QVVQ6LX0iIF1dOyB0aGVuCiAgICBleHBvcnQgQ0lfQk9PVExPQURFUl9UT0tFTj0iJHtDSV9CT09UTE9BREVSX1RPS0VOX0lOUFVUfSIKICBmaQoKICAjIFNldCB0byBlbXB0eSB2YWx1ZSBpZiBDSV9CT09UTE9BREVSX1RPS0VOIHdhcyBub3QgZXhwYW5kZWQKICBpZiBbWyAiJHtDSV9CT09UTE9BREVSX1RPS0VOOi19IiA9fiBDSV9CT09UTE9BREVSX1RPS0VOIF1dOyB0aGVuCiAgICBleHBvcnQgQ0lfQk9PVExPQURFUl9UT0tFTj0iIgogIGZpCgogIGNpX2Jvb3Rsb2FkZXJfaW5zdGFsbF9jb21tYW5kIGN1cmwKICBjaV9ib290bG9hZGVyX2luc3RhbGxfY29tbWFuZCB0YXIKICBjaV9ib290bG9hZGVyX2luc3RhbGxfY29tbWFuZCBnemlwCgogIGlmIFtbIC14ICIkKGNvbW1hbmQgLXYgY3VybCkiICYmIC14ICIkKGNvbW1hbmQgLXYgdGFyKSIgJiYgKCAtbiAiJHtDSV9CT09UTE9BREVSX1RPS0VOOi19IiB8fCAiJHtDSV9TRVJWRVJfRlFETn0iID09ICJnaXRsYWIuY29tIiApIF1dOyB0aGVuCiAgICBpZiBbWyAtZiAiLi9zY3JpcHRzL2xpYnJhcnkuc2giICYmIC1mICIuL3NjcmlwdHMvYm9vdGxvYWRlci5zaCIgXV07IHRoZW4KICAgICAgbG9jYWwgZW5jb2RlZF9wcm9qZWN0X3BhdGg9IiR7Q0lfUFJPSkVDVF9QQVRILy9cLy8lMkZ9IgogICAgICBsb2NhbCB1cmw9Imh0dHBzOi8vJHtDSV9TRVJWRVJfRlFETn0vYXBpL3Y0L3Byb2plY3RzLyR7ZW5jb2RlZF9wcm9qZWN0X3BhdGh9L3JlcG9zaXRvcnkvYXJjaGl2ZS50Z3o/c2hhPSR7Q0lfVE9PTFNfVkVSU0lPTn0iCiAgICBlbHNlCiAgICAgIGxvY2FsIHVybD0iaHR0cHM6Ly8ke0NJX1NFUlZFUl9GUUROfS9hcGkvdjQvcHJvamVjdHMveHJvdy1wdWJsaWMlMkZjaS10b29scy9yZXBvc2l0b3J5L2FyY2hpdmUudGd6P3NoYT0ke0NJX1RPT0xTX1ZFUlNJT059IgogICAgZmkKICAgICMgQWxzbyB3b3JrcyB3aXRoIHRhZyBhbmQgYnJhbmNoIG5hbWVzCiAgICBhcmNoaXZlPSIke0NJX1RPT0xTX0RJUn0vY2ktdG9vbHMudGd6IgogICAgaWYgY2lfYm9vdGxvYWRlcl9jdXJsICIke3VybH0iICIke2FyY2hpdmV9IiBcCiAgICAgIHx8IHsgW1sgLW4gIiR7Q0lfQk9PVExPQURFUl9UT0tFTjotfSIgJiYgIiR7Q0lfU0VSVkVSX0ZRRE59IiA9PSAiZ2l0bGFiLmNvbSIgXV0gJiYgQ0lfQk9PVExPQURFUl9UT0tFTj0iIiBjaV9ib290bG9hZGVyX2N1cmwgIiR7dXJsfSIgIiR7YXJjaGl2ZX0iOyB9OyB0aGVuCiAgICAgIHRhciAteHpmICIke2FyY2hpdmV9IiAtQyAiJHtDSV9UT09MU19ESVJ9IiAtLXN0cmlwLWNvbXBvbmVudHM9MSAmJiByZXR1cm4gMAogICAgZmkKICBmaQogIGNpX2Jvb3Rsb2FkZXJfaW5zdGFsbF9jb21tYW5kIGdpdAogIGlmIFtbIC14ICIkKGNvbW1hbmQgLXYgZ2l0KSIgXV07IHRoZW4KICAgIGlmIFtbIC12IENJX0pPQl9UT0tFTiBdXTsgdGhlbgogICAgICBhdXRoPSJnaXRsYWItY2ktdG9rZW46JHtDSV9KT0JfVE9LRU59QCIKICAgIGVsc2UKICAgICAgYXV0aD0iIgogICAgZmkKICAgIGxvY2FsIHVybD0iaHR0cHM6Ly8ke2F1dGh9JHtDSV9TRVJWRVJfRlFETn0veHJvdy1wdWJsaWMvY2ktdG9vbHMuZ2l0IgogICAgaWYgW1sgIiR7Q0lfVE9PTFNfVkVSU0lPTn0iID1+IF5bYS1mMC05XXs0MH0kIF1dOyB0aGVuCiAgICAgIGNpX2Jvb3Rsb2FkZXJfZ2l0X2Nsb25lICIke3VybH0iICIke0NJX1RPT0xTX0RJUn0iIHx8IHJldHVybiAxCiAgICAgIGdpdCAtQyAiJHtDSV9UT09MU19ESVJ9IiByZXNldCAiJHtDSV9UT09MU19WRVJTSU9OfSIgLS1oYXJkIHx8IHJldHVybiAxCiAgICBlbHNlCiAgICAgIGNpX2Jvb3Rsb2FkZXJfZ2l0X2Nsb25lIC0tYnJhbmNoICIke0NJX1RPT0xTX1ZFUlNJT059IiAtLXNpbmdsZS1icmFuY2ggIiR7dXJsfSIgIiR7Q0lfVE9PTFNfRElSfSIgfHwgcmV0dXJuIDEKICAgIGZpCiAgICByZXR1cm4gMAogIGZpCiAgcmV0dXJuIDEKfQoKZnVuY3Rpb24gY2lfYm9vdGxvYWRlcl9jdXJsIHsKICBsb2NhbCB1cmw9IiR7MX0iCiAgbG9jYWwgb3V0cHV0PSIkezJ9IgogIGxvY2FsIC1hIGFyZ3M9KC1mIC1MIC1zIC0tdXJsICIkdXJsIiAtLW91dHB1dCAiJG91dHB1dCIpCgogIGlmIFtbIC1uICIke0NJX0NBX0JVTkRMRV9QQVRIOi19IiBdXTsgdGhlbgogICAgYXJncys9KC0tY2FjZXJ0ICIkQ0lfQ0FfQlVORExFX1BBVEgiKQogIGZpCiAgaWYgW1sgLW4gIiR7Q0lfQk9PVExPQURFUl9UT0tFTjotfSIgXV07IHRoZW4KICAgIGFyZ3MrPSgtLWhlYWRlciAiUFJJVkFURS1UT0tFTjogJHtDSV9CT09UTE9BREVSX1RPS0VOOi19IikKICBmaQogIGN1cmwgIiR7YXJnc1tAXX0iCn0KCmZ1bmN0aW9uIGNpX2Jvb3Rsb2FkZXJfZ2l0X2Nsb25lIHsKICBpZiBbWyAtbiAiJHtDSV9DQV9CVU5ETEVfUEFUSDotfSIgXV07IHRoZW4KICAgIEdJVF9ESVNDT1ZFUllfQUNST1NTX0ZJTEVTWVNURU09IjEiIEdJVF9TU0xfQ0FJTkZPPSIkQ0lfQ0FfQlVORExFX1BBVEgiIGdpdCBjbG9uZSAiJEAiCiAgZWxzZQogICAgR0lUX0RJU0NPVkVSWV9BQ1JPU1NfRklMRVNZU1RFTT0iMSIgZ2l0IGNsb25lICIkQCIKICBmaQp9CgpmdW5jdGlvbiBjaV9ib290bG9hZGVyX2luc3RhbGxfY29tbWFuZCB7CiAgbG9jYWwgY29tbWFuZD0iJHsxfSIKICBsb2NhbCBwYWNrYWdlPSIkezI6LSRjb21tYW5kfSIKCiAgaWYgW1sgLXggIiQoY29tbWFuZCAtdiAiJGNvbW1hbmQiKSIgXV07IHRoZW4KICAgIHJldHVybiAwCiAgZmkKICBpZiBbWyAiJChpZCAtdSkiICE9ICIwIiBdXTsgdGhlbgogICAgcmV0dXJuIDAKICBmaQogIGlmIFtbIC14ICIkKGNvbW1hbmQgLXYgZG5mKSIgXV07IHRoZW4KICAgIGRuZiBpbnN0YWxsIC15ICIkcGFja2FnZSIKICBlbGlmIFtbIC14ICIkKGNvbW1hbmQgLXYgbWljcm9kbmYpIiBdXTsgdGhlbgogICAgbWljcm9kbmYgaW5zdGFsbCAteSAiJHBhY2thZ2UiCiAgZWxpZiBbWyAteCAiJChjb21tYW5kIC12IGFwdC1nZXQpIiBdXTsgdGhlbgogICAgYXB0LWdldCB1cGRhdGUgJiYgYXB0LWdldCBpbnN0YWxsIC15IC0tbm8taW5zdGFsbC1yZWNvbW1lbmRzICIkcGFja2FnZSIKICBmaQp9CgojIFJlc29sdmUgY3VzdG9tIHRydXN0IGJlZm9yZSBkb3dubG9hZGluZyBvciBsb2FkaW5nIHRoZSBsaWJyYXJ5LgppZiBbWyAtbiAke0NJX1RPT0xTX0NBX0JVTkRMRV9WQVJJQUJMRTotfSAmJiAkQ0lfVE9PTFNfQ0FfQlVORExFX1ZBUklBQkxFICE9IENJX0NBX0JVTkRMRV9QQVRIIF1dOyB0aGVuCiAgaWYgW1sgJENJX1RPT0xTX0NBX0JVTkRMRV9WQVJJQUJMRSA9fiBeW2EtekEtWl9dW2EtekEtWjAtOV9dKiQgXV07IHRoZW4KICAgIGV4cG9ydCBDSV9DQV9CVU5ETEVfUEFUSD0iJHshQ0lfVE9PTFNfQ0FfQlVORExFX1ZBUklBQkxFOi19IgogIGVsc2UKICAgIHVuc2V0IENJX0NBX0JVTkRMRV9QQVRICiAgZmkKZmkKCmlmIFtbIC1mICIuL3NjcmlwdHMvbGlicmFyeS5zaCIgJiYgLWYgIi4vc2NyaXB0cy9ib290bG9hZGVyLnNoIiBdXTsgdGhlbgogIENJX1RPT0xTX0RJUj0kKHJlYWxwYXRoIC4vKQplbHNlCiAgY2lfbG9hZF9saWIgfHwgewogICAgY2lfbG9nICJbZXJyb3JdIExvYWRpbmcgbGlicmFyeTogaG9zdCAke0NJX1NFUlZFUl9GUUROOi1naXRsYWIuY29tfTsgdmVyc2lvbiAnJHtDSV9UT09MU19WRVJTSU9OfSc7IGRpcmVjdG9yeSAke0NJX1RPT0xTX0RJUjotPG5vdCBjcmVhdGVkPn0iCiAgICBleGl0IDEKICB9CmZpCnNvdXJjZSAiJHtDSV9UT09MU19ESVJ9L3NjcmlwdHMvbGlicmFyeS5zaCIK</td><td>string</td></tr>
<tr><td>bootloader-token</td><td>The deployment token to use for the bootloader to fetch the CI library from private repositories. Needs to be unmasked if used.</td><td>$&#123;CI_BOOTLOADER_TOKEN&#125;</td><td>string</td></tr>
<tr><td>ca-bundle-path</td><td>The path to the CA bundle file with additional CA certificates.</td><td></td><td>string</td></tr>
<tr><td>ca-bundle-variable</td><td>Name of a CI file variable or variable containing a PEM bundle path. A custom name takes precedence over CI_CA_BUNDLE_PATH and ca-bundle-path.</td><td>CI_CA_BUNDLE_PATH</td><td>string</td></tr>
<tr><td>npm-package-proxy</td><td>Optional npm registry proxy URL used by components that install npm packages.</td><td></td><td>string</td></tr>
<tr><td>registry</td><td>Registry to store container image releases in</td><td>$CI_REGISTRY</td><td>string</td></tr>
<tr><td>repo</td><td>The common repository to use for images.</td><td>registry.gitlab.com/xrow-public/ci-tools</td><td>string</td></tr>
<tr><td>repository-path</td><td>Repository to store container image releases in</td><td>$CI_PROJECT_PATH</td><td>string</td></tr>
<tr><td>stages</td><td>The stages available in the pipeline.</td><td>["lint","build","test","release","deploy"]</td><td>array</td></tr>
<tr><td>trivy-repository</td><td>The image repository to use for trivy images.</td><td>ghcr.io/aquasecurity</td><td>string</td></tr>
<tr><td>validate-allow-failure</td><td>Should the pipeline continue if linting fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>validate-enabled</td><td>Enable validation of the GitLab CI configuration</td><td>false</td><td>boolean</td></tr>
<tr><td>validate-needs</td><td>The jobs that the validate job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>validate-script</td><td>Enable validation of the GitLab CI configuration</td><td></td><td>string</td></tr>
</table>
