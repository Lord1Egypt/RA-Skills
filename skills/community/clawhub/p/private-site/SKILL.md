---
name: private-site
description: Put a static site behind a sign-in on the user's Cloudflare domain, or take one down. Shows a plan and waits for the owner's approval code before any change.
version: 0.1.11
homepage: https://github.com/macman321/cloudflare-private-site
metadata: {"openclaw": {"emoji": "🔒", "homepage": "https://github.com/macman321/cloudflare-private-site", "os": ["darwin", "linux"], "requires": {"bins": ["node", "npm", "git", "cf"]}}, "touches": {"cloudflare": "The user's own account, through their own browser sign-ins to cf and Wrangler: creates one Access application, deploys one Worker with one custom-domain hostname (which adds its DNS name), republishes it, and deletes that Worker on request. Every one of these needs a shown plan and the owner's reply with that plan's approval code; the scripts refuse to run without it.", "credentials": "None handled by the skill: it never asks for, reads, prints or stores an API token or password.", "local": "A new site folder the user picks (its approval scripts are the copies bundled in this skill), Wrangler 4.172.1 installed there by npm ci from package-lock.json, and a template cache in ~/.cache/private-site (git, one pinned commit).", "network": "github.com (template), registry.npmjs.org (npm ci), the Cloudflare API via cf and Wrangler, and the site's own hostname (doctor)."}}
---

# A private site on Cloudflare

Use this when the user says "put this site behind a login", "make me a private site at notes.mydomain.com",
"only my family should be able to open this page", or asks to change who can open such a site, to check it, or
to take it down.

It uses [cloudflare-private-site](https://github.com/macman321/cloudflare-private-site). The result is a
Cloudflare Worker that serves the user's static files on their hostname, with two locks:

1. **Cloudflare Access** in front: a visitor must sign in (a one-time code by email) and be on the list.
2. **The Worker checks again**: it verifies the signed token Access attaches to every request and checks the
   email against its own list. If Access is ever removed or misconfigured, the site serves nothing.

## What this skill can change, and the gate in front of each

Everything runs on the user's own computer with their own sign-ins (`cf auth login`, `npm run wrangler -- login`,
both in their browser). The skill handles no API tokens or passwords.

| Action | What changes | Plan shown by | Done (after the owner replies with the approval code) by |
| --- | --- | --- | --- |
| Make a site folder | Files on this computer; Wrangler 4.172.1 installed into it from `package-lock.json` | `private-site.sh new <folder>` | `private-site.sh new <folder> --approve <code>`, then `npm ci` |
| Set up | Creates an Access application, deploys a Worker on the hostname (adds its DNS name) | `npm run check` | `npm run setup -- --approve <code>` |
| Publish changed pages | Replaces the live Worker and files | `npm run deploy` | `npm run deploy -- --approve <code>` |
| Take it down | Deletes the Worker and its hostname | `npm run teardown` | `npm run teardown -- --approve <code>` |

Without `--approve` each of these prints its plan, ending in an **Approval code**, and changes nothing. The code
belongs to that exact plan (the config, the files in `public/`, the Worker code and what was found on Cloudflare):
if any of it changes, the code changes and the old one is refused. A bare `--yes` is refused by all of them, including the folder helper. Run a change
only after the user has seen that plan in this conversation and replied with its approval code; "yes" or "go
ahead" without the code is not enough, so ask for the code and stop until it arrives. The user can also run the
final command themselves in their own terminal. Wrangler is only ever run from the site folder, at the pinned version
(`npm run ...`); the skill never fetches Wrangler from the registry on the fly.

### Which script each command runs

The site folder's `package.json` (from the pinned template) maps each `npm run` name to one of the bundled gate
scripts. `private-site.sh new` refuses a template whose `package.json` maps them differently, and a test checks this table.

| Command | Runs | Bundled copy |
| --- | --- | --- |
| `npm run check` | `node scripts/setup.mjs --check` | `{baseDir}/scripts/gate/setup.mjs` |
| `npm run setup` | `node scripts/setup.mjs` | `{baseDir}/scripts/gate/setup.mjs` |
| `npm run deploy` | `node scripts/wrangler.mjs deploy` | `{baseDir}/scripts/gate/wrangler.mjs` |
| `npm run teardown` | `node scripts/wrangler.mjs delete` | `{baseDir}/scripts/gate/wrangler.mjs` |
| `npm run wrangler` | `node scripts/wrangler.mjs` | `{baseDir}/scripts/gate/wrangler.mjs` |

### How the approval code is enforced

