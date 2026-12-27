# `.github/workflows/unit-tests.yml`

`cargo test` on macOS, Windows and Ubuntu for every push and PR. Ubuntu needs the GTK and WebKit packages for Tauri to link.

```yaml
name: Unit Tests

on:
  push:
    branches: ['**']
  pull_request:

jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        platform: [macos-latest, windows-latest, ubuntu-latest]
    runs-on: ${{ matrix.platform }}

    steps:
      - uses: actions/checkout@v4

      - uses: dtolnay/rust-toolchain@stable

      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'

      - name: Cache cargo registry + build
        uses: actions/cache@v4
        with:
          path: |
            ~/.cargo/registry
            ~/.cargo/git
            src-tauri/target
          key: ${{ runner.os }}-cargo-${{ hashFiles('src-tauri/Cargo.lock') }}
          restore-keys: |
            ${{ runner.os }}-cargo-

      - run: npm ci

      - name: Install Ubuntu system deps
        if: matrix.platform == 'ubuntu-latest'
        run: |
          sudo apt-get update
          sudo apt-get install -y \
            libgtk-3-dev \
            libayatana-appindicator3-dev \
            librsvg2-dev \
            libwebkit2gtk-4.1-dev \
            pkg-config

      - name: Run Rust tests
        run: cd src-tauri && cargo test --all-features

      - name: TypeScript build
        run: npm run build
```

`fail-fast: false` shows whether a failure is specific to one OS. Drop `--all-features` if the crate has features that conflict.

## Optional: TypeScript-only quick check

A parallel job for fast feedback when the Rust matrix is slow:

```yaml
  typecheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - run: npm ci
      - run: npx tsc --noEmit
```

## Optional: known security holes and licenses

A job on every push and once a week, see [`package-check.md`](../package-check.md).

## Optional: Tag-triggered release workflow

There is no template, because it depends on where the user distributes. Ask for the target (GitHub Releases, R2, S3 or other) before writing one, then:

- Read the CDN URL and signing identities from `secrets.*`.
- Assemble the updater manifest in the shape shown in [`tauri-conf.md`](tauri-conf.md) from each platform's `.sig` file.
- Notarize the macOS build with `xcrun notarytool submit ... --wait`, which adds 5–15 minutes.
