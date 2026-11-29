# MegaLinter component

Runs [MegaLinter](https://megalinter.io/) through the official container entrypoint and publishes the `megalinter-reports` folder as a job artifact.
The job has no CI bootloader dependency, so the pinned upstream image can run without extra package-manager tools such as `jq`.

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/megalinter@stable
    inputs:
      stage: lint
      validate-all-codebase: false
```

## Inputs

- `name`: job name. Defaults to `megalinter`.
- `stage`: job stage. Defaults to `lint`.
- `image`: pinned MegaLinter image. Defaults to `ghcr.io/oxsecurity/megalinter:v9.4.0`.
- `path`: directory to scan. Defaults to `$CI_PROJECT_DIR`.
- `validate-all-codebase`: set `VALIDATE_ALL_CODEBASE` for MegaLinter. Defaults to `false`.
- `disable-errors`: set `DISABLE_ERRORS` for report-only runs. Defaults to `false`.
- `allow-failure`: GitLab `allow_failure`. Defaults to `false`.
- `parallel-process-number`: limits MegaLinter parallelism via `PARALLEL_PROCESS_NUMBER`. Defaults to `4`.
- `needs`, `tags`, `rules`: standard GitLab job controls.

## Component input reference

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline continue if MegaLinter fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>disable-errors</td><td>Keep the job green while still publishing reports.</td><td>false</td><td>boolean</td></tr>
<tr><td>image</td><td>Pinned MegaLinter image to run.</td><td>ghcr.io/oxsecurity/megalinter:v9.4.0</td><td>string</td></tr>
<tr><td>name</td><td>Name for the MegaLinter job.</td><td>megalinter</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>parallel-process-number</td><td>Maximum number of linters MegaLinter may run in parallel.</td><td>4</td><td>number</td></tr>
<tr><td>path</td><td>Path MegaLinter should scan.</td><td>$CI_PROJECT_DIR</td><td>string</td></tr>
<tr><td>rules</td><td>The rules that control when the MegaLinter job runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"when":"on_success"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job belongs to.</td><td>lint</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>validate-all-codebase</td><td>Validate the full codebase instead of only changed files.</td><td>false</td><td>boolean</td></tr>
</table>
