# Ansible lint component

Runs `ansible-lint` for an Ansible project or collection. The component searches from the configured `path` up to the repository root for `ansible.cfg`, local sibling collections, Python dependency files, and Ansible `requirements.yml` or `requirements.yaml` files. Ansible Galaxy dependencies are installed below `.ansible/`, which is cached between pipeline runs.

The component tests lint both a nested collection playbook and a project-root playbook that use a local collection role. Separate jobs exercise collection-level and project-level discovery.

## Run Ansible lint before committing

Install [pre-commit](https://pre-commit.com/#install) and Python 3.14, which the pinned hook requires. Then create `.pre-commit-config.yaml` in the repository root:

```yaml
---
repos:
  - repo: https://github.com/ansible/ansible-lint
    rev: v26.9.0
    hooks:
      - id: ansible-lint
```

Install the Git hook and check the complete repository:

```bash
pre-commit install
pre-commit run --all-files
```

The hook exits with an error when `ansible-lint` reports a violation. Pin `rev` to the release used by your project and update it deliberately.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>allow-failure</td><td>Should the pipeline continue if linting fails?</td><td>false</td><td>boolean</td></tr>
<tr><td>args</td><td></td><td>-v</td><td>string</td></tr>
<tr><td>environment</td><td>The environment name for variables e.g. to unlock secrets.</td><td>int</td><td>string</td></tr>
<tr><td>image</td><td>The image to use for the job.</td><td>$&#123;CI_TOOLS_REPO&#125;/ansible-ee:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>name</td><td></td><td>ansible</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Ansible project root</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_PIPELINE_SOURCE == \"merge_request_event\"","when":"always"&#125;,&#123;"when":"always"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job will belong to.</td><td>lint</td><td>string</td></tr>
</table>
