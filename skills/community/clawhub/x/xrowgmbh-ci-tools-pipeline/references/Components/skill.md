---
title: Skill component
hide_title: true
---

# Skill component

Publish an OpenClaw skill as a versioned `.skill` file in the publishing project's GitLab Package Registry. The component can also publish tagged releases to ClawHub.

## Publish a skill

Place `SKILL.md` and any scripts, references, or other required files in one directory. The directory name becomes the skill package name. For example, `skills/my-skill` produces the package `skill-my-skill`.

Add the component to the publishing project's `.gitlab-ci.yml`:

```yaml
include:
  - component: $CI_SERVER_FQDN/xrow-public/ci-tools/skill@stable
    inputs:
      owner: my-owner
      slug: my-skill
      path: skills/my-skill
```

Create a tag such as `v1.2.3`. The job creates `release/my-skill-v1.2.3.skill` and uploads it as version `v1.2.3` of `skill-my-skill`. The archive is a ZIP file with `my-skill/SKILL.md` and the skill's supporting files. The job also retains the archive as a pipeline artifact for one week.

The component always publishes the archive to the project's GitLab Package Registry. It also publishes to ClawHub on tagged pipelines when `CLAWHUB_TOKEN` is set. Set `clawhub-enabled: false` if ClawHub publishing is not wanted.

The default rules publish only on tags. If custom rules enable a non-tag run, the version is `0.0.0-<short commit SHA>`. Only letters, digits, dots, hyphens, and underscores are accepted in the archive name and version. The same version identifies the archive and the registry package. Repeating a publication with identical content succeeds without uploading another copy; different content at the same version fails. Do not reuse a version for changed content.

The archive excludes `.git` metadata and its generated `release/` output. Symlinks are rejected so a package cannot read files outside the selected directory.

## Download a specific version

The package is stored in the publishing project's **Package Registry**, not its Container Registry. In a CI job with access to that project, set `PUBLISHER_PROJECT_ID` to its numeric project ID and download the exact version:

```bash
PUBLISHER_PROJECT_ID=123456
SKILL_VERSION=v1.2.3
curl --fail --location \
  --header "JOB-TOKEN: ${CI_JOB_TOKEN}" \
  --output "my-skill-${SKILL_VERSION}.skill" \
  "${CI_API_V4_URL}/projects/${PUBLISHER_PROJECT_ID}/packages/generic/skill-my-skill/${SKILL_VERSION}/my-skill-${SKILL_VERSION}.skill"
unzip -l "my-skill-${SKILL_VERSION}.skill"
```

The listing should contain `my-skill/SKILL.md` and the supporting files. The consuming project's CI job token must be allowed to read packages from the publishing project. Earlier versions remain available at their own versioned URLs.

## Metadata validation

Every package validates the YAML metadata in `SKILL.md` before creating or replacing an
archive, even when Markdown linting is disabled. The selected catalog revision's
`templates/skill/frontmatter.schema.json` defines the JSON Schema contract.

The [Agent Skills specification](https://agentskills.io/specification) requires
`name` and `description`. Names use lowercase letters, digits and single hyphens,
contain at most 64 characters and match the skill directory. Descriptions contain
1–1024 characters; optional compatibility text contains 1–500 characters.
Duplicate YAML keys, unsafe YAML tags and invalid field types are refused.

Standard `metadata` values are strings. The existing OpenClaw `metadata.openclaw`
object is an explicit compatibility extension; other client-specific top-level
fields are preserved. This is not a claim that nested OpenClaw metadata is part
of the vendor-neutral specification.

In a catalog checkout, validate a skill independently with the tools image's
Python dependencies available:

```sh
python3 scripts/bin/skill_metadata.py ./skills/my-skill
```

Successful validation prints the parsed metadata as JSON. Invalid metadata exits
nonzero without replacing an existing `.skill` archive.

## Inputs

<table>
<tr><td>Name</td><td>Description</td><td>Default</td><td>Type</td></tr>
<tr><td>---</td><td>---</td><td>---</td><td>---</td></tr>
<tr><td>clawhub-enabled</td><td>Publish tagged skill releases to ClawHub when CLAWHUB_TOKEN is available.</td><td>true</td><td>boolean</td></tr>
<tr><td>display-name</td><td>Display name for the skill on ClawHub.</td><td>$CI_PROJECT_TITLE</td><td>string</td></tr>
<tr><td>lint-enabled</td><td>Enable linting of SKILL.md and other skill files.</td><td>true</td><td>boolean</td></tr>
<tr><td>name</td><td>Name for the skill job.</td><td>$CI_PROJECT_NAME</td><td>string</td></tr>
<tr><td>needs</td><td>Jobs that this job depends on.</td><td>[]</td><td>array</td></tr>
<tr><td>owner</td><td>Owner for the skill.</td><td></td><td>string</td></tr>
<tr><td>path</td><td>Path to the OpenClaw skill directory. The directory must contain SKILL.md.</td><td>.</td><td>string</td></tr>
<tr><td>rules</td><td>Rules for the skill job. Defaults to tag-only publishing.</td><td>[&#123;"if":"$CI_COMMIT_TAG","when":"on_success"&#125;,&#123;"when":"never"&#125;]</td><td>array</td></tr>
<tr><td>slug</td><td>Slug for the skill.</td><td></td><td>string</td></tr>
<tr><td>stage</td><td>The pipeline stage that the job belongs to.</td><td>deploy</td><td>string</td></tr>
<tr><td>tags</td><td>The runners that this job depends on.</td><td>[]</td><td>array</td></tr>
</table>
