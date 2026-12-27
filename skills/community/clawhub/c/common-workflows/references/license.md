# LICENSE

Two decisions: who holds it, and which license it is. Then the file is written
once, and never rewritten.

## The holder

The holder is the name on the copyright line, `Copyright (c) <year> <holder>`.
Take the first of these that applies:

1. **The request names one.**
2. **`license.holders` has the repository's owner.** The owner is in the
   remote's URL (`git remote get-url origin`), or in the request.
3. **`license.holder`,** for a repository of the user's own account, or one with
   no remote.
4. **Ask.** Propose a name, and write it only after a yes:
   - an organization's repository: the organization's name,
     `gh api orgs/<owner> --jq ".name // .login"`;
   - a person's repository: `git config user.name`.

`gh api users/<owner> --jq .type` prints `Organization` or `User`.

Never write a guess. With nobody to ask, leave the LICENSE out and list it as
left to do. After an answer, offer to keep it in the user's settings file
([configuration.md](configuration.md)), so the question is asked once.

Work done for an employer or a client can belong to them, whoever's account it
sits in. When the request hints at that, ask.

## The license

**The license the settings give (MIT by default), unless a dependency rules it
out.** Read the license of every dependency the project declares for running
(not one used only to develop, test or build it), from its installed manifest,
or from the registry:

| Stack | Installed | Registry |
| --- | --- | --- |
| npm | `node -p "require('./node_modules/<name>/package.json').license"` | `npm view <name> license` |
| Python | `python -c "import importlib.metadata as m; d = m.metadata('<name>'); print(d.get('License-Expression') or d.get('License'))"` | `https://pypi.org/pypi/<name>/json`: `info.license_expression`, `info.license`, the `License ::` classifiers |
| Rust | `cargo metadata --format-version 1`: each package's `license` | `https://crates.io/api/v1/crates/<name>` |
| Go | the module's own LICENSE file (`go mod download -json <module>` gives its folder) | `https://pkg.go.dev/<module>?tab=licenses` |

| The dependency's license | The project's license |
| --- | --- |
| Permissive: MIT, ISC, BSD, Apache-2.0, 0BSD, Unlicense, CC0 | The one in the settings |
| Weak copyleft, as a library: LGPL, MPL | The one in the settings, with a note naming the library |
| Strong copyleft, shipped with the work or linked into it: GPL, AGPL | A compatible license: `GPL-3.0` for GPL-3.0 or "GPL-2.0 or later", `GPL-2.0` for GPL-2.0 only, `AGPL-3.0` for AGPL. Name the dependency and the reason |
| Unknown, missing, or custom | Ask |

- No dependencies: the one in the settings.
- Documents, pictures or data: a code license fits them badly. Offer
  `CC-BY-4.0`, or `CC0-1.0` to give up every right.
- Work that is not to be shared: no open license. Turn the part off, or write
  the notice the user gives.
- Name the dependencies that decided it in the report, and say that this is not
  legal advice.

## Writing the file

**MIT:** [../templates/LICENSE-MIT.txt](../templates/LICENSE-MIT.txt), with
`{{YEAR}}` and `{{HOLDER}}` replaced.

**Any other license:** its official text, unchanged, from GitHub's license list.
The key is the SPDX name in lower case:

```shell
gh api licenses/apache-2.0 --jq .body
gh api licenses --jq ".[].key"
```

Without `gh`, the same text is the `body` at
`https://api.github.com/licenses/apache-2.0`, and most licenses have a page at
`https://choosealicense.com/licenses/`. Never write a license from memory.

| The text holds | Do |
| --- | --- |
| `[year]` and `[fullname]` (MIT, ISC, BSD) | Replace both |
| `[yyyy]`, `[name of copyright owner]` (Apache-2.0), `<year>`, `<name of author>` (GPL, AGPL) | Leave them. They are in the part that shows how to mark a source file |

A license whose text names no holder gets one in the README's License section:
`Apache-2.0. Copyright 2026 Acme Corp. See [LICENSE](LICENSE).`

Then set the manifest's license field to the same SPDX name: `"license"` in
`package.json`, `license` in `pyproject.toml` or `Cargo.toml`.

## An existing LICENSE

Never rewritten. Read every copyright line in it, and compare the holder with
the one the rules above give:

- **The same name,** compared with case: it is right.
- **Any one of its copyright lines names the expected holder:** it is right. An
  earlier line is usually an original author's notice, and it stays.
- **A different name:** report the current holder and the expected one.

**Changing the holder** happens only when the request asks for it: replace the
name on that one copyright line, keep the rest of the line and the file as they
are, and leave the change uncommitted, so it can be reviewed with
`git diff -- LICENSE`.

A holder that differs can be another person's or company's copyright, kept from
a project the repository was copied from. Replacing someone else's copyright
line is never a correction.
