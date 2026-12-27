---
tags:
  - ansible
  - molecule
  - review
---

# Review Molecule component

Use this component when a Molecule scenario must keep its instances and shared
state between separate start and stop GitLab jobs. It uses the same
initialization and scenario discovery code as the `ansible-molecule` component.

## Usage

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/review-molecule@stable
    inputs:
      environment: review/$CI_COMMIT_REF_SLUG
```

Omit `scenarios` or set `scenarios: []` to run the whole suite in one Molecule
invocation per action:

- `molecule:start` runs `molecule test --destroy=never --all`.
- `molecule:stop` and failed-start cleanup run `molecule destroy --all`.

Molecule discovers scenarios using `molecule-glob`. With `shared_state: true`,
the `default` scenario creates the review environment once and destroys it
after the review. You do not need to add `--all` to `args`.

To run scenarios separately, list them explicitly, for example
`scenarios: [default, cdn]`. Set `molecule-glob` and matching `rules` for a
traditional `molecule/*/molecule.yml` project layout.

## Cleanup timing

The stop job runs in GitLab's built-in `.post` stage after all ordinary
stages, even if a test fails. Put tests in an earlier stage because jobs in
`.post` can run in parallel. Custom `rules` still control when the jobs run.

**Deprecated:** Remove `needs-stop` to use stage ordering. A nonempty list
still lets cleanup start as soon as the start job and the listed jobs finish,
and adds a non-blocking deprecation warning. An empty list adds no warning.

By default, scheduled pipelines are excluded. Both jobs check for scenarios
matching `path` and `molecule-glob` unless a custom rule matches first.

If the start job fails, its `after_script` destroys resources while the
local Molecule state is still available.

## Pass public values to downstream jobs

The start job publishes `$CI_PROJECT_DIR/review.env` as a GitLab dotenv
report. Its after-script creates the file if missing and preserves existing
values. Write one `KEY=value` per line from a local Molecule task, for example:

```yaml
- name: Publish the public review URL
  ansible.builtin.lineinfile:
    path: "{{ lookup('ansible.builtin.env', 'CI_PROJECT_DIR') }}/review.env"
    create: true
    mode: "0644"
    regexp: "^REVIEW_FRONT_DOOR_URL="
    line: "REVIEW_FRONT_DOOR_URL={{ front_door_url }}"
  delegate_to: localhost
```

With component input `name: int`, consume the variable directly in a later job:

```yaml
check-url:
  needs:
    - job: int:start
      artifacts: true
  script:
    - test -n "$REVIEW_FRONT_DOOR_URL"
```

No manual sourcing or extra artifact path is needed. This dependency also
downloads the start job's regular artifacts. Never put secrets in the report.

## Shared state and dependencies

Only the repository-local `.ansible/` dependency directory is cached.
The start job updates the pipeline-specific cache; the stop job only reads it.

The start job passes the project's `.molecule/` directory, including
`MOLECULE_EPHEMERAL_DIRECTORY`, exclusively through a short-lived artifact.
The stop job downloads it through `dependencies` in `.post`, so cleanup
does not require a shared cache. Direct artifact downloads are disabled
because Molecule state can contain ephemeral SSH keys.
Before persistence, the start job removes the temporary Ansible Galaxy token and
makes generated state readable by the GitLab Runner helper.

With an empty selection, the component passes the same ephemeral directory
and `RESOURCE_NAMESPACE` to the whole suite. If your scenarios need isolated
directories or resource names, list them explicitly.

For explicit lists, the component uses a separate directory per scenario.
When you set `RESOURCE_NAMESPACE`, the component appends the scenario name to
the value while each lifecycle action runs. For example, a base value of
`ci-123-review` becomes `ci-123-review-default` for the `default` scenario.
Underscores in the scenario name become hyphens in the resource namespace.
For example, `podman_compose` becomes `ci-123-review-podman-compose`.
Molecule still uses the original scenario name for its state directory and
commands. The start and stop jobs use the same namespace for each scenario.
Keep the base value short enough for the provider's hostname limit after the
scenario and platform names are appended.

The default image uses Podman with the VFS storage driver. The runner must allow
nested containers; use `tags` to select an appropriate runner. Do not store
credentials in Molecule state because job artifacts are not secret stores.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>args</td><td>Additional whitespace-separated arguments passed to every Molecule command.</td><td></td><td>string</td></tr>
<tr><td>environment</td><td>GitLab review environment name.</td><td>int</td><td>string</td></tr>
<tr><td>environment-url</td><td>Optional URL exposed by the review environment.</td><td>$CI_ENVIRONMENT_URL</td><td>string</td></tr>
<tr><td>image</td><td>Ansible execution-environment image with Molecule and Podman.</td><td>$&#123;CI_TOOLS_REPO&#125;/ansible-ee:$&#123;CI_TOOLS_COMPONENT_VERSION&#125;</td><td>string</td></tr>
<tr><td>molecule-glob</td><td>Scenario discovery glob relative to path.</td><td>extensions/molecule/**/molecule.yml</td><td>string</td></tr>
<tr><td>name</td><td>Name prefix for the start and stop jobs.</td><td>molecule</td><td>string</td></tr>
<tr><td>needs-start</td><td>Jobs that must complete before the start job.</td><td>[]</td><td>array</td></tr>
<tr><td>needs-stop</td><td>Deprecated. Omit this input to wait for all ordinary stages before cleanup.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Ansible project or collection root.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when the start and stop job runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;]</td><td>array</td></tr>
<tr><td>scenarios</td><td>Scenario names to run separately. An empty array runs each action once with --all.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td>Pipeline stage for the start job.</td><td>test</td><td>string</td></tr>
<tr><td>tags</td><td>Runner tags required by the lifecycle jobs.</td><td>[]</td><td>array</td></tr>
<tr><td>timeout</td><td>Maximum duration of each lifecycle job.</td><td>2h</td><td>string</td></tr>
</table>
