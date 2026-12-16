# Version and pinned candidate

## Version

- Bump the version before building anything for the release: manifest and lockfile together, in one commit.
- Measure what changed since the last release (commits, features, data format) and propose the version with those
  numbers.
- A change to the saved-data format that stops old files opening is a larger version step than the commit count
  suggests.

## Pin the candidate

- Record the commit, version, expected test scope and package digest.
- Build from exactly that commit while the branch keeps moving.
- A fix found during qualification makes a new candidate: a new commit, package and proof, on a release branch if the
  project uses them.
