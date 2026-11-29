---
title: Docusaurus Component
tags:
  - documentation
hide_title: true
---

# Docusaurus Component

This component will produce a static HTML export of your Markdown files. The export can be either published to [GitLab pages](https://docs.gitlab.com/user/project/pages/) or released as web server container.

See a list of available [configuration options](https://docusaurus.io/docs/next/api/docusaurus-config).

## Usage

* Create a [`docusaurus.config.ts`](https://gitlab.com/xrow-public/ci-tools/-/blob/main/templates/docusaurus/test/docusaurus.config.ts?ref_type=heads) and [`sidebars.ts`](https://gitlab.com/xrow-public/ci-tools/-/blob/main/templates/docusaurus/test/sidebars.ts?ref_type=heads) in folder `.`
* Create a multiple Markdown files in folder `docs`
* Optionally install custom Docusaurus npm packages during the build with `extra-packages`
* Create GitLab pipeline file `.gitlab-ci.yml`:
* Configure ([GitLab Pages Access Control](https://docs.gitlab.com/user/project/pages/pages_access_control/))

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  inputs:
    proxy: true
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/workflow@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/semantic-release@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-markdown@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/docusaurus@stable
```

## Custom Theme Package

Set `extra-packages` when your Docusaurus site uses a theme or plugin shipped as an npm package. Packages are installed before the Docusaurus build, so they can provide assets such as logos, stylesheets, and theme overrides referenced from `docusaurus.config.ts`.

Set `registry` on a package when one extra package must be installed from a dedicated npm registry instead of the global npm default or `package-proxy`.

Extra-package installs revalidate npm registry metadata on each attempt, so a
cached version list does not hide a newly published package. Installs use up to
three attempts by default. Missing versions, denied access and failed downloads
still fail the build after the retry limit; registry authentication is unchanged.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/docusaurus@stable
  inputs:
    extra-packages:
      - package: "@example/docusaurus-theme"
        version: "1.2.3"
        registry: https://nexus.example.com/repository/npm/
```

## Package Proxy

Set the common component variable `CI_NPM_PACKAGE_PROXY` when npm packages must be installed through a registry proxy such as Nexus. The Docusaurus `package-proxy` input overrides the global value for one build. The component configures npm with the proxy registry before it creates and builds the Docusaurus project.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/docusaurus@stable
  inputs:
    package-proxy: https://nexus.example.com/repository/npm-proxy/
```

## Versioned Documentation

Set `preserved-versions` to build Docusaurus docs versions from Git tags. The component fetches tags, filters semantic version tags, creates Docusaurus versions from the selected tag contents, then restores the current branch docs as the latest documentation.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/docusaurus@stable
  inputs:
    preserved-versions:
      - max-major: 2
        max-minor: 5
```

`max-major` keeps the newest major release lines. If it is unset, all major lines are preserved. `max-minor` keeps the newest minor release lines per selected major. If it is unset, all minor lines are preserved. The default `[]` disables version generation.

## Built-in Components

Also see common [built-in components](https://gitlab.com/xrow-public/ci-tools/-/blob/main/container/docusaurus/Containerfile).

### Changelog

* `<Changelog url="https://gitlab.com/api/v4/projects/group%2Fproject/releases?per_page=10">Changelog</Changelog>` MDX component to render GitLab releases from the CORS-enabled releases API
* `<Changelog url="https://gitlab.com/group/project/-/releases.atom">Changelog</Changelog>` MDX component to render a GitLab releases Atom feed
* Atom feeds are still supported for same-origin or CORS-enabled feed URLs
* The Changelog component is packaged as `@xrow/docusaurus-changelog`, published to npmjs.com on semver tags when `NPM_TOKEN` is configured, and registered automatically during the Docusaurus build

#### Filter releases by date

Add the component to an MDX page. Use a CORS-enabled GitLab releases API URL and
replace `group%2Fproject` with your URL-encoded project path:

```mdx
<Changelog url="https://gitlab.com/api/v4/projects/group%2Fproject/releases?per_page=10" limit={20}>
  Project releases
</Changelog>
```

On the rendered page, choose **Date range** to show this or last week, month,
quarter, or year. **All dates** is the default and clears the filter. An empty
period displays “No releases found for this date range.”

Periods follow UTC calendar boundaries. Weeks begin on Monday; quarters begin
in January, April, July, and October. The start is included and the next period's
start is excluded. Undated releases are omitted when a date filter is active.

GitLab releases API pages are fetched before filtering; an Atom feed only
provides the entries present in that feed. The `limit` prop applies after
filtering and defaults to `10`; this example shows up to 20 matching releases.
Changing the selection does not reload the feed.

### GitLab configuration helpers

* `@xrow/docusaurus-gitlab` exports a `gitlab` helper object with `gitLabPagesUrl`, `gitLabTitle`, `gitLabTagline`, and `gitlabEditUrl` for Docusaurus configuration files that run in GitLab CI
* `gitlab.gitLabPagesUrl()` returns the Docusaurus `url` and `baseUrl` values for GitLab Pages
* `gitlab.gitlabEditUrl()` builds edit links for the current GitLab project and default branch

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>dependencies</td><td>The dependencies that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>export-container-enabled</td><td>Export to registry container</td><td>false</td><td>boolean</td></tr>
<tr><td>extra-packages</td><td>Additional npm packages to install before the Docusaurus build. Each item has package, version, and optional registry.</td><td>[]</td><td>array</td></tr>
<tr><td>image</td><td>Image of Docusaurus to use</td><td>$&#123;CI_TOOLS_REPO&#125;/docusaurus:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>name</td><td>Name of the documentation</td><td>documentation</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>package-proxy</td><td>npm package registry proxy for Docusaurus dependencies. Leave empty to use npm defaults.</td><td></td><td>string</td></tr>
<tr><td>path</td><td>Path to markdown files</td><td>docs</td><td>string</td></tr>
<tr><td>preserved-versions</td><td>Docusaurus docs versions to preserve. Use [] to disable, or set max-major/max-minor.</td><td>[]</td><td>array</td></tr>
<tr><td>rules</td><td>Rules for the build job</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>rules-release</td><td>Export to GitLab pages</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG =~ $CI_PATTERN_SEMVER","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the jobs belongs to.</td><td>build</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
