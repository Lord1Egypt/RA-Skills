# Python unit tests

Discover and run Python `unittest` tests, then publish the results in the GitLab test summary.

The default CI Tools `tools` image includes `unittest-xml-reporting`. The component starts discovery at the repository root, matches `test*.py`, enables Python color output, and saves one JUnit report.

## Run Python unit tests

Include `common` and `python-unittest` in `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/python-unittest@stable
```

Create an importable test directory before adding `tests/test_sample.py`:

```bash
mkdir -p tests
touch tests/__init__.py
```

Add the test:

```python
import unittest


class SampleTest(unittest.TestCase):
    def test_adds_numbers(self) -> None:
        self.assertEqual(2 + 3, 5)
```

The `test:python-unittest` job discovers the test from `.` and uploads `test-python-unittest-junit.xml`. GitLab displays the result in the merge request test summary.

## Select a test directory

Set `path` when tests live below one directory:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/python-unittest@stable
    inputs:
      path: tests
```

Set `pattern` to change the discovery file pattern. The default is `test*.py`.

## Use services and parallel jobs

Pass GitLab service definitions through `services`; its default is an empty
list. Set `parallel` to a GitLab parallel job count to run independent copies
of the suite. Its empty default keeps the existing single job. Tests can use
`CI_NODE_INDEX` and `CI_NODE_TOTAL` to select their assigned cases. Each copy
retains its own JUnit report through the default job-specific report name.

## Update an existing include

Replace the component name `python-unit-tests` with `python-unittest`. The default job is now `test:python-unittest` and the default report is `test-python-unittest-junit.xml`. Update references in `needs`, `dependencies`, and report download scripts, or set `name` and `junit-report` explicitly to keep the previous job and report names. The test discovery behavior and other inputs are unchanged.

## Run tests in tag pipelines

The default rules omit this job from tag pipelines. Branch and merge request pipelines still run it when matching test files exist.

To run tests in tag pipelines too, replace the `rules` input:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/python-unittest@stable
    inputs:
      rules:
        - exists:
            - "**/test*.py"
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
<tr><td>image</td><td>The image used to run the tests.</td><td>$&#123;CI_TOOLS_REPO&#125;/tools:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>junit-report</td><td>Path to the JUnit report shown in the GitLab test summary.</td><td>$&#123;CI_JOB_NAME_SLUG&#125;-junit.xml</td><td>string</td></tr>
<tr><td>name</td><td>The name of the test job.</td><td>python-unittest</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>parallel</td><td>Optional parallel job count; empty runs a single job.</td><td></td><td>number</td></tr>
<tr><td>path</td><td>The directory where unittest discovery starts.</td><td>.</td><td>string</td></tr>
<tr><td>pattern</td><td>The file name pattern used by unittest discovery.</td><td>test_*.py</td><td>string</td></tr>
<tr><td>rules</td><td>The rules for the test job.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;,&#123;"exists":["**/test*.py"],"when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>services</td><td>Services available to the test job.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage for the test job.</td><td>test</td><td>string</td></tr>
</table>