The code is checked by the scripts themselves, before anything is created, deployed or deleted. The scripts that
do it are **in this skill bundle**, in `{baseDir}/scripts/gate/` (`lib.mjs`, `setup.mjs`, `wrangler.mjs`), next to
`private-site.sh`, so you can read exactly what runs. `private-site.sh new` puts those bundled
copies into the new site folder as `scripts/*.mjs` (they are what `npm run setup`, `deploy` and `teardown` run); the
rest of the template (the Worker, the pages, `package.json` and the read-only `doctor.mjs`) is downloaded with git at one pinned commit. If the
download holds a different version of one of these three scripts, the bundled copy wins and the helper says so. The
repository's tests fail if the bundled copies differ from the template's scripts. `gate/lib.mjs` holds the check that
`setup.mjs` and `wrangler.mjs` (deploy, teardown) call:

```js
export function planCode(...parts) { return createHash("sha256").update(JSON.stringify(parts)).digest("hex").slice(0, 6); }
// no --approve: "plan" (print the plan and its Approval code, run nothing)
// --yes alone:  { stop: "--yes is not enough any more ..." }   // exit 1, nothing changed
// wrong or stale code: { stop: "the approval code ... is not the code of the plan above ..." }   // exit 1
// code matches this exact plan: "go"
```

`wrangler.mjs` computes the teardown code from the Worker name and hostnames, the deploy code from those plus a
fingerprint of `public/` and `src/`, and `setup.mjs` computes its code from the config, the domain and sign-in page
found on Cloudflare, the Access application and `public/`/`src/`. `private-site.sh new` computes its code from the
folder, the template commit and the Wrangler version. The tests (`test/gates.test.js`, `test/skill.test.js`) prove
that a bare `--yes`, a wrong code and a code from an earlier plan each run nothing.

So the order is always: **requirements, questions, plan, the owner's reply with the approval code, the change, proof.**

## Hard rules

- **Never run `npm run setup -- --approve <code>` until the user has seen the plan from `npm run check` in this
  conversation and replied with that plan's approval code.** A request such as "make me a private site" is not
  that reply, and you must not read the code off the plan and supply it yourself. If the config changes after the
  reply, show the new plan and ask again. The same holds for `deploy -- --approve <code>` and
  `teardown -- --approve <code>`.
- **Never guess or add an email address.** Use exactly the addresses and domains the user gave. Do not add
  the account's own email, the user's other addresses, or anyone "who probably needs it". If none was given,
  ask.
- **Report the site as private only after `npm run doctor` has passed every check.** If doctor fails or cannot
  reach the site, stop, report each line as it printed it, and do not put anything private on the site.
- **Never weaken the Worker's check.** Do not edit `src/access.js`, do not edit the sign-in check in
  `src/worker.js`, do not add routes that answer before the check.
- **Never switch on the `workers.dev` address or preview links** (`workers_dev` and `preview_urls` stay `false`),
  and do not add other routes or custom domains to the Worker.
- **Never put secrets in `public/`.** Everything there is sent to every signed-in person. Do not copy `.env`
  files, keys, tokens, `.git` folders or other hidden files into it.
- **Never commit `site.config.json` or `wrangler.jsonc`** (they name the user's people and site; both are
  git-ignored in the site folder), and do not paste their contents anywhere but this conversation.
- **Never edit an existing Access application or its policies** unless the user tells you to in so many words.
  Setup itself never changes an application that already exists.
- **Never delete anything on Cloudflare** unless the user asks for the site to be taken down, has seen the
  `npm run teardown` plan, and replied with its approval code.
- Do not ask for an API token, and do not sign in for the user: `cf auth login` and `npm run wrangler -- login`
  open their browser and they do it themselves.
- Run only the Wrangler that `npm ci` put in the site folder (through `npm run`), never a downloaded-on-demand
  or global one.

## 1. Requirements

```bash
{baseDir}/scripts/private-site.sh requirements
```

Read-only: it installs and downloads nothing. It prints `ok` or `MISSING` with the fix for: Node.js 20 or newer;
the `cf` CLI, signed in (`cf auth whoami`); and Cloudflare Zero Trust switched on. Wrangler is installed into the
site folder in step 3; once it is there, `{baseDir}/scripts/private-site.sh requirements <site folder>` also checks
its version and sign-in (it runs only that installed copy). The user also needs a domain in that Cloudflare
account; step 4 checks that.

If something is missing, give the user the fix line and wait. Zero Trust is switched on by the user at
https://one.dash.cloudflare.com (pick a team name; the free plan covers up to 50 people).

## 2. Ask the user

You need four things. Ask for whatever was not given; do not fill gaps yourself.

| What | Notes |
| --- | --- |
| Hostname | For example `notes.theirdomain.com`, on a domain in their Cloudflare account. Keep it one level deep (`notes.theirdomain.com`, not `my.notes.theirdomain.com`) so the free certificate covers it. |
| Who may open it | Email addresses, exactly as the user gives them. Optionally whole domains ("everyone at ourcompany.com"), only if the user says so. |
| The files | The folder with their static site (HTML, CSS, JavaScript, or the build output of a framework). |
| A short name | Lowercase letters, digits and dashes, for example `family-notes`. It becomes the Worker's name. You may propose one from the hostname. |

