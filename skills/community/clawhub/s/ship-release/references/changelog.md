# Writing the changelog entry

Write the dated entry with the release candidate (or, in a project that keeps no changelog file, the release notes).
Start from the exact previous public version and the source and artifact about to ship. Read the changes between those points alongside the guides and the tested workflows. For a
rewrite, compare the old and new workflows directly: describe what the rewrite carries forward once, then name the
capabilities, defaults and behaviour that actually changed. For a first public release, describe what someone can use
in that build.

## What to look for

- What people can now do: create, open, export, call or automate something new, and meaningful changes to existing
  controls, commands or endpoints.
- How people find and use features: shortcuts, accessibility, clearer errors, changes to ordinary workflows.
- What becomes faster or more reliable: saved work, recovery, slow or constrained devices or servers. Give numbers
  only when the comparison names the workload, the versions and the test conditions.
- Which platforms, install routes, formats, defaults or terms change. Explain removals and changes that need action,
  with a way to keep using old work when one exists.

## Form

One bullet per outcome. Combine patches that produce the same outcome. Use the feature's public name and say what it
does or what the reader can do differently. Leave internal build and test changes out unless they change shipped
behaviour. The opening bullets are a short summary for the release page; they do not replace the detailed list.

```markdown
## VERSION - YYYY-MM-DD

A short description of the release, including a change of scope if there is one.

- One to three highlights for someone seeing this release for the first time.

### Added
- The new capability and what it lets someone do.

### Changed
- The new behaviour, and the old behaviour when knowing both matters.

### Fixed
- The situation where something went wrong and what works now.

### Upgrade notes
Any required step or change to an existing project, script or workflow, with a link to instructions.
```

Omit empty headings. Keep versioned entries as history. Check every claim against the release it describes, and
publish the same approved entry on every release surface.

The section layout follows the widely used Keep a Changelog convention (Added, Changed, Fixed).
