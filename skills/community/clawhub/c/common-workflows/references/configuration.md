# Settings

Every default of this skill can be changed, for one repository or for all of
them, without editing the skill. An update of the skill never touches these
files.

## Where they are

| File | Applies to |
| --- | --- |
| `.common-workflows.json`, at the top of the repository | that repository, for everyone who works on it |
| Windows: `%APPDATA%\common-workflows\config.json` | every repository of this user |
| macOS and Linux: `~/.config/common-workflows/config.json`, or under `$XDG_CONFIG_HOME` when it is set | every repository of this user |

- A file holds only the settings it changes. The rest keep their defaults, from
  [../assets/defaults.json](../assets/defaults.json).
- The repository's file wins over the user's file, one setting at a time, and
  the request wins over both.
- The files are plain JSON: double quotes, and no comments.

See what applies, and where it came from:

```shell
node <skill>/scripts/config.mjs
```

It exits with 1 and lists `problems` when a setting is misspelled or has a value
it cannot take. A setting with a problem keeps the value it had.

## The settings

| Setting | Default | Values |
| --- | --- | --- |
| `parts.gitignore`, `parts.manifest`, `parts.license`, `parts.readme`, `parts.todo`, `parts.changelog`, `parts.site`, `parts.graphics` | `true` | `false` leaves the part out, and out of the check |
| `branch` | `main` | the default branch, which the site is deployed from |
| `host` | `github` | `github`, or `other` for any other host or none |
| `templates` | `null` | a folder of your own templates ([below](#your-own-templates)) |
| `license.id` | `MIT` | the license's SPDX name, such as `Apache-2.0`. A dependency can still rule it out ([license.md](license.md#the-license)) |
| `license.holder` | `null` | the name on the copyright line. `null` means ask |
| `license.holders` | `{}` | a holder for each owner that has its own, such as an organization: `{ "acmecorp": "Acme Corp" }`. Wins over `license.holder` |
| `readme.links` | `ctrl-click` | `ctrl-click`, `plain`, or `none` ([readme.md](readme.md#the-links)) |
| `todo.currentItems` | `5` | the most items `## Current` holds |
| `changelog.mode` | `auto` | `released` (versions), `dated` (dates), or `auto` to decide for each project ([todo-and-changelog.md](todo-and-changelog.md#the-release-mode)) |
| `site.generator` | `jekyll` | another generator's name, such as `mkdocs`, `docusaurus` or `vitepress` |
| `site.menu` | `auto` | `side`, `top`, or `auto` to decide by the pages ([github-pages.md](github-pages.md#where-it-goes)) |
| `site.url` | `null` | the site's address, when it is not the host's usual one, such as a custom domain |
| `version.first` | `auto` | the first version, such as `0.1.0`, or `auto` for the ecosystem's form of 1.0.0 alpha ([versioning.md](versioning.md)) |

There is no setting for committing, pushing, publishing or turning Pages on.
Those wait for the request.

## Examples

**One person's defaults**, in the user's file: a holder, so that the skill does
not ask each time, and an organization that holds its own work.

```json
{
  "license": {
    "holder": "Jane Doe",
    "holders": { "acmecorp": "Acme Corp" }
  }
}
```

**A small library**, in the repository's file: no site and no graphics, and a
first version of 0.1.0.

```json
{
  "parts": { "site": false, "graphics": false },
  "version": { "first": "0.1.0" }
}
```

**A company project** on its own domain, with its own templates:

```json
{
  "license": { "id": "Apache-2.0", "holder": "Acme Corp" },
  "templates": "tools/repo-templates",
  "site": { "url": "https://docs.example.com/" },
  "readme": { "links": "plain" }
}
```

## Your own templates

`templates` names a folder. A relative path starts at the folder of the file
that names it. A file there replaces the skill's template of the same name, one
by one: `README.txt`, `CHANGELOG.md`, `gitignore.txt`, `pages.yml` and the rest
of [../templates/](../templates/). A template that is not there falls back to
the skill's.

- Your templates can use the same `{{NAME}}` placeholders, or none.
- `LICENSE-<ID>.txt`, with the license's SPDX name in capitals, such as
  `LICENSE-APACHE-2.0.txt`, is used for that license.

A template repository, or a framework's own scaffolder, comes before any of
this: make the repository with it, then run `align` to add what it leaves out.

```shell
gh repo create acmecorp/demo-app --template acmecorp/service-template --private --clone
npm create vite@latest demo-app
```

The first command makes a repository on GitHub, so it waits for a request that
asks for that.

## Writing a settings file for the user

The `configure` workflow:

1. Say which file fits: the user's file for "always" and "for all my repos",
   the repository's file for "here" and "this project".
2. Read the file when it exists, and change only the settings named. Keep the
   others.
3. Leave out a setting whose value is the default.
4. Run `config.mjs`, and show the settings that changed.

A holder's name in the repository's file is public once it is pushed, as it is
in the LICENSE. On a machine whose global excludes file ignores dotfiles, add
`!.common-workflows.json` to the repository's `.gitignore`.
