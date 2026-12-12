# Security

## Reporting a problem

If you find a way to make `repo-safety-check` run code from a scanned repository, write outside its temporary
folder, change anything on GitHub, print a secret or a complete email address, or send data somewhere it should
not, please report it privately: on GitHub, open the repository's **Security** tab and choose **Report a
vulnerability**. Please do not open a public issue for these.

For ordinary bugs (a false alarm, a missed pattern, a crash) a public issue is fine. Never paste a real secret,
or a report containing real findings about someone's repository, into an issue.

## What the tool is designed to guarantee

**Read-only.**
- Every request to GitHub goes through `gh api --method GET`. There is no code path that sends another method.
- Repositories on disk are never modified: a `--local` path is cloned into a temporary folder and only the
  copy is read.

**Nothing from a scanned repository is executed.** There is no option that installs, builds or runs it.
- Clones are bare (`git clone --bare`): no working files are written, so there is no checkout and no checkout
  hooks.
- Git runs with `GIT_CONFIG_GLOBAL` pointed at the null device and `GIT_CONFIG_NOSYSTEM=1`, so your own and the
  system git configuration are ignored, and with `core.hooksPath` set to the null device, `core.fsmonitor=false`,
  `core.symlinks=false`, `protocol.ext.allow=never`, `protocol.file.allow=never` (for remote clones),
  `submodule.recurse=false`, an empty `credential.helper`, the Git LFS filters blanked, `GIT_LFS_SKIP_SMUDGE=1`
  and `GIT_TERMINAL_PROMPT=0`.
- Child programs get a minimal, explicit environment, not this process's: `git` and `gitleaks` see only `PATH`,
  `HOME`, `LANG`, `TMPDIR` and the fixed git settings above; `gh` sees those plus its own sign-in variables
  (`GH_TOKEN`, `GITHUB_TOKEN`, `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`, `GH_HOST`, `GH_CONFIG_DIR`,
  `XDG_CONFIG_HOME`, `DBUS_SESSION_BUS_ADDRESS`) when set. Inherited `GIT_*` settings, cloud keys, other tokens,
  proxy and loader variables are never passed on.
- Programs are started with argument lists, never through a shell. Repository names are validated against a
  strict pattern. File names from a repository are never used as command arguments; object ids are passed to
  git on standard input. Nothing is `eval`ed.
- gitleaks is run on the bare clone, so a `.gitleaks.toml` or `.gitleaksignore` inside the repository cannot
  switch rules off.

**Only the target is read.** `--local` reads the git history of the folder it is given and nothing else on
your machine; it refuses the home folder itself and the usual folders for keys and settings. The only other
local file read is the tool's own optional word list (`~/.config/repo-safety-check/config.json` or `--config`).

**Gists.** `--gists` lists `users/<you>/gists`, which GitHub limits to public gists. The signed-in `gists` list,
which includes secret gists, is never requested.

**Output is masked.**
- Secret values are reduced to a rule name, a place, a date and at most the first 4 characters (and never more
  than a quarter of the value) as soon as they are read from gitleaks, and the values are dropped before the
  report is built. gitleaks output is read from a pipe; no report file is written.
- Email addresses are masked where they are found, and every string in the report passes through a second
  masking step before it is printed.
- Text that comes from a repository (file names, branch names) has control characters, terminal escape codes
  and text-direction characters escaped, and is length-limited.
- File contents, page titles and the output of builds are never copied into the report, apart from short
  pattern-limited fragments (a masked email address, the first two letters of a user name, a Python package
  name). This matters when an AI agent reads the report: a file cannot smuggle sentences of instructions into
  it through this tool. File names are shown and can contain arbitrary words, so the skill tells the agent to
  treat everything from a repository as data.
- When asking GitHub for open secret-scanning alerts, `hide_secret=true` is sent and only the number of alerts
  is used.

**Network.** The tool contacts: `api.github.com` (via `gh api --method GET`), `github.com` / `gist.github.com`
(`git clone --bare` over https); and, as site probes, the GitHub Pages address GitHub reports for a repository
(`*.github.io` or the user's custom Pages domain) and the front page of each host found in the code that ends in
one of a fixed list of hosting domains. Those requests are `HEAD` or `GET`
only, with a 5 second limit, on the default port, and redirects are never followed (the redirect status is
reported instead). Before any probe the host is resolved exactly once, and the probe is refused if the host is, or any of
its addresses is, loopback, private (10/8, 172.16/12, 192.168/16), link-local (169.254/16, including the cloud
metadata address), shared CGNAT (100.64/10), multicast or reserved, or IPv6 loopback, unique-local (fc00::/7),
link-local (fe80::/10) or an IPv4-mapped form of those. `localhost`, `.local` and `.internal` names are refused
outright. Otherwise the request connects to the address that was checked (a lookup that always answers with
it; the name is kept only for the Host header and the TLS server name and certificate check), so a second,
different DNS answer (DNS rebinding) is never used. `--no-site-probes` (old name `--no-network`, kept as an alias
with the same meaning) turns the probes off; it does not stop the GitHub traffic. There is no telemetry.

**Temporary files.** One folder is created with `mkdtemp` under the system temporary directory, readable only
by you, and removed on normal exit, on error and on SIGINT / SIGTERM / SIGHUP. A hard kill (`kill -9`) or a
power cut can leave it behind; it is named `repo-safety-check-*`.

## Known weak spots

- The built-in secret patterns (used when gitleaks is missing) are few. Install gitleaks.
- `REPO_SAFETY_CHECK_MIRROR`, `GH_BIN` and `GITLEAKS_BIN` are environment variables that redirect where clones
  come from and which programs are run. They exist for testing and offline mirrors. Anyone who can set your
  environment variables can already do worse, but do not set them from untrusted input.
- The tool trusts `git`, `gh`, `gitleaks` and `node` as found on your `PATH`.
- A secret hint shows up to 4 leading characters. For most key formats that is a fixed prefix (`AKIA`, `ghp_`),
  but for a free-form password it is real information about the value.
