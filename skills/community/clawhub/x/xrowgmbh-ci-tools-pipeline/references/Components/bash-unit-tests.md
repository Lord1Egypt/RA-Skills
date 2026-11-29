# bash-unit-tests (deprecated)

This component is deprecated. Use [Bash unit tests](https://ci-tools.xrow.de/Components/bashunit) for
new test jobs. Existing includes continue to run standalone scripts and publish
the same JUnit report. The shared [deprecation warning](https://ci-tools.xrow.de/Components/deprecation-warning)
component adds a separate warning job with the same stage, dependencies and rules.
That warning is allowed to fail; the test job's failure policy is unchanged.

Run every `*.ci-test.sh` file under a directory and fail the job when one or more scripts fail.

Each script runs from the job's current working directory. The job prints colored run, success, failed, and summary lines. The job also publishes a JUnit report for the GitLab Test summary widget.

The job is attached to the configured GitLab environment with the `verify` action. This makes environment-scoped CI/CD variables available to each test script without creating a deployment.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bash-unit-tests@$CI_COMMIT_SHA
    inputs:
      path: tests
```

Place one or more executable or non-executable Bash test files below the configured path. The file name must end with `.ci-test.sh`.

```text
tests/
  container/
    builds-image.ci-test.sh
  helm/
    renders-default-values.ci-test.sh
```

Each test is executed with Bash from the job's current working directory, normally the repository root in GitLab CI. Use paths relative to that directory, or derive paths from the script location when a fixture must stay beside a test file.

## Example Tests

A small test should set strict Bash options, arrange its own temporary data, run one behavior, and assert the output that matters.

```bash
#!/usr/bin/env bash
set -euo pipefail

tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT

cat > "${tmpdir}/values.yaml" <<'YAML'
replicaCount: 2
YAML

helm template example chart --values "${tmpdir}/values.yaml" > "${tmpdir}/rendered.yaml"

grep -q 'replicas: 2' "${tmpdir}/rendered.yaml"
```

For command-line tools, keep the assertion close to the command and print useful context before failing.

```bash
#!/usr/bin/env bash
set -euo pipefail

output="$(scripts/my-tool --format json)"

if ! jq -e '.status == "ok"' <<< "${output}" >/dev/null; then
  printf 'Unexpected my-tool output:\n%s\n' "${output}" >&2
  exit 1
fi
```

To verify an expected failure, temporarily disable `errexit` around the command and assert the exit code.

```bash
#!/usr/bin/env bash
set -euo pipefail

set +e
output="$(../../scripts/my-tool --invalid 2>&1)"
status=$?
set -e

test "${status}" -ne 0
grep -q 'unknown option' <<< "${output}"
```

## Good Test Guidelines

* Test one behavior per file. Prefer several focused `*.ci-test.sh` files over one large script with many unrelated assertions.
* Use `set -euo pipefail` so failed commands, unset variables, and broken pipelines fail the test.
* Create temporary files with `mktemp -d` and clean them with a `trap`.
* Use paths relative to the job working directory, or derive paths from the script location when fixtures must stay beside a test file.
* Assert observable behavior, such as rendered YAML, JSON fields, generated files, or exit codes.
* Print the captured output before exiting when a failure would otherwise be hard to diagnose from the job log.
* Avoid tests that depend on local machine state, timing, external services, or secrets unless those dependencies are explicit CI inputs.
* Do not hide failures with `|| true`. If a command is expected to fail, capture and assert its status.
* Make tests deterministic. Sort generated lists before comparing them and avoid relying on random names unless they are isolated in a temporary directory.

## Local Run

Run the same test files locally before pushing:

```bash
find tests -type f -name '*.ci-test.sh' -print0 |
  sort -z |
  while IFS= read -r -d '' test_file; do
    bash "./${test_file}"
  done
```

## Inputs

| Name | Default | Description |
| --- | --- | --- |
| `image` | `${CI_TOOLS_REPO}/tools:${CI_TOOLS_COMPONENT_VERSION}` | Container image used to run the tests. The component reference supplies the default tag. |
| `stage` | `test` | The stage for the test job. |
| `environment` | `int` | GitLab environment assigned to the test job so environment-scoped variables are available. |
| `needs` | `[]` | Jobs that the test job depends on. |
| `allow-failure` | `false` | Whether the pipeline may continue after failed tests. |
| `path` | `.` | Directory to search for `*.ci-test.sh` files. |
| `junit-report` | `${CI_JOB_NAME_SLUG}-junit.xml` | Path to the JUnit report for the GitLab Test summary widget. Each test case includes its combined output streams in `system-out`; XML-invalid control bytes, including ANSI escape bytes, are removed. |
| `rules` | `exists: **/*.ci-test.sh` | Rules for the test job. |

## Run tests in tag pipelines

The default rules omit this job from tag pipelines. Branch and merge request pipelines still run it when matching test files exist.

To run tests in tag pipelines too, replace the `rules` input:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/bash-unit-tests@stable
    inputs:
      rules:
        - exists:
            - "**/*.ci-test.sh"
          when: on_success
        - when: never
```

This override preserves file discovery and the default failure policy; it only removes the tag exclusion.

## Component input reference

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline continue if one or more tests fail?</td><td>false</td><td>boolean</td></tr>
<tr><td>environment</td><td>GitLab environment assigned to the test job.</td><td>int</td><td>string</td></tr>
<tr><td>image</td><td>Image to use</td><td>$&#123;CI_TOOLS_REPO&#125;/tools:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>junit-report</td><td>Path to the JUnit report for the GitLab Test summary widget.</td><td>$&#123;CI_JOB_NAME_SLUG&#125;-junit.xml</td><td>string</td></tr>
<tr><td>name</td><td></td><td>bash-unit-tests</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>The directory to search for *.ci-test.sh files.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The rules for the test job.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;,&#123;"exists":["**/*.ci-test.sh"],"when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage for the test job.</td><td>test</td><td>string</td></tr>
</table>
