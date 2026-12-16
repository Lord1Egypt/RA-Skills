---
title: SonarQube Community component
tags:
  - security
hide_title: true
---

# SonarQube Community component

The `sonarqube` component starts the version-matched CI Tools mirror of a built-in
SonarQube Community Build service and runs SonarScanner CLI against it. It waits
for server-side processing, retrieves
the project's findings and active quality-profile rules, and publishes portable
artifacts for GitLab and other consumers. Set `SONAR_HOST_URL` and `SONAR_TOKEN`
to use an existing external server instead.

The component produces:

- `sonarqube-<name>-issues.json`: native SonarQube issues and security hotspots
- `sonarqube-<name>-rules.json`: quality profiles and every active rule
- `sonarqube-<name>.sarif`: SARIF 2.1.0 findings
- `sonarqube-<name>-junit.xml`: JUnit representation with readable finding details
- `gl-sast-report.json`: vulnerabilities and security hotspots in GitLab SAST format
- `.scannerwork/report-task.txt`: SonarScanner server-task metadata

The JUnit report groups findings into suites named after their immediate source
directory, such as `cloudformation`, `java`, or `php`. Each test case carries the
same suite name as its class name. Its system output uses readable rule,
severity, message, location, status, impact, and remediation fields instead of
embedding JSON. The SARIF artifact retains the complete native SonarQube
finding for machine consumers.

## External SonarQube server

The built-in server needs no credentials. To use an external server, create
masked CI/CD variables named `SONAR_HOST_URL` and `SONAR_TOKEN`, and set the
`services` input to an empty list. The token must have Execute Analysis and
Browse permission for the configured project. The component sends the token
through the scanner environment and uses bearer authentication for report
export; it never places the token on the command line.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/sonarqube@stable
    inputs:
      services: []
```

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/sonarqube@stable
    inputs:
      project-key: $CI_PROJECT_PATH_SLUG
      sources: src
      severity: high
      scanner-args:
        - -Dsonar.sourceEncoding=UTF-8
```

SonarQube Community Build analyzes a single branch and does not support
multi-branch analysis. The default job rules run for merge request pipelines
and the GitLab default branch, but never for tag pipelines. Use a commercial
SonarQube edition when independent branch analysis or merge request decoration
is required.

## Supported languages

Community Build supports analysis for Ansible, Azure Resource Manager,
CloudFormation, Docker, Java, JavaScript, TypeScript, CSS, Kotlin, PHP, Python,
Ruby, Rust, Scala, secrets, Terraform, XML, and YAML, among other languages.
Some compiled languages require build-specific scanner properties or binaries;
for example, Java projects with multiple source files require compiled classes.
Consult the SonarQube Community Build language documentation for current
versions, prerequisites, and the complete matrix.

The effective analysis coverage is determined by the quality profiles installed
on the target instance. The `sonarqube-<name>-rules.json` artifact records the
profiles and complete active rule set used by the server.

## Inputs

| Input | Default | Description |
| --- | --- | --- |
| `name` | `$CI_PROJECT_NAME` | Job and report suffix. |
| `project-key` | `$CI_PROJECT_PATH_SLUG` | SonarQube project key. |
| `sources` | `.` | Comma-separated source paths. |
| `host-url` | empty | External SonarQube base URL; blank uses the built-in service. |
| `scanner-image` | version-matched CI Tools `sonar-scanner` image | Scanner container image. |
| `scanner-args` | `[]` | Additional scanner properties or arguments. |
| `quality-gate-wait` | `true` | Wait for and enforce the Quality Gate. |
| `quality-gate-timeout` | `300` | Quality Gate timeout in seconds. |
| `severity` | `high` | Minimum finding severity that fails the job and its JUnit case; `none` keeps all cases green. |
| `stage` | `test` | Pipeline stage. |
| `allow-failure` | `false` | Allow analysis or Quality Gate failure. |
| `services` | version-matched CI Tools `sonarqube` image | Service definition; use `[]` with an external server. |
| `needs` | `[]` | Job dependencies. |
| `tags` | `[]` | Runner tags. |
| `rules` | merge requests and default branch | Job execution rules; tag pipelines are excluded. |

## Known limitations

- Community Build stores one analyzed branch per project.
- GitLab SAST export contains vulnerabilities and security hotspots; reliability
  and maintainability findings remain in SARIF, JUnit, and native JSON.
- The Web API evolves between SonarQube releases. The component uses the stable
  issues, hotspots, profiles, and rules endpoints available in Community Build.

## Component input reference

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Allow the pipeline to continue when analysis or the Quality Gate fails.</td><td>false</td><td>boolean</td></tr>
<tr><td>host-url</td><td>SonarQube Community Build base URL. Prefer the masked SONAR_HOST_URL variable.</td><td></td><td>string</td></tr>
<tr><td>name</td><td>Name for the SonarQube job and report files.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>project-key</td><td>Unique project key in SonarQube Community Build.</td><td>$CI_PROJECT_PATH_SLUG</td><td>string</td></tr>
<tr><td>quality-gate-timeout</td><td>Maximum seconds to wait for the Quality Gate result.</td><td>300</td><td>number</td></tr>
<tr><td>quality-gate-wait</td><td>Wait for and enforce the SonarQube Quality Gate result.</td><td>true</td><td>boolean</td></tr>
<tr><td>rules</td><td>Rules controlling the job. Community Build should analyze one branch at a time.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"on_success"&#125;,&#123;"if":"$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>scanner-args</td><td>Additional SonarScanner analysis properties or command-line arguments.</td><td>[]</td><td>array</td></tr>
<tr><td>scanner-image</td><td>Version-matched CI Tools SonarScanner CLI image.</td><td>$&#123;CI_TOOLS_REPO&#125;/sonar-scanner:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>services</td><td>SonarQube service definition. Set an empty list when using an external server.</td><td>[&#123;"name":"$&#123;CI_TOOLS_REPO&#125;/sonarqube:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;","alias":"sonarqube","docker":&#123;"user":"1000"&#125;,"kubernetes":&#123;"user":"1000"&#125;,"variables":&#123;"SONAR_ES_BOOTSTRAP_CHECKS_DISABLE":"true"&#125;&#125;]</td><td>array</td></tr>
<tr><td>severity</td><td>Minimum finding severity that fails the job. Use none to disable the threshold.</td><td>high</td><td>string</td></tr>
<tr><td>sources</td><td>Comma-separated source paths passed to sonar.sources.</td><td>.</td><td>string</td></tr>
<tr><td>stage</td><td>Pipeline stage for the analysis job.</td><td>test</td><td>string</td></tr>
<tr><td>tags</td><td>Runner tags for the analysis job.</td><td>[]</td><td>array</td></tr>
</table>
