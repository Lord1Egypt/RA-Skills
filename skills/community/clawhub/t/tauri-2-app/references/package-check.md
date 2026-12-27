# Known security holes and licenses in the packages

Start from Shotcraft: `scripts/check-deps.mjs` asks, `scripts/deps.mjs` holds the rules and `deps.test.mjs` their tests, `scripts/components.mjs` finds what ends up in the app. It needs no tool or package of its own. Change only the list of licenses.

- `https://api.osv.dev/v1/querybatch` takes up to 1000 packages with name, ecosystem (`crates.io`, `npm`) and version, and answers with ids only. Fetch each id from `/v1/vulns/<id>`. Follow `next_page_token`. For 705 packages all of it, `cargo metadata` included, took 11 s.
- Read `Cargo.lock` and `package-lock.json`, build tools included. The app's own crate is the entry without a `source`; leave it out, its name is private.
- Tell what ships from what only builds: `cargo metadata --filter-platform` for each system, following dependencies whose `kind` is null. A hole in the app stops a release, one in a build tool is a note, malware (`MAL-`) stops it anywhere.
- RustSec and GitHub list the same hole twice. Join them by `aliases`. Skip records with `withdrawn`.
- `affected[].database_specific.informational` (`unmaintained`, `unsound`) means a note. A Tauri app on Linux always has some of these, and nobody can act on them.
- A package from git or another registry is in no list. That is a problem to report, not a pass.
- Licenses are expressions with `AND`, `OR`, `WITH` and brackets, and older crates write `OR` as `/`. Check them against a list of allowed ones, not of forbidden ones, so a missing license is noticed.
- No internet is "not checked" with its own exit code, never a pass.
- Accepted holes stand in the script with a reason, and the script says when one is no longer needed.
- Run it from the release script, and in CI on every push and weekly, because holes are found in code that did not change.

Prove it on a copy before trusting a green result: `lodash` 4.17.11 as a dependency and one with `GPL-3.0` must fail, `minimist` 1.2.0 outside the app must be a note, and a wrong address must say "not checked".
