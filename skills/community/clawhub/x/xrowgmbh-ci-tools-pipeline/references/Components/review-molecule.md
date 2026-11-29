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

The component creates `review-molecule:start` and `review-molecule:stop`. The
jobs run these Molecule commands:

- start: `molecule test --destroy=never`
- stop: `molecule destroy`

The start job executes Molecule's complete test workflow and preserves the
instances for the review environment. The stop job destroys those instances.
Set `molecule-glob` and matching `rules` for a traditional
`molecule/*/molecule.yml` project layout. Use `scenarios` to select specific
scenarios; an empty array runs every discovered scenario.

The stop job uses the configured `path` and `molecule-glob` to add a
path-aware `when: always` cleanup rule, so callers can customize the start
`rules` without repeating the cleanup rule. Use `stop-rules` for exclusions or
overrides that must be evaluated before that fallback. Scheduled pipelines are
excluded by default.

If the start job itself fails, its `after_script` destroys resources while the
local Molecule state is still available. The stop job handles successful starts
and failures in later jobs listed through `needs-stop`.

## Shared state and dependencies

Both jobs use the same pipeline-specific GitLab cache key. The cache keeps
the repository-local `.ansible` dependency directory and the selected project's
`.molecule` directory, including `MOLECULE_EPHEMERAL_DIRECTORY`. The start job
updates the cache; the stop job only reads it.

The start job also uploads the `.molecule` directory as a short-lived artifact,
and the stop job downloads it through `needs:artifacts`. This deterministic
handoff keeps cleanup working when a runner has no shared cache. Direct artifact
downloads are disabled because Molecule state can contain ephemeral SSH keys.
Before persistence, the start job removes the temporary Ansible Galaxy token and
makes generated state readable by the GitLab Runner helper. A `needs` chain
prevents destruction before the start job has persisted its state.

Each scenario stores its ephemeral state below a separate scenario-named
directory. This prevents a multi-scenario lifecycle from reusing another
scenario's inventory or instance state while keeping start and stop state
paths stable.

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
credentials in Molecule state because GitLab caches are not secret stores.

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
<tr><td>needs-stop</td><td>Additional jobs that must complete before the stop job.</td><td>[]</td><td>array</td></tr>
<tr><td>path</td><td>Ansible project or collection root.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>Rules controlling when the start and stop job runs.</td><td>[&#123;"if":"$CI_PIPELINE_SOURCE == \"schedule\"","when":"never"&#125;]</td><td>array</td></tr>
<tr><td>scenarios</td><td>Scenario names to run. An empty array runs every discovered scenario.</td><td>[]</td><td>array</td></tr>
<tr><td>stage</td><td>Pipeline stage for all review Molecule jobs.</td><td>test</td><td>string</td></tr>
<tr><td>tags</td><td>Runner tags required by the lifecycle jobs.</td><td>[]</td><td>array</td></tr>
<tr><td>timeout</td><td>Maximum duration of each lifecycle job.</td><td>2h</td><td>string</td></tr>
</table>
