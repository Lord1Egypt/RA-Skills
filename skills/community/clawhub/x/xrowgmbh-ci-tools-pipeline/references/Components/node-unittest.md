# Node.js unit tests

Run JavaScript tests with the built-in [Node.js test runner](https://nodejs.org/api/test.html) and publish JUnit results in GitLab. No third-party test framework is required.

## Run tests

Use the default CI Tools `tools` image, which includes Node.js and Bash. A custom image must provide Bash, GNU find/sort, and Node.js 20 or later with the built-in JUnit reporter. Install application dependencies in your existing preparation jobs when tests need them; this component does not run `npm install`.

Include `common` and `node-unittest` in `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/node-unittest@stable
    inputs:
      path: tests
```

Create `tests/example.test.mjs`:

```javascript
import assert from 'node:assert/strict';
import {test} from 'node:test';

test('adds numbers', () => {
  assert.equal(2 + 3, 5);
});
```

The `test:node-unittest` job runs the test and uploads `node-unittest-junit.xml`. Failed assertions fail the job; the JUnit report is retained on failure. Test results also appear in the job log.

## Select files and reports

The default `path` is `.` and the default filename `pattern` is `*.test.*js`, matching `.test.js`, `.test.mjs`, and `.test.cjs` files recursively. Discovery excludes `node_modules` and `.git` directories. A missing directory or no matching files fails the job.

Set `pattern` for other naming conventions and `junit-report` to choose a report path relative to the project directory. Use distinct `name` and `junit-report` values when including multiple instances. If your naming convention does not match the default existence rule, also override `rules`, for example with `rules: [{when: on_success}]`.

The component uses Node's native assertions, exit status, and JUnit reporter. It does not run third-party test frameworks, TypeScript compilation, or coverage collection. Node's own skipped/TODO tests remain visible in its report; a successful job does not imply that those tests executed.

## Run tests in tag pipelines

The default rules omit this job from tag pipelines. Branch and merge request pipelines still run it when matching test files exist.

To run tests in tag pipelines too, replace the `rules` input:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/node-unittest@stable
    inputs:
      rules:
        - exists:
            - "**/*.test.*js"
          when: on_success
        - when: never
```

This override preserves file discovery and the default failure policy; it only removes the tag exclusion.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline continue when one or more tests fail?</td><td>false</td><td>boolean</td></tr>
<tr><td>image</td><td>The image used to run the tests.</td><td>$&#123;CI_TOOLS_REPO&#125;/tools:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>junit-report</td><td>Path to the JUnit report shown in the GitLab test summary.</td><td>node-unittest-junit.xml</td><td>string</td></tr>
<tr><td>name</td><td>The name of the test job.</td><td>node-unittest</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>The directory to search for Node.js test files.</td><td>.</td><td>string</td></tr>
<tr><td>pattern</td><td>The file name pattern used to discover Node.js test files.</td><td>*.test.*js</td><td>string</td></tr>
<tr><td>rules</td><td>The rules for the test job.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"never"&#125;,&#123;"exists":["**/*.test.*js"],"when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The stage for the test job.</td><td>test</td><td>string</td></tr>
</table>
