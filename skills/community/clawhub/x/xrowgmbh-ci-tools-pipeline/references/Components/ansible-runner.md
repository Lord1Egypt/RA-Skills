# ansible-runner component

## Usage Example

```yaml
include:
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/common@stable
- component: $CI_SERVER_FQDN/xrow-public/ci-tools/ansible-runner@stable
  inputs:
    environment-host: <value>
    inventory: <value>
    limit: <value>
    playbook: <value>
```

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>environment</td><td>The environment name for variables e.g. to unlock secrets.</td><td>int</td><td>string</td></tr>
<tr><td>environment-host</td><td>Environment host name</td><td></td><td>string</td></tr>
<tr><td>image</td><td>Ansible EE image to use</td><td>$&#123;CI_TOOLS_REPO&#125;/ansible-ee:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>inventory</td><td>Path to the Ansible inventory file.</td><td></td><td>string</td></tr>
<tr><td>limit</td><td>Ansible host pattern used to limit the playbook run.</td><td></td><td>string</td></tr>
<tr><td>name</td><td>Name of the task</td><td>playbook</td><td>string</td></tr>
<tr><td>needs</td><td>The jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td></td><td>.</td><td>string</td></tr>
<tr><td>playbook</td><td>Path to the Ansible playbook to run.</td><td></td><td>string</td></tr>
<tr><td>rules</td><td>The rules that this job depends on.</td><td>[&#123;"when":"manual"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job will belong to.</td><td>deploy</td><td>string</td></tr>
<tr><td>timeout</td><td></td><td>2h</td><td>string</td></tr>
</table>
