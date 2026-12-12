# Changelog

## 0.1.2

- `--no-site-probes` is the new name of `--no-network`, which only ever turned off the live-site probes.
  `--no-network` still works as a deprecated alias with the same meaning. The docs now list every host
  contacted (api.github.com, github.com / gist.github.com for clones, the user's Pages and hosted-service
  addresses for probes).
- Child programs (git, gh, gitleaks) get a minimal explicit environment instead of this process's: `PATH`,
  `HOME`, `LANG`, `TMPDIR`, fixed git settings, and for gh only its own sign-in variables.
- Site probes resolve the host once, check every address, and connect to the checked address (Host and TLS
  name kept), so DNS rebinding cannot redirect a probe to a private address.
- Removed the "does it work for someone else" checks (package.json validity, lock file, Python requirement
  pinning): outside the audit's purpose.
- README: install examples pinned to `v0.1.2` (no `npx github:`), with how to remove a clone.

## 0.1.1

- Removed `--deep` / `--no-build`: the tool no longer installs, builds or runs anything from a scanned repository.
- Live-site probes never follow redirects and refuse loopback, private, link-local, CGNAT, metadata and IPv6
  local addresses (also when reached through DNS).
- `--gists` requests only the account's public gist list, never the signed-in list that includes secret gists.
- `--local` refuses the home folder and folders of keys or settings.
- Install examples pinned to the `v0.1.1` tag. Skill metadata declares what the skill reads and contacts.

## 0.1.0 (unreleased)

First version.

- Read-only audit of public GitHub repositories: secrets in every commit (gitleaks, with a weaker built-in
  fallback), risky files ever committed, personal details, commit email addresses, GitHub Pages and hosted
  service addresses, GitHub security settings, internal-looking documents.
- `--deep`: install with install scripts off, `npm audit`, and (unless `--no-build`) the project's own build and
  tests in a temporary copy.
- `--local PATH` to check a clone before publishing. `--json` output. `--gists`, `--user`, `--include-forks`,
  `--name`, `--config`, `--no-network`, `--strict`.
- Works as an OpenClaw skill, a Claude Code skill and a plain command.
