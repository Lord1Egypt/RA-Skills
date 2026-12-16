# Verifying the live release

Examples use Git and the GitHub CLI. Adapt them to your host or registry (`npm view`, `pip download`, `go list -m`
and so on). All steps are read-only.

```sh
# 1. The tag resolves to the pinned commit (the ^{commit} peels annotated tags)
git fetch --tags origin
test "$(git rev-parse "vX.Y.Z^{commit}")" = "<pinned-commit>" && echo tag ok

# 2. The published asset matches the recorded digest
gh release download vX.Y.Z --pattern '<asset>' --dir "$(mktemp -d)"
sha256sum <downloaded-asset>      # compare with the digest in your release record

# 3. The site's live download link serves the same bytes
curl -fsSL -o "$(mktemp)" '<download-url>'   # then hash it and compare again
```

## Test the checks themselves

Run the same script against a deliberately wrong tag and a wrong link before the release. A check that cannot fail
proves nothing. On any mismatch, hold the announcement and report which URL or digest differed.
