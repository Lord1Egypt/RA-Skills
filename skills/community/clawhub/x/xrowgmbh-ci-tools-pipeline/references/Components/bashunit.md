# Bash unit tests

Run tests with the [Bash testing framework](https://bashunit.com/) and publish their results in the GitLab test summary. The default CI Tools `tools` image includes `bashunit`; a custom image must provide Bash and `bashunit` on `PATH`.

## Run Bash tests

Include `common` and `bashunit` in `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bashunit@stable
```

Add `tests/example_test.sh`:

```bash
function test_adds_numbers() {
  assert_equals 5 "$((2 + 3))"
}
```

The `test:bashunit` job discovers `*_test.sh` files below the repository root. It runs their tests and uploads `test-bashunit-junit.xml`, including assertion failures. A failed test fails the job by default. A missing test directory or a pattern matching no files also fails the job.

## Select test files

Use `path` and `pattern` to select another directory or file name pattern:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bashunit@stable
    inputs:
      path: tests/unit
      pattern: "*Test.sh"
      junit-report: reports/bashunit.xml
      rules:
        - exists:
            - "tests/unit/*Test.sh"
          when: on_success
        - when: never
```

Change `rules` when changing the file name pattern: the default rule checks for `**/*_test.sh`. Relative report paths start at the project root. The report is retained for one week and uploaded even when assertions fail. Invalid discovery paths fail before a report is created.

## Select a verification environment

The job uses the `int` environment with the `verify` action, matching
`bash-unit-tests`. Environment-scoped CI/CD variables are available to the tests;
the job does not create a deployment. Set `environment` to use another scope:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bashunit@stable
    inputs:
      environment: test
```

## Run tests in tag pipelines

The default rules omit this job from tag pipelines. Branch and merge request pipelines still run it when matching test files exist.

To run tests in tag pipelines too, replace the `rules` input:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bashunit@stable
    inputs:
      rules:
        - exists:
            - "**/*_test.sh"
          when: on_success
        - when: never
```

This override preserves file discovery and the default failure policy; it only removes the tag exclusion.

## Name the report

The default report path is `${CI_JOB_NAME_SLUG}-junit.xml`. Each uniquely named
job writes a separate report. Set `junit-report` explicitly to retain an existing
filename or store the report in a subdirectory. Report paths are relative to the
project root.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline continue when one or more tests fail?</td><td>false</td><td>boolean</td></tr>
<tr><td>environment</td><td>GitLab environment assigned to the test job.</td><td>int</td><td>string</td></tr>
<tr><td>image</td><td>The image used to run the tests.</td><td>$&#123;CI_TOOLS_REPO&#125;/tools:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>junit-report</td><td>Path to the JUnit report shown in the GitLab test summary.</td><td>$&#123;CI_JOB_NAME_SLUG&#125;-junit.xml</td><td>string</td></tr>
<tr><td>name</td><td>The name of the test job.</td><td>bashunit</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>The directory to search for Bash test files.</td><td>.</td><td>string</td></tr>
<tr><td>pattern</td><td>The file name pattern used to discover Bash test files.</td><td>*_test.sh</td><td>string</td></tr>
<tr><td>rules</td><td>The rules for the test job.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;,&#123;"exists":["**/*_test.sh"],"when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage for the test job.</td><td>test</td><td>string</td></tr>
</table>