How long a sign-in lasts defaults to `24h` (`720h` is 30 days, `30m` half an hour).

## 3. Make the site folder

```bash
# private-site.sh is in this skill ({baseDir}/scripts/private-site.sh). Without --approve it prints the plan and its approval code and exits: nothing is changed.
{baseDir}/scripts/private-site.sh new ~/private-sites/<name>
```

This prints a plan and changes nothing: where the template comes from (GitHub at one fixed commit, into
`~/.cache/private-site`, when the skill was not installed from the project's repository), the files it copies,
and that `npm ci` then installs Wrangler 4.172.1 and its dependencies from npm exactly as `package-lock.json`
lists them. Show it to the user, with its Approval code, and ask them to reply with the code. After that reply:

```bash
# private-site.sh is in this skill ({baseDir}/scripts/private-site.sh). It computes the plan code from the folder, template commit and Wrangler version, and refuses any other code or a bare --yes.
{baseDir}/scripts/private-site.sh new ~/private-sites/<name> --approve <code> && cd ~/private-sites/<name> && npm ci
```

It refuses a folder that is not empty and touches nothing on Cloudflare. Use another folder if the user prefers
one. The user keeps this folder: later changes are made from it. Then run
`{baseDir}/scripts/private-site.sh requirements ~/private-sites/<name>` to check Wrangler's sign-in.

In that folder:

1. Write `site.config.json` (then `chmod 600 site.config.json`):

   ```json
   {
     "name": "family-notes",
     "hostname": "notes.theirdomain.com",
     "allowedEmails": ["first.person@theirdomain.com", "second.person@example.org"],
     "allowedEmailDomains": [],
     "sessionDuration": "24h"
   }
   ```

2. Put the user's files in `public/`. Remove the three sample files (`index.html`, `site.css`, `site.js`) and
   copy theirs in. **Keep `public/_headers`**: it sets the security headers. Skip hidden files and anything
   that looks like a secret, and tell the user what you skipped.
3. Tell the user about one consequence of those headers: pages may only load scripts, styles, images and fonts
   from the site itself (no inline `<script>`, no CDN links). If their pages need more, say so and let them
   decide; do not loosen `_headers` on your own.

## 4. Show the plan

```bash
cd ~/private-sites/<name> && npm run check
```

This changes nothing. It reads the config, confirms the sign-ins, finds the domain in the account and looks for
an existing Access application on the hostname. It ends in one of two ways:

- `Stopped: ...` with the reason and the fix, for example:

  ```
  Stopped: no domain in your Cloudflare account matches "notes.theirdomain.com". Add the domain to Cloudflare first, or fix "hostname" in site.config.json.
  ```

  Fix what it names (ask the user if it is theirs to fix) and run it again.
- A plan: the site address, who is allowed, the domain it found, the sign-in page, whether it `Would create` the
  Access application or one `Already exists`, and that it would deploy the Worker with the `workers.dev` address
  and preview links off. It prints an `Approval code`, and the last line is `Nothing was changed. After the
  site's owner has seen this plan and replies with the approval code, run  npm run setup -- --approve <code>  to do it.`
  (`npm run setup` without `--approve` prints the same plan.)

Show the user the plan as printed, and say in plain words what a yes will do: create a Cloudflare Access
application for that hostname that lets in exactly those people, deploy a Worker on that hostname, and so
create that DNS name. It runs on Cloudflare's free plans (Workers; Zero Trust for up to 50 people); usage beyond
them is on the user's account. Then **ask: "Shall I set it up? Reply with the approval code <code> to confirm." and wait.** Do not continue on a plain "yes".

If the plan says an Access application `Already exists` for the hostname, point it out: setup will use it as it
is and will not change who that application lets in.

## 5. Set it up (only after the owner replies with the approval code)

```bash
# npm run setup = "node scripts/setup.mjs" (bundled: {baseDir}/scripts/gate/setup.mjs). It calls approvalState() and exits 1 unless <code> is the code of the plan just shown; a bare --yes or a stale code is refused.
cd ~/private-sites/<name> && npm run setup -- --approve <code>
```

It creates the sign-in wall first, so the address is never open; then writes `wrangler.jsonc` and deploys; then
checks that a signed-out visitor is sent to the sign-in page. If creating the Access application fails, nothing
is deployed. It can take a few minutes on a brand-new hostname.

- Ends with `Done. Open https://...`: go to step 6.
- Ends with `Could not confirm yet (...)` (exit code 2): the certificate or DNS is not ready. Wait a few
  minutes and go to step 6. Do not run setup again for this.
- `Stopped: ...`: report it as printed, with its fix. If it says Wrangler is not signed in, the user runs
  `npm run wrangler -- login` in the site folder, then, with the same unchanged plan and the code the owner gave, you run `npm run setup -- --approve <code>` again (the sign-in wall already exists, so the address is not open).

## 6. Prove it is closed

```bash
cd ~/private-sites/<name> && npm run doctor
```

It asks for the site from the outside, the way a stranger would, and prints one `ok` or `FAIL` line per check:
four addresses (including one that does not exist) must send a signed-out visitor to the sign-in page, a
signed-out POST must get nothing, and made-up sign-in headers must not be believed.

- `All checks passed.` (exit code 0): report each line, then tell the user the site is private, give them the
  address, and say that they sign in with one of the allowed emails and get a one-time code by email. Pass on
  doctor's last hint too: in the Cloudflare dashboard the Worker should list only this hostname.
- `Could not reach ... yet` (exit code 2): nothing is known yet. Wait a few minutes and run it again. Do not
  say the site is private.
- Any `FAIL` (exit code 1): **stop.** Report every line. Tell the user the site may be open and that nothing
  private should be on it until this passes. Do not try to fix it by changing the Worker or Access on your own;
  ask the user how to proceed (taking the site down is the safe choice).

**"Site can't be found" right after setup.** If the user's own computer looked the address up a moment before
it existed, it remembers "no such name" for a few minutes. It clears by itself, and their phone will already
work. Doctor asks public DNS directly, so it is not affected: if doctor passes, the site is up.

## The two lists, and changing who gets in

Each lock has its own list, and a person must be on both:

1. **The Worker's list** is `allowedEmails` / `allowedEmailDomains` in `site.config.json`. To change it, edit
   the file, run `npm run check`, show the user the plan, and after they reply with its (new) approval code run `npm run setup -- --approve <code>` again.
2. **The Access application's list** is its policy in the Cloudflare dashboard: Zero Trust > Access >
   Applications > the site > Policies. Setup writes it once, when it creates the application, and never edits
   it afterwards. The user changes it there; you do not, unless they explicitly tell you to.

To add someone: both lists. To remove someone: take them off both; off either one already locks them out. Only
ever add or remove the people the user names, and say which of the two lists you changed and which is still
theirs to change. Then run `npm run doctor` again.

## Changing the pages

Put the new files in `public/` (keep `_headers`), then show what publishing would do (this changes nothing):

```bash
# npm run deploy = "node scripts/wrangler.mjs deploy" (bundled: {baseDir}/scripts/gate/wrangler.mjs). Without --approve it prints the plan and its approval code and exits: nothing is changed.
cd ~/private-sites/<name> && npm run deploy
```

Show the user that plan and ask them to reply with its approval code, since it publishes to their live site. After that reply:

```bash
# npm run deploy = "node scripts/wrangler.mjs deploy" (bundled: {baseDir}/scripts/gate/wrangler.mjs). It calls approvalState() and exits 1 unless <code> is the code of the plan just shown; a bare --yes or a stale code is refused.
cd ~/private-sites/<name> && npm run deploy -- --approve <code>
```

Then `npm run doctor`.

This skill never sets, lists, changes or deletes Worker secrets, and the bundled scripts refuse `secret` commands. If
a site's route needs an API key, say so, and tell the user to add it themselves in their own terminal (their Wrangler
asks for the value at a hidden prompt). Never ask for the value, never put it in a command, a file, `public/` or this
conversation; if they paste one anyway, tell them to rotate it.

