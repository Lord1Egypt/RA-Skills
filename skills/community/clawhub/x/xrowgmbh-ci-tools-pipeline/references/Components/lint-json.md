---
title: JSON lint component
hide_title: true
---

# JSON lint component

This component uses AJV to lint discovered JSON files and can validate them
against a local or remote JSON schema. The shared file finder accepts configurable
file-name patterns and gitignore-style exclusion files.

## Usage

### Lint JSON files

* Create a new pipeline file

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-json@stable
```

AJV applies a permissive schema during linting, so arbitrary JSON values are
accepted while malformed JSON fails the job. By default, the finder searches for
`*.json` below `path` and honors `.gitignore` and `.jsonignore`. The job succeeds
when no matching files exist.

## Validate files against a schema

Set `schema` to a local JSON, JSON5, YAML, or CommonJS schema file. All files
selected by `path`, `patterns`, and `ignore-from-file` are validated.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-json@stable
  inputs:
    schema: schemas/application.json
    path: config
    patterns:
      - "*.json"
    ignore-from-file:
      - .gitignore
      - .jsonignore
```

Use an HTTP(S) URL to load a JSON schema:

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-json@stable
  inputs:
    schema: https://json.schemastore.org/chart.json
    path: chart
    patterns:
      - Chart.yaml
```

Schema validation is skipped when `schema` is empty.

## Run multiple lint jobs

Set `name` to a unique value for each include to avoid replacing another lint
job. The default name is `json`, which preserves the existing `lint:json`
job. Each custom name creates a `lint:<name>` job.

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-json@stable
  inputs:
    name: json-application
    path: config
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-json@stable
  inputs:
    name: json-fixtures
    path: fixtures
```

This creates separate `lint:json-application` and `lint:json-fixtures` jobs.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline fail if the test fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>ignore-from-file</td><td>Gitignore-style files used to exclude discovered files.</td><td>[".gitignore",".jsonignore"]</td><td>array</td></tr>
<tr><td>name</td><td>The name of the lint job. Use a unique name for each component instance.</td><td>json</td><td>string</td></tr>
<tr><td>path</td><td>Root directory searched for files to lint.</td><td>.</td><td>string</td></tr>
<tr><td>patterns</td><td>File name patterns passed to the shared file finder.</td><td>["*.json"]</td><td>array</td></tr>
<tr><td>schema</td><td>Local schema path or HTTP(S) schema URL. Empty disables schema validation.</td><td></td><td>string</td></tr>
</table>
