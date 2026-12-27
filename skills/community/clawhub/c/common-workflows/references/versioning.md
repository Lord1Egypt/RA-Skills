# Versioning

A new repository starts at version 1.0.0, alpha, with nothing released yet. How
that is written depends on what the ecosystem accepts.

## The first version

1. **The request, or `version.first` in the settings, gives a version or a
   scheme:** check it against the ecosystem's rules (the table below). Keep it
   when it is valid. Otherwise write the same meaning in the ecosystem's form,
   and say in the report what changed and why.
2. **Neither gives one** (`version.first` is `auto`): find the ecosystem's
   versioning, the one its package manager or language expects.
   - **Common versioning:** it takes `MAJOR.MINOR.PATCH` with a semver
     pre-release suffix. The first version is **`1.0.0-alpha.0.0.0`**.
   - **Corrected versioning:** it does not. The first version says the same
     thing (1.0.0, alpha, the inner counters at zero) in the ecosystem's own
     form, such as PEP 440's **`1.0.0a0`**.
3. Say in the report which row of the table was used.

An existing version is never changed to fit this. The rules are for a project
that has none.

## The ecosystems

| Ecosystem | Where the version lives | Semver pre-releases | First version | Versioning |
| --- | --- | --- | --- | --- |
| npm: Node, a browser app with a `package.json` | `"version"` in `package.json` | yes | `1.0.0-alpha.0.0.0` | common |
| Rust (Cargo) | `version` in `Cargo.toml` | yes | `1.0.0-alpha.0.0.0` | common |
| Dart and Flutter (pub) | `version:` in `pubspec.yaml` | yes | `1.0.0-alpha.0.0.0` | common |
| .NET (NuGet, SemVer 2.0) | `<Version>` in the `.csproj` | yes | `1.0.0-alpha.0.0.0` | common |
| Go modules | the git tag, with a `v` | yes | tag `v1.0.0-alpha.0.0.0` | common |
| Python (PEP 440) | `version` in `pyproject.toml`, or the module attribute it points at | no: one number after `a`, `b` or `rc` | `1.0.0a0` | corrected |
| No manifest: a page, a script | none; the changelog heading only | treated as semver | `1.0.0-alpha.0.0.0` | common |

- **Python:** `1.0.0-alpha.0.0.0` is not a version under PEP 440; it is rejected,
  not normalized. Write the normalized form, `1.0.0a0`, everywhere it appears
  (the manifest, the module's `__version__`, the changelog).
- **npm:** publishing a pre-release needs a tag of its own,
  `npm publish --tag alpha`, so that `npm install` does not hand it to everyone.
- **A VS Code extension:** the Marketplace takes `MAJOR.MINOR.PATCH` only, with
  pre-release as a publishing flag, so ask before publishing there.
- **An ecosystem not in the table:** read its rules, then pick common or
  corrected the same way, and say which.

## Checking a version

```shell
npx --yes semver 1.0.0-alpha.0.0.0
python -c "from packaging.version import Version; print(Version('1.0.0a0'))"
```

`semver` prints the version when it is valid semver, and exits 1 when it is not.
`packaging` prints the normalized form, and fails on a version PEP 440 rejects
(`pip` carries a copy as `pip._vendor.packaging`).

## The next version

The finished items decide the step: each came from a section of `TODO.md` that
states one (`Next version: minor.`), and the biggest step of them all is taken
once. Without a roadmap, a breaking change is `major`, a new feature `minor`, a
fix `patch`.

The shape of the version stays the same:

| Current | Patch | Minor | Major |
| --- | --- | --- | --- |
| `1.4.2` (a release) | `1.4.3` | `1.5.0` | `2.0.0` |
| `1.0.0-alpha.0.0.0` (nested) | `1.0.0-alpha.0.0.1` | `1.0.0-alpha.0.1.0` | `1.0.0-alpha.1.0.0` |
| `1.0.0a0` (PEP 440 counter) | `1.0.0a1` | `1.0.0a1` | `1.0.0a1` |

- A nested suffix keeps its `1.0.0` core until the suffix is dropped at the
  first release, `1.0.0`. Dropping it is the owner's decision, so ask.
- Below `1.0.0` without a suffix, a breaking change moves the minor number:
  `0.3.1` to `0.4.0`.
- Write the new version in the manifest, its lock file and the changelog
  together. `npm version <version> --no-git-tag-version` does the first two for
  npm.
- The tag (`v<version>`), the release and the package are published only when
  the request asks for them.
