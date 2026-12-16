---
name: ship-release
description: Publishes a software release in the right order - version, changelog, pinned candidate, tested assets, tag, then verification of the live download. Use when releasing, tagging, publishing to a code host or package registry, writing release notes or a changelog, or planning code signing.
---

# Ship a release

Publishing is hard to undo. Start and publish a release only when whoever owns it has said go. The project's own
release process wins, and an example here is not permission to tag, push, upload or announce. A build that has not
passed [check-release-candidate](../check-release-candidate/SKILL.md) does not reach this step. If the project never
publishes anything others install or download, none of this applies.

## The work

In this order:

1. **Version,** if the project has versions: its scheme (semantic versioning if none), set before building anything
   for the release.
2. **Pin the candidate:** the commit, version, expected test scope and package digest, built from exactly that commit.
   Details for both: [references/version-and-candidate.md](references/version-and-candidate.md).
3. **Changelog,** written against the final candidate, not from memory of the work
   ([references/changelog.md](references/changelog.md)). If writing it changes the source, rebuild and recheck.
4. **Assets:** build them once from the pinned commit; the downloadable bytes must match the tested checksums.
   If the host makes releases immutable (check yours), published assets cannot change afterwards: attach every tested
   asset to a draft first.
5. **Hygiene:** scan the whole history for secrets, list licences and notices for every bundled dependency, font and
   icon, and check that no machine names, paths, personal names or private quotes are in the tree, the history or the
   artifacts ([references/public-hygiene.md](references/public-hygiene.md)).
6. **Tag the checked commit** explicitly, at publishing time.
7. **Update every place a reader looks,** from the same checked build: README, home page description and screenshots,
   docs (menus, keys, commands), the changes page, the registry or store listing, every page that names a version.
   Read each as a newcomer and list what still describes the previous release.
8. **Verify the live release** ([references/verify-live-release.md](references/verify-live-release.md)).

## Traps

- Notes link the checksum file and the exact commit. They do not copy a hash: notes stay editable and a copy can
  drift.
- Sign binaries and installers with a timestamp where your platform expects it; unsigned installers trigger strong
  warnings. Signing rules and prices change, so check the current ones.

## Done when

- The tag, resolved to its commit, equals the pinned commit.
- The downloaded asset's SHA-256 equals the recorded digest.
- After a site deploys, its live download link, followed as a reader, shows the right version and serves bytes with
  that digest.
- Both checks were tried against a wrong tag and a wrong link first, and rejected them.
- On any mismatch the announcement is held and the report says which URL or digest differed.

## Read more

- [references/when-a-release-breaks.md](references/when-a-release-breaks.md): when a published release turns out to be
  broken.
- [references/version-and-candidate.md](references/version-and-candidate.md),
  [references/changelog.md](references/changelog.md), [references/public-hygiene.md](references/public-hygiene.md) and
  [references/verify-live-release.md](references/verify-live-release.md): at steps 1 and 2, 3, 5 and 8.
