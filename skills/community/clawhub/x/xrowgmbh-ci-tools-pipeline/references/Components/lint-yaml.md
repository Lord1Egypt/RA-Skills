---
title: YAML lint component
hide_title: true
---

# YAML lint component

This component manages linting of YAML files. By default this component applies a configuration with reasonable settings for software projects.

## Usage

### Example with one custom setting

* Create a new pipeline file

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-yaml@stable
```

* Create a file `.yamllintrc.yaml` to customize the [configuration](https://github.com/adrienverge/yamllint).

```yaml
---
extends: default
```

## Validate files against a schema

Set `schema` to a local JSON, JSON5, YAML, or CommonJS schema file. The shared
finder passes every file selected by `path`, `patterns`, and `ignore-from-file`
to both `yamllint` and AJV.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-yaml@stable
  inputs:
    schema: schemas/helm.json
    path: chart
    patterns:
      - Chart.yaml
      - values.yaml
    ignore-from-file:
      - .gitignore
      - .yamlignore
```

`schema` can also be an HTTP(S) URL that returns a JSON schema. Schema validation
is skipped when `schema` is empty.

## Run multiple lint jobs

Set `name` to a unique value for each include to avoid replacing another lint
job. The default name is `yaml`, which preserves the existing `lint:yaml`
job. Each custom name creates a `lint:<name>` job.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-yaml@stable
  inputs:
    name: yaml-application
    path: config
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-yaml@stable
  inputs:
    name: yaml-fixtures
    path: fixtures
```

This creates separate `lint:yaml-application` and `lint:yaml-fixtures` jobs.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline fail if the test fails?</td><td>true</td><td>boolean</td></tr>
<tr><td>config-file</td><td>The contents of the configuration file, if none exists.</td><td>---
extends: default
ignore:
  - '**/templates/**'
  - '**/node_modules/**'
  - 'release/**'
rules:
  indentation:
    level: warning
  line-length:
    level: warning
  document-start:
    level: warning
  new-line-at-end-of-file:
    level: warning
</td><td>string</td></tr>
<tr><td>config-file-path</td><td>The path of the configuration file.</td><td>.yamllint.yaml</td><td>string</td></tr>
<tr><td>ignore-from-file</td><td>Gitignore-style files used to exclude discovered files.</td><td>[".gitignore",".yamlignore"]</td><td>array</td></tr>
<tr><td>name</td><td>The name of the lint job. Use a unique name for each component instance.</td><td>yaml</td><td>string</td></tr>
<tr><td>opts</td><td>The options to pass to yamllint.</td><td></td><td>string</td></tr>
<tr><td>path</td><td>The path to lint.</td><td>.</td><td>string</td></tr>
<tr><td>patterns</td><td>File name patterns passed to the shared file finder.</td><td>["*.yaml","*.yml"]</td><td>array</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"exists":["**/*.yaml","**/*.yml"],"when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>schema</td><td>Local schema path or HTTP(S) schema URL. Empty disables schema validation.</td><td></td><td>string</td></tr>
</table>
