---
name: modrinth-research
description: Find and compare public Modrinth Minecraft mods, modpacks, shaders, resource packs, and plugins by game version, loader, and declared dependencies. Use for Modrinth catalog research, not installation or safety guarantees.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# Modrinth research

Use the bundled helper for this skill's documented routes. Set
`CRAWLORA_API_KEY` in the environment; never put a key in a command argument or
URL. Read [reference/endpoints.md](reference/endpoints.md) for exact parameters.

## Find compatible projects

1. Clarify Minecraft edition, version, loader, project type, and whether the
   project must work client-side, server-side, or both. Do not infer these from
   a game's title or from a project's broad description.
2. Use `/modrinth/tag` to discover current loader, game-version, and category
   values. Search `/modrinth/search` with Modrinth's native facets; groups in
   the JSON facet array are ANDed, while values in one group are ORed. Begin
   with one small result page and use the returned total only for that exact
   query.
3. Resolve selected IDs or slugs with `/modrinth/project`. Compare project
   type, categories, environment, license, update date, downloads, follows,
   and source links. Downloads and follows are source counters, not quality
   ratings.
4. Verify the requested loader and Minecraft version with
   `/modrinth/project/{id}/version`. Compare release channel and publication
   date, then use `/modrinth/version/{id}` when one exact release needs closer
   inspection. Read `/modrinth/project/{id}/dependencies` for required,
   optional, incompatible, or embedded dependencies. Use
   `/modrinth/project/{id}/disclosures` when the user asks about public project
   declarations.

## Report limits

- State the exact game version, loader, project type, and version record that
  support each compatibility claim. Project-level version lists are broader
  than one release's metadata.
- Preserve source labels and dates. A listed project, high download count,
  license field, or absence of a disclosure does not establish that a file is
  safe, compatible with an unlisted setup, or legally suitable.
- Do not download or execute project files, inspect local game folders, or
  claim malware screening. Link to the project page so the user can review the
  current source listing.
- Keep searches bounded to the request. Do not crawl whole catalogs or build
  bulk datasets with this skill.

```sh
scripts/crawlora.sh /modrinth/tag type=loader
scripts/crawlora.sh /modrinth/search query="sodium" index=downloads limit=10
scripts/crawlora.sh /modrinth/project/sodium
scripts/crawlora.sh /modrinth/project/sodium/version loaders='["fabric"]' game_versions='["1.21.1"]'
scripts/crawlora.sh /modrinth/project/sodium/dependencies
```
