# Operations: a project that is already deployed

Commands are run in the project's root directory and read applicationId from deploy.manifest.json. Their full syntax and output are in section 5 of the [lagecli reference](lagecli-reference.md); the project's states are in its section 3.

Contents: everyday commands · a project that is asleep · always-on and light projects · runtime parameters · public access and the domain's prefix · restoring data · deleting a project · rolling back

## Everyday commands

~~~bash
lagecli status --json            # the project's state, the live version, a task in progress
lagecli logs --tail 200 --json
lagecli logs --follow
lagecli deployments --json       # earlier deployments; which can be rolled back to
lagecli deployment <id> --wait --json
lagecli cancel <id>
lagecli backups --json
lagecli console                  # a one-time sign-in link that opens the console
lagecli wake --wait --json       # wakes a sleeping project
lagecli restart --wait --json    # restarts the live version as it is, for an application that hangs
lagecli plan --json              # the plan, its limits, what is used, and the projects that take its places
lagecli tier --json              # whether this project holds an always-on or a light place
~~~

Redact logs before showing them (SKILL.md, rule 5).

## A project that is asleep

When `status` in `lagecli status` is `sleeping`, the platform has stopped the project. Its data, its address and its earlier versions are all kept, and it still takes one of the plan's places. `sleepReason` says why:

- `idle`: it is a light project and nobody visited it for a while (`limits.light.idleSleepMinutes` in `lagecli plan`), or its server ran short of memory while nobody used it. The platform wakes it when someone opens the address; that first visit takes ten seconds or so. `lagecli wake --wait --json` wakes it too. When the user asks why the site "does not open" or "says it is starting", look for this state first. An always-on project never sleeps for this (below).
- `plan`: the plan has no room for it (the plan ran out and the user is back on the free plan, there are more projects of its kind than places, or it uses a database service the plan does not include). `lagecli wake` then returns `PLAN_LIMIT_EXCEEDED` and the address shows a "paused" page. Once the user renews or upgrades, the platform wakes it by itself; nothing needs to be deployed again.

`sleepNote` in `lagecli status` says, for the project in hand, which of these it is and what brings it back; pass it on.

While a project is asleep:

- Its status, logs and deployments can be read, and runtime parameters can be saved.
- Restarting, rolling back, applying parameters and restoring data need it awake first.
- When waking fails (the application does not come up) the project stays asleep: report the error code and the logs and suggest contacting the administrator.

## Always-on and light projects

Each project holds one of the plan's places, of one of two kinds (`tier` in `lagecli status` and in `lagecli plan`'s `projects`):

- `always_on`: never sleeps, and gets the plan's memory and CPU for always-on projects.
- `light`: gets less, and sleeps when nobody visits it for a while.

The platform fills the always-on places first: a new project takes a free one, and when the plan gets more (another plan, places bought, the administrator) the light projects move up by themselves. What the user decides is which projects are always-on when there are more projects than always-on places:

~~~bash
lagecli tier always-on --json                         # takes a free always-on place
lagecli tier always-on --swap <applicationId> --json  # trades places with that always-on project, which becomes light
lagecli tier light --json                             # gives its place to the light project that matters most
lagecli tier light --swap <applicationId> --json      # ... or to that light project
~~~

- Run it in the directory of the project that changes; `--swap` names a project of the other kind (its ID is in `lagecli plan`'s `projects`). Ask the user which one to trade with: it is their choice, and the other project changes too.
- `PLAN_LIMIT_EXCEEDED` with `details.reason: "always_on"`: the always-on places are all held, by the projects in `details.alwaysOn`. The user picks one to swap with, buys another always-on place, or upgrades (`details.plansUrl`).
- A project that changes kind while it runs is restarted once by the platform, to run with its new kind's memory and CPU (a few seconds to tens of seconds); a sleeping one that becomes always-on is woken. Tell the user before changing a project that serves visitors.
- Places can be bought beside a paid plan on the console's Plans page (`/plans`). The AI cannot buy them: point the user there.

## Runtime parameters

~~~bash
lagecli config get --json
lagecli config set NAME          # the value is typed in: the user runs this in their own terminal
lagecli config regenerate NAME   # a new signing secret
lagecli config apply --wait --json
~~~

- `set`, `unset` and `regenerate` only save; `lagecli config apply` is what makes the saved parameters live. Never report a save as being live.
- After `regenerate` and `apply`, signed-in users are signed out; tell the user before doing it.
- The rules are in [personal project configuration](personal-configuration.md).

## Public access and the domain's prefix

~~~bash
lagecli access --json                # the address, and whether public access is on
lagecli access external off --json   # turns public access off, at once
lagecli access external on --json    # turns it on again
lagecli access name <prefix> --json  # changes the domain's prefix
~~~

- Before turning public access off, say what follows: the address is the application's only one, so it cannot be reached until public access is turned on again.
- A prefix is 3 to 63 lower-case letters, digits and hyphens. `SUBDOMAIN_UNAVAILABLE` means it is reserved or taken: ask the user for another.
- Before changing the prefix, tell the user: the old address stops working afterwards and may be taken by someone else. `PUBLIC_URL` inside the application changes with the next deployment or `lagecli config apply`.

## Restoring data

Only when the user explicitly asks, and after the user has confirmed which backup (which point in time) to restore:

~~~bash
lagecli restore --backup <backupId> --confirm <applicationId> --wait --json
~~~

Tell the user:

- A restore replaces only what the backup contains. A pre-deployment backup holds the database only and does not touch attachments.
- There are no scheduled backups. A project with pre-deployment backups turned off has only "pre-restore" backups.
- The application stops briefly during the restore.
- The data that is replaced is kept as a "pre-restore" backup for 14 days and can be restored with the same command.
- A restore that fails is undone automatically.
- A project that has never been deployed successfully cannot be restored.

## Deleting a project

Only when the user explicitly asks, and after the user has confirmed the project ID:

~~~bash
lagecli delete --confirm <applicationId> --wait --json
~~~

Tell the user:

- This deactivates the project; it does not delete it at once. The container stops and the address closes.
- The data, the port and the address are kept for 30 days, during which the platform's administrator can bring it back (same address). Only after 30 days can the administrator delete it for good.
- A deactivated project no longer takes one of the plan's places.
- A deactivated project cannot be deployed again, unless the applicationId in the manifest is emptied and it is deployed as a new project.

## Rolling back

Only when the user explicitly asks:

~~~bash
lagecli deployments --json
lagecli rollback --to <deploymentId> --wait --json
~~~

- Only versions that `lagecli deployments` lists with `canRollback: true` can be gone back to: the plan keeps a number of earlier versions (`versionsKept` in `lagecli plan`) and the images of older ones are cleaned up. A rollback to one of those returns `ROLLBACK_NOT_ALLOWED` with `details.reason` `versions_kept`; offer the user the versions that are still kept, or deploying that code again.
- Report the version before and after.
- A rollback uses the target version's own settings (port, storage, resources) with the runtime parameters as they are saved now. Before it, the server backs up the database as the project is set (backupBeforeDeploy).
- A rollback does not restore the database or the attachments. When the newer version made a migration that is not backward compatible, warn the user of the risk, and when needed combine it with a restore of the pre-deployment backup.
