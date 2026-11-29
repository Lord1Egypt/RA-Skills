---
title: Markdown lint component
tags:
  - quality
hide_title: true
---

# Markdown lint component

This component manages linting of markdown files. By default this component applies a configuration with reasonable settings for software projects.

Hint: You can also use markdown lint with the pre-commit component. See [pre-commit](https://ci-tools.xrow.de/Components/pre-commit) for more information.

## Usage

### Example with one custom setting

This will skip to skip rule `MD013`.

* Create a new pipeline file

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/lint-markdown@stable
```

* Create a file `.markdownlint.yaml` to skip rule `MD013`.

```yaml
# Default state for all rules
default: true
extends: null
MD013: false
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline fail if the test fails?</td><td>true</td><td>boolean</td></tr>
<tr><td>config-file</td><td>The contents of the lint markdown configuration file, if none exists. See https://github.com/igorshubovych/markdownlint-cli?tab=readme-ov-file#configuration</td><td># Default state for all rules
default: true
# Path to configuration file to extend
extends: null
# Disabled due to https://github.com/DavidAnson/markdownlint/issues/535
MD013: false
</td><td>string</td></tr>
<tr><td>ignore-file</td><td>The contents of the lint markdown ignore file, if none exists. See https://github.com/igorshubovych/markdownlint-cli?tab=readme-ov-file#ignoring-files</td><td>node_modules
vendor
</td><td>string</td></tr>
<tr><td>name</td><td>The name of the job.</td><td>markdown</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>The path to the markdown files.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The jobs that this job depends on.</td><td>[&#123;"exists":["**/*.md"],"when":"always"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The name of the stage.</td><td>lint</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
