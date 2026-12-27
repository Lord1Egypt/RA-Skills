---
tags:
  - review
  - ansible
---

# Review Ansible

Creates and removes a GitLab review environment with project-owned Ansible playbooks.

The component runs both playbooks in the CI Tools Ansible execution-environment image, initializes SSH through `ci_ssh_init`, and serializes start and stop operations with a resource group.

## Basic review environment

Keep the inventory and playbooks in the application repository:

```yaml
# playbooks/start-review.yml
---
- name: Deploy review application
  hosts: review
  become: true
  tasks:
    - name: Start the application
      ansible.builtin.service:
        name: my-application
        state: started
```

```yaml
# playbooks/stop-review.yml
---
- name: Remove review application
  hosts: review
  become: true
  tasks:
    - name: Stop the application
      ansible.builtin.service:
        name: my-application
        state: stopped
```

Include the component and point it at the inventory and playbooks:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/ansible-molecule@$CI_COMMIT_SHA
    inputs:
      name: review
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/review-ansible@$CI_COMMIT_SHA
    inputs:
      name: review
      environment: review/$CI_COMMIT_REF_SLUG
      inventory: inventories/review
      review-domain: $CI_ENVIRONMENT_SLUG.apps.example.com
      start-playbook: playbooks/start-review.yml
      stop-playbook: playbooks/stop-review.yml
      needs-start:
        - job: molecule:review
          artifacts: false
```

This creates `molecule:review`, `review:start`, and `review:stop`. The start job
waits for the Molecule scenarios and exposes the environment at
`https://$CI_ENVIRONMENT_HOST`. GitLab registers the stop job as its `on_stop`
action. Scheduled pipelines and semantic version tags are excluded by default.

## CI prerequisites

The selected runner must be able to reach the inventory hosts. Configure the SSH key and host verification values expected by `ci_ssh_init` as protected or masked CI/CD variables, and keep secrets out of the inventory committed to the repository.

The start playbook should:

- create or update only the resources owned by the review environment;
- be idempotent so a retried job converges safely;
- fail when the environment cannot be made ready.

The stop playbook should:

- remove the same resources created by the start playbook;
- tolerate resources that have already been removed;
- avoid deleting shared infrastructure.

## Environment lifecycle

`environment` names the GitLab environment and its resource group. `review-domain` sets `CI_ENVIRONMENT_HOST` and therefore the environment URL. `timeout` controls both the start-job timeout and GitLab's automatic stop interval.

Use `needs-start` for quality gates such as `molecule:review` that must pass before provisioning. Set `tag` when the Ansible jobs require a tagged runner.

## Cleanup timing

The stop job runs in GitLab's built-in `.post` stage after all ordinary
stages, even if a test fails. Put tests in an earlier stage because jobs in
`.post` can run in parallel. Custom `rules` still control when the jobs run.

**Deprecated:** Remove `needs-stop` to use stage ordering. A nonempty list
still lets cleanup start as soon as the start job and the listed jobs finish,
and adds a non-blocking deprecation warning. An empty list adds no warning.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>environment</td><td>GitLab environment prefix.</td><td>int</td><td>string</td></tr>
<tr><td>inventory</td><td>Inventory file for the review environment.</td><td></td><td>string</td></tr>
<tr><td>name</td><td>Name of the review job. Used to name the start and stop jobs.</td><td>review</td><td>string</td></tr>
<tr><td>needs-start</td><td>The jobs that the start job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>needs-stop</td><td>Deprecated. Omit this input to wait for all ordinary stages before cleanup.</td><td>[]</td><td>array</td></tr>
<tr><td>review-domain</td><td></td><td>$CI_ENVIRONMENT_SLUG.review.xrow.net</td><td>string</td></tr>
<tr><td>rules</td><td>The rules to determine when to run the review process.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;,&#123;"if":"$CI_COMMIT_TAG =~ $CI_PATTERN_SEMVER","when":"never"&#125;,&#123;"when":"always"&#125;]</td><td>array</td></tr>
<tr><td>stage</td><td>Pipeline stage for the start job.</td><td>test</td><td>string</td></tr>
<tr><td>start-playbook</td><td>Playbook for starting the review</td><td>playbooks/start-review.yml</td><td>string</td></tr>
<tr><td>stop-playbook</td><td>Playbook for stopping the review</td><td>playbooks/stop-review.yml</td><td>string</td></tr>
<tr><td>tag</td><td></td><td></td><td>string</td></tr>
<tr><td>timeout</td><td></td><td>1h</td><td>string</td></tr>
</table>
