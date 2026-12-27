# TODO.md and CHANGELOG.md

One says what comes next, the other what has changed. Both have a fixed shape,
so a person, an agent or a script can work through the roadmap and keep the
changelog from the first day.

## TODO.md

An existing `TODO.md` is left alone. A new one:

```markdown
# Demo Counter TODO

## Current

- [ ] Count up and down with two buttons
  - From: Counter
- [ ] Keep the count between visits
  - From: Counter
- [ ] Reset the count with a reset button
  - From: Counter

## Counter

Next version: minor.
```

[../templates/TODO.md](../templates/TODO.md) is this shape with `{{NAME}}`
placeholders.

### The rules

- **The title** is `# <Project name> TODO`.
- **One item per deliverable** the request names, in the request's order, each a
  short imperative line: `- [ ] Sort the files by size`.
- **Roadmap sections** are level-2 headings named for an area of the work. Each
  opens with one line stating the version step its items earn:
  `Next version: major.`, `Next version: minor.` or `Next version: patch.`. New
  features earn `minor`, fixes `patch`, a breaking change `major`. Most new
  repositories need one section.
- **`## Current`** comes first and holds the next items to work on, from 1 up to
  `todo.currentItems` (5 by default). The items are moved there from their
  section, not copied, and each carries a nested line naming the section it came
  from: `  - From: Counter`. The rest stay in their section. When every item
  fits in `## Current`, the section holds only its `Next version:` line.
- **Chores and documentation items** that earn no version sit in a section that
  opens with `Next version: none.`.
- **`## Complete`** comes last, once there is something in it: a finished item
  moves there with its `From:` line. A new `TODO.md` has none.
- **A feature the same session builds** is checked off (`- [x]`) once it works.

A project that tracks its work in issues keeps doing that. Turn the part off
with `"parts": { "todo": false }`.

## CHANGELOG.md

At the top of the repository, `# Changelog`, with one first entry. An existing
changelog is left alone: its headings already record the mode.

### The release mode

A project either publishes versions (**released**) or only notes what changed and
when (**dated**). `changelog.mode` in the settings decides it when it is not
`auto`. Otherwise ask, in this order:

1. **A changelog, a release or a tag already exists:** the mode is decided. Keep
   it.
2. **The request names a version or a release** (publish to npm, release 1.0, a
   version number): **released**.
3. **A manifest that was there before the skill ran carries a version:**
   **released**. A manifest the skill writes does not count.
4. **Dated** when any of these hold, else **released**:
   - the last commit is more than a year old;
   - it is a page or a browser app that people open instead of installing;
   - it is a learning exercise, notes or a data set.

The manifest carries the first version in either mode
([versioning.md](versioning.md)). A dated project keeps it as it is.

### Released

The heading is the first version and the day's date
([../templates/CHANGELOG.md](../templates/CHANGELOG.md)):

```markdown
# Changelog

All notable changes to Demo CLI are documented in this file. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [PEP 440](https://peps.python.org/pep-0440/).

## [1.0.0a0] - 2026-01-15

### Added

- The repository: README with Getting Started, MIT license, roadmap in
  TODO.md, documentation site and its Pages workflow, logo and icon.
```

For semver, the line names
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) instead.

### Dated

The heading is the date, and one line under the title says that there are no
versions ([../templates/CHANGELOG-dated.md](../templates/CHANGELOG-dated.md)):

```markdown
# Changelog

All notable changes to Demo Counter are documented in this file.

> Release mode: dated - this project does not publish versions, tags, or releases.

## [2026-01-15]

### Added

- The repository: README with Getting Started, MIT license, roadmap in
  TODO.md, documentation site and its Pages workflow, logo and icon.
```

The first entry names only the parts that were made.

### Later entries

- Newest first, under `### Added`, `### Changed`, `### Deprecated`,
  `### Removed`, `### Fixed` or `### Security`.
- One line per change, written for someone who uses the project: what is
  different for them, not which files changed.
- A released project can collect changes under `## [Unreleased]` and rename that
  heading when the version is out.