## Taking it down (only when the user asks)

First show exactly what would be deleted (this changes nothing):

```bash
# npm run teardown = "node scripts/wrangler.mjs delete" (bundled: {baseDir}/scripts/gate/wrangler.mjs). Without --approve it prints the plan and its approval code and exits: nothing is changed.
cd ~/private-sites/<name> && npm run teardown
```

It names the Worker and its hostname, says there is no undo, and says what stays. Show the user that plan as
printed and **ask: "Shall I delete it? Reply with the approval code <code> to confirm." and wait.** After their reply with that code:

```bash
# npm run teardown = "node scripts/wrangler.mjs delete" (bundled: {baseDir}/scripts/gate/wrangler.mjs). It calls approvalState() and exits 1 unless <code> is the code of the plan just shown; a bare --yes or a stale code is refused.
cd ~/private-sites/<name> && npm run teardown -- --approve <code>
```

That removes the Worker and its hostname. Then the Access application has to go too: the user deletes it in
Zero Trust > Access > Applications. Say clearly which of the two has been done.

## If something goes wrong

- Report what the tool printed; its messages name the fix.
- Problems with the template go to https://github.com/macman321/cloudflare-private-site/issues. Never include
  real hostnames, emails or tokens in a report.
- Service tokens (machine-to-machine access) are refused by the Worker on purpose: it wants a person's email.
