# repo-safety-check

Find out what you published by accident.

`repo-safety-check` looks through your **public** GitHub repositories and tells you, in plain language, about
anything you probably did not mean to share: a password in an old commit, a `.env` file you deleted last year
(it is still there), your home folder path, your real email address on every commit, a test website that is
still online, or planning notes sitting next to your code.

It is **read-only**. It never changes a repository, a file, a setting or who can see what. It reports, and for
each item it prints the exact fix so that you (or your agent, after you say yes) can run it.

It works three ways: as a skill for [OpenClaw](https://github.com/openclaw/openclaw), as a skill for Claude
Code, and as a plain command.

## What a report looks like

Made from fake data:

```text
repo-safety-check 0.1.0: read-only, nothing was changed.

3 repositories checked: 1 needs attention, 2 look fine.

== sam-example/weather-bot: needs attention (2 high, 3 worth a look, 2 tidy-up) ==
https://github.com/sam-example/weather-bot

  HIGH
  1. A secret (AWS access key) is published in this repository; anyone can copy and use it. First
     committed 2025-03-02. It is no longer in the current files, but every old commit still has it.
     Where: .env:1 (committed 2025-03-02)
            starts "AKIA…"; found by gitleaks 8.30.1
     Fix:   Rotate it at the provider first: In the AWS console: IAM > Users > Security credentials,
            make the key inactive, create a new one, then delete the old one. This stays in history:
            rotating the key is the fix, deleting the file is not. Old commits keep a copy: see
            "Removing something for good".
  2. 1 environment file (.env) was committed; these usually hold passwords and API keys.
     Where: .env: deleted, but still in history (first committed 2025-03-02)
     Fix:   Treat every key in it as leaked and rotate each one at its provider first. Then stop
            tracking the file: git rm --cached -- <file> && echo '.env' >> .gitignore && git commit
            -m "Stop tracking .env". Old commits keep a copy: see "Removing something for good".

  WORTH A LOOK
  3. Paths from a personal computer appear in the files (1 user name); they reveal a login name and
     how your machine is laid out.
     Where: /Users/sa*** in src/app.js:14; scripts/backup.sh:3
     Fix:   Replace them with relative paths, ~ or an environment variable. Edit the files to remove
            or generalise it, then commit. Old commits keep a copy: see "Removing something for good".
  4. 1 real email address is stamped on the commits; anyone can read them with "git log".
     Where: sa***@fastmail.example on 41 commits
     Fix:   For future commits: tick "Keep my email addresses private" and "Block command line
            pushes that expose my email" at https://github.com/settings/emails, then run: git config
            --global user.email "1234567+sam-example@users.noreply.github.com". Commits already
            pushed keep the old address unless history is rewritten (git filter-repo --mailmap),
            which changes every commit id; for most people, fixing it going forward is enough.
  5. The code calls 1 hosted service that still answers; a helper you forgot may still be running,
     and it may hold an API key that strangers can now spend.
     Where: https://weather-helper.onrender.com : live (HTTP 200); used in src/app.js:22
     Fix:   Sign in to the hosting provider. If you no longer need the service, delete it there. If
            you do, make sure it does not accept requests from just anyone on behalf of your key.

  TIDY-UP
  6. 1 system file (.DS_Store and similar) was committed; they list the names of files in your
     folders, including ones you did not publish.
     Where: .DS_Store (first committed 2025-03-02)
     Fix:   git rm --cached -- <file> && echo '.DS_Store' >> .gitignore && git commit -m "Remove
            system files"
  7. Dependabot alerts are off, so you are not told when a package this project uses gets a known
     security hole.
     Where: https://github.com/sam-example/weather-bot/settings/security_analysis
     Fix:   gh api --method PUT repos/sam-example/weather-bot/vulnerability-alerts

  Removing something for good: deleting a file or a line only changes the current files. Every old
  commit still has it, and anyone may already have copied it. To erase it from history, use git
  filter-repo (https://github.com/newren/git-filter-repo) and force-push. The quick way to stop new
  copies while you decide is to take the repository out of public view: gh repo edit
  sam-example/weather-bot --visibility private --accept-visibility-change-consequences

== sam-example/dotfiles: looks fine (0 high, 0 worth a look, 0 tidy-up) ==
https://github.com/sam-example/dotfiles

  Nothing found.

== sam-example/recipes: looks fine (0 high, 0 worth a look, 1 tidy-up) ==
...

Not checked:
  - Private repositories: never looked at.
  - Gists (add --gists for your public ones).
  ...
```

## Install

**OpenClaw**

```sh
openclaw skills install @macman321/repo-safety-check@0.1.2          # from ClawHub, this version
openclaw skills install git:macman321/repo-safety-check@v0.1.2       # or this repository at the v0.1.2 tag
openclaw skills list                                                 # it should show as Ready
```

Then ask your agent: "Check my public GitHub repositories for anything I shouldn't have published."

To remove it again, delete the installed folder (`~/.openclaw/workspace/skills/repo-safety-check`). OpenClaw
2026.11 has no uninstall command; the skill list can take a minute to notice.

**Claude Code**

```sh
git clone --branch v0.1.2 --depth 1 https://github.com/macman321/repo-safety-check ~/.claude/skills/repo-safety-check
```

This leaves a copy of the skill (scripts and docs only, pinned to the `v0.1.2` tag) in
`~/.claude/skills/repo-safety-check` until you remove it. Then ask Claude the same thing. To remove it:
`rm -rf ~/.claude/skills/repo-safety-check`.

**Plain command** (no agent)

```sh
git clone --branch v0.1.2 --depth 1 https://github.com/macman321/repo-safety-check
node repo-safety-check/scripts/repo-safety-check.js                      # all your public repositories
node repo-safety-check/scripts/repo-safety-check.js --repo you/project   # just one
```

The clone is pinned to the `v0.1.2` release tag, so the code you run cannot change underneath you; change the
tag on purpose when you upgrade. Delete the `repo-safety-check` folder to remove it.

### What you need

- [Node.js](https://nodejs.org) 20 or newer. There are no npm packages to install.
- `git`.
- The [GitHub CLI](https://cli.github.com) `gh`, signed in once with `gh auth login`. The tool never reads or
  stores your token; it asks `gh` questions.
- Recommended: [gitleaks](https://github.com/gitleaks/gitleaks#installing) (`brew install gitleaks` on macOS).
  Without it, secrets are looked for with a short built-in list of key formats. The report says clearly when
  that weaker scan was used.

## Using it

```text
repo-safety-check                          all your public repositories (not forks, not archived)
repo-safety-check --repo owner/name ...    only these (repeat --repo for more)
repo-safety-check --user NAME              the public repositories of one account
repo-safety-check --local PATH             a clone on this machine, for example before you publish it
                                           (add --repo owner/name to include the GitHub checks)

--json             the same report as JSON, with the same masking
--include-forks    include forks
--gists            also check your public gists (only the public list is requested; secret gists are never read)
--name "First Last"   also look for your real name (repeatable)
--config FILE      a JSON file with words to look for: { "name": "First Last", "words": ["..."] }
                   (read from ~/.config/repo-safety-check/config.json when it exists)
--no-site-probes   do not send HEAD/GET requests to live sites (GitHub is still contacted, see below)
--no-network       deprecated alias of --no-site-probes, same meaning
--strict           exit 1 for tidy-up findings too
--quiet            no progress messages
```

Exit codes: `0` nothing needs attention, `1` at least one High or Worth-a-look finding, `2` it could not run.
Tidy-up findings alone do not make it exit 1 unless you pass `--strict`.

## The checks

Findings are sorted into **High** (act now), **Worth a look** (probably not what you intended, or needs a human
eye) and **Tidy-up** (harmless but untidy, or just good to know).

1. **Secrets.** Every commit on every branch and tag is searched for keys, tokens, passwords and private keys
   using gitleaks. The report shows the kind of secret, the file and line, when it was committed, whether it is
   still in the current files, and at most the first 4 characters. Values that look made up (`REDACTED`,
   `xxxx`, `your-key-here`, `example`) are reported as "probably a placeholder". The fix for a real secret is
   always the same: **rotate it at the provider first**. Deleting the file does not help.
2. **Risky files ever committed**, including ones you deleted later, because they are still in the history:
   `.env` files, `*.pem` and `*.key` (High when a private key is inside), `id_rsa*`, `*.p12` and other key
   stores, `*.sqlite` / `*.db`, `credentials*.json`, `*.mmdb`, Wrangler configs containing an account id,
   `.DS_Store`, a committed `node_modules`, and any file over 10 MB.
3. **Personal details** in file contents: home-folder paths (`/Users/name`, `/home/name`, `C:\Users\name`),
   email addresses (grouped by domain and masked, like `jo***@example.com`), private network addresses and
   hardware (MAC) addresses outside test files, and your own name or other words if you ask with `--name` or a
   config file. Strings that look like phone numbers or street addresses are reported too, labelled **low
   confidence**, because those patterns are often wrong.
4. **Commit identity.** Real email addresses stamped on commits (anything that is not a GitHub no-reply
   address), masked, with how many commits each is on. The fix is the GitHub setting "Keep my email addresses
   private" plus `git config --global user.email <id>+<login>@users.noreply.github.com`. Old commits keep the
   old address unless you rewrite history.
5. **Forgotten live sites.** If GitHub Pages is on, you get the live address and whether it answers, plus any
   pages that look internal (a path or page title containing staging, deploy, internal, draft, qa, session,
   admin or test). The code is also searched for addresses of hosted helpers (`onrender.com`, `herokuapp.com`,
   `vercel.app`, `netlify.app`, `workers.dev`, ngrok, `railway.app`, `fly.dev`) and each is asked once whether
   it still answers. A helper that is still running may be holding an API key that anyone can now use through
   it. Mentions of `localhost` in code are listed as a tidy-up.
6. **GitHub settings.** Secret scanning, push protection, Dependabot alerts, private vulnerability reporting,
   whether there is a licence, and how many secret-scanning and Dependabot alerts are open. When GitHub answers
   "disabled" or "not available", the report says so instead of failing.
7. **Internal-looking documents.** Files such as `plan.md`, `brainstorm.md`, `*PROMPT*.md`, `SESSION-STATE*`,
   `QA-REPORT*`, and anything in `notes/` or `drafts/`.

## What it never does

- It never changes a repository, a file, a commit, a setting or visibility, on GitHub or on your disk. Every
  question to GitHub is a `GET`.
- It never prints a secret. Output (text and JSON) contains the rule name, the place, the date and at most the
  first 4 characters. Email addresses are always masked.
- It never runs anything from a repository during the scan. Repositories are copied as a bare clone (no files
  are written out) into a private temporary folder that is deleted when the run ends, including when you press
  Ctrl-C. Git hooks, filters (including Git LFS), submodules, credential helpers and your own git configuration
  are switched off for these copies. File names and contents are treated as data and are never handed to a shell.
- It never installs a scanned project's dependencies and never runs its build, tests or any other code. It does
  not judge whether a project installs or builds either (0.1.1 still read `package.json` and Python
  requirement files for that; 0.1.2 dropped it as outside the audit's purpose).
- Child programs (`git`, `gh`, `gitleaks`) get a minimal environment: `PATH`, `HOME`, `LANG`, `TMPDIR` and the
  tool's own fixed git settings. `gh` additionally gets only its sign-in variables (`GH_TOKEN`, `GITHUB_TOKEN`,
  `GH_ENTERPRISE_TOKEN`, `GITHUB_ENTERPRISE_TOKEN`, `GH_HOST`, `GH_CONFIG_DIR`, `XDG_CONFIG_HOME`,
  `DBUS_SESSION_BUS_ADDRESS` for the Linux keyring) when you have set them. Nothing else from your environment
  (cloud keys, other tokens, proxy or loader settings) is passed on.
- `--local` only reads the git history of the folder you name. It refuses your home folder itself and folders
  that hold keys or settings (such as `~/.ssh`, `~/.aws`, `~/.config`), and it never opens files elsewhere on
  your machine.
- It sends nothing anywhere. No telemetry, no accounts. Every host it contacts:
  - `api.github.com`, through `gh api --method GET` (not with `--local` alone);
  - `github.com` and, with `--gists`, `gist.github.com`, through `git clone --bare` over https (not with `--local`);
  - site probes: the GitHub Pages address GitHub reports for your repository (`<you>.github.io` or your custom
    Pages domain), and the front page of each hosting address found in your code (`*.onrender.com`,
    `*.herokuapp.com`, `*.vercel.app`, `*.netlify.app`, `*.workers.dev`, ngrok, `*.railway.app`, `*.fly.dev`).
    A `HEAD` or `GET` only, 5 second limit, default port, never a `POST`, redirects never followed. The name is
    resolved once; if it is, or any of its addresses is, loopback, private, link-local, shared (CGNAT),
    multicast or cloud-metadata, nothing is sent; otherwise the request connects to that checked address.
    `--no-site-probes` turns these off.

  `--no-site-probes` does not stop the GitHub traffic. For no network at all, use `--local PATH
  --no-site-probes` without `--repo`.
- With `--gists`, it asks GitHub for your account's public gist list only, never the signed-in list that also
  contains secret gists.
- It never looks at private repositories. When listing your account it asks GitHub for public ones only, and a
  private repository named with `--repo` is refused.

## Limits, honestly

- **It cannot prove a repository is safe.** It finds common mistakes. A password written in a sentence, a
  secret in an unusual format, or personal information in a photo will get past it.
- **False alarms happen.** Phone-number and street-address matches are guesses. Email addresses in
  documentation are often examples. A "generic API key" may be a harmless id. An address under `workers.dev`
  that answers may be exactly what you intended. Read each finding before acting.
- **Misses happen.** Without gitleaks, only a handful of key formats are recognised. Files over 1.5 MB and
  binary files are not read for personal details. For very large histories (over about 400 MB of text) older
  versions of files are skipped, and the report says so.
- Not checked at all: private repositories, organisation repositories you did not name, secret gists, issues,
  pull requests, wikis, releases, the contents of images and PDFs, and copies that already exist elsewhere
  (search engines, archives, other people's forks and clones). If something was public, assume it was copied.
- A found key is not tested. Assume it works until you have rotated it.
- `--local` checks what has been committed (every branch and tag of that clone). Files you have not committed
  yet, and ignored files, are not looked at.
- GitHub Pages sites built by a workflow: the list of "internal-looking pages" is a guess from the HTML files
  in the repository, not from what is actually deployed.
- macOS and Linux. Windows is untested.

## What was tested

`node --test test/checker.test.js test/units.test.js` builds throwaway git repositories in a temporary folder
and runs the real command against them, with no network. The tests check that:

- a fake key (assembled at test time, so this repository contains nothing shaped like a secret), a `.env` file
  that was later deleted, a private key file, a database, home paths, email addresses, a phone number, a street
  address, private network and MAC addresses, internal notes and commit email addresses are all reported;
- none of those values appears in the text report, the JSON report or the progress messages: no secret, no
  complete email address, no user name, no raw control characters;
- file names with spaces, a newline, a leading dash, shell syntax and terminal escape codes neither break the
  report nor run anything;
- a malicious git hook, a `.gitattributes` filter, an `ext::` submodule and hostile git settings in the scanned
  repository do not run;
- the scanned repository is byte-for-byte identical afterwards, the temporary folder is gone (also after an
  interrupted run), and nothing is written to the current folder;
- GitHub is only ever asked with `GET` (using a stand-in for `gh`), private, forked and archived repositories
  are left alone, and a live site is only contacted with `HEAD` or `GET`;
- no project code runs, and `--deep` / `--no-build` are refused;
- `git`, `gh` and child programs do not see an unrelated variable such as `AWS_SECRET_ACCESS_KEY`;
- a host name is resolved once and the request connects to that checked address (a second, different DNS
  answer is never used), keeping the name for the Host header and TLS;
- redirects are never followed, and loopback, private, link-local, CGNAT, IPv6 unique-local and metadata
  addresses (literal or reached through DNS) are never contacted;
- only the public gist list is requested;
- exit codes are 0, 1 and 2 as documented;
- everything passes both with gitleaks installed and without it.

The CI workflow runs the same tests on Ubuntu with Node 22, once with gitleaks and once without.

## Security

See [SECURITY.md](SECURITY.md) for how the tool protects itself and how to report a problem.

## Licence

MIT. Not affiliated with GitHub, OpenClaw, Anthropic or the gitleaks project.
