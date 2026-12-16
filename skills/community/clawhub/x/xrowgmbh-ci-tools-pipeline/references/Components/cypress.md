---
title: Cypress Component
tags:
  - quality
  - testing
hide_title: true
---

# Cypress Component

This component runs Cypress browser tests in a pinned container image. It can verify a review environment or an application supplied as a GitLab CI service.

## Usage

Add the component to `.gitlab-ci.yml` and point `path` at the directory that contains `cypress.config.*` and the Cypress tests:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/cypress@stable
  inputs:
    path: tests/e2e
    browser: firefox
    review-domain: $CI_ENVIRONMENT_SLUG.review.example.com
```

The test directory is mounted at `/e2e`. Its npm dependencies are installed before Cypress starts. Use `needs` when the tests require artifacts or a job that prepares their target.

The job publishes one JUnit report per spec in GitLab's Tests tab, even
when a spec fails. The XML files are also available as job artifacts. Set
`junit: false` to keep a custom reporter from your Cypress config or `options`.

On Kubernetes runners, the Cypress build container requests one CPU and 6 GiB
of memory by default. Its limits are two CPU cores and 8 GiB. To override job
variables before the runner starts, pass the names of hidden jobs containing
`variables`. Later entries override earlier values. The runner must allow
Kubernetes resource overrides.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/cypress@stable
    inputs:
      variables: [.cypress-runner]

.cypress-runner:
  variables:
    RUNNER_SCRIPT_TIMEOUT: 6m
    KUBERNETES_MEMORY_REQUEST: "2Gi"
    KUBERNETES_MEMORY_LIMIT: "4500Mi"
```

The default image includes Cypress 16. To use its automatic browser memory
management, select an installed Chromium-based browser such as `chrome` on
amd64. This feature does not apply to Firefox. Review the
[Cypress 16 migration guide](https://docs.cypress.io/app/references/migration-guide)
before upgrading suites that use removed commands such as `cy.exec()`.

## Test a public URL

Set `review-domain` to the public host and read `CI_ENVIRONMENT_URL` in the Cypress configuration. The following example checks the public GitLab project API.

```yaml title=".gitlab-ci.yml"
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/cypress@stable
  inputs:
    path: tests/e2e
    browser: chrome
    environment: gitlab-com
    review-domain: gitlab.com
```

```javascript title="tests/e2e/cypress.config.mjs"
export default {
  e2e: {
    baseUrl: process.env.CI_ENVIRONMENT_URL,
    supportFile: false,
  },
  video: false,
};
```

```javascript title="tests/e2e/cypress/e2e/gitlab.cy.mjs"
describe('GitLab.com', () => {
  it('serves the GitLab project', () => {
    cy.request('/api/v4/projects/278964').then((response) => {
      expect(response.status).to.equal(200);
      expect(response.body.path_with_namespace).to.equal('gitlab-org/gitlab');
    });
  });
});
```

Add a minimal `package.json` in `tests/e2e` so the component can run `npm install` before Cypress starts:

```json title="tests/e2e/package.json"
{
  "name": "gitlab-cypress-smoke-test",
  "private": true
}
```

The job succeeds after Cypress receives the public GitLab project metadata.

## Service under test

Use `services` to run an application beside Cypress. The Cypress browser runs in a nested container, so configure its base URL with `host.containers.internal` and the port exposed by the service. GitLab services in the Kubernetes executor share the job pod network.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/cypress@stable
  inputs:
    path: tests/e2e
    browser: chrome
    services:
      - name: $CI_REGISTRY_IMAGE/test-server:$CI_COMMIT_SHA
        alias: test-server
    needs:
      - job: build:test-server
        artifacts: false
```

```javascript title="tests/e2e/cypress.config.js"
export default {
  e2e: {
    baseUrl: 'http://host.containers.internal',
  },
};
```

Use `proxy` and `no-proxy` when the test environment requires an HTTP proxy. Set `record-key` to enable Cypress Cloud recording, and use `options` for additional `cypress run` arguments.

## Registry authentication

For private job images and OCI client credentials, follow the central [registry authentication](https://ci-tools.xrow.de/registry-authentication/) guide.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>browser</td><td></td><td>firefox</td><td>string</td></tr>
<tr><td>environment</td><td></td><td>int</td><td>string</td></tr>
<tr><td>environment-identifier</td><td>Environment identifier, typically in the format /review-$CI_PIPELINE_IID-$CI_COMMIT_SHORT_SHA</td><td></td><td>string</td></tr>
<tr><td>image</td><td>Cypress image to use for running the Cypress tests.</td><td>registry.gitlab.com/xrow-public/library/cypress/included:16.4.0</td><td>string</td></tr>
<tr><td>junit</td><td>Publish one JUnit XML report per Cypress spec.</td><td>true</td><td>boolean</td></tr>
<tr><td>name</td><td></td><td>review:cypress</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs that the start job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>no-proxy</td><td>Comma-separated list of hosts to exclude from proxying.</td><td></td><td>string</td></tr>
<tr><td>options</td><td></td><td>--headless</td><td>string</td></tr>
<tr><td>path</td><td>Path in the repository to the Cypress tests.</td><td>tests/e2e</td><td>string</td></tr>
<tr><td>proxy</td><td>Proxy to use for the tests.</td><td></td><td>string</td></tr>
<tr><td>record-key</td><td></td><td></td><td>string</td></tr>
<tr><td>review-domain</td><td>Domain to be tested (create it with the review component).</td><td>$CI_ENVIRONMENT_SLUG.review.xrow.net</td><td>string</td></tr>
<tr><td>rules</td><td>The rules to determine when to run the job.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG =~ $CI_PATTERN_SEMVER","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"if":"$CI_COMMIT_REF_SLUG =~ $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>services</td><td>Additional services to run alongside the tests. Like a proxy.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td></td><td>test</td><td>string</td></tr>
<tr><td>tag</td><td></td><td></td><td>string</td></tr>
<tr><td>test-context</td><td></td><td></td><td>string</td></tr>
<tr><td>variables</td><td>Hidden jobs containing GitLab job variables to merge with component defaults.</td><td>[]</td><td>array</td></tr>
</table>
