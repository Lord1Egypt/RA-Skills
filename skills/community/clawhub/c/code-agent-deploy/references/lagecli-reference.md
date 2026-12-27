# lagecli reference

The AI deploys, queries and manages through lagecli. It does not call the platform's API directly and does not connect to any server. `lagecli version --json` shows what the platform supports (`platform.features`): `deploy`, `rollback`, `config`, `logs`, `server_build`, `console`, `data_import`, `backups`, `restore`. Never claim to have done something with a feature the platform does not list.

## Contents

| Section | What is there |
|---|---|
| 1. Local configuration | Where the platform address, the key and the project's local state are kept; 1.1 how lagecli and the skill are kept up to date (`updates`) |
| 2. deploy.manifest.json | A complete example; 2.1 the rule for every field; 2.2 the variables the platform injects; 2.3 build-time variables (buildEnv) |
| 3. States | A project's and a deployment's states, the fields of `lagecli status`, the stages of a deployment |
| 4. Runtime parameters | `lagecli config` and what a deployment does with parameters |
| 5. Commands and output | Every command with its options; the JSON output, `lagecli plan`, exit codes |
| 6. The result of a deployment | The fields of `result` that serve diagnosis |
| 7. Error codes | Every code with its category and meaning: search this file for the code |
| 8. Data and backups | What keeps data, the two kinds of backup, migrating local data |
| 9. The entry | The address, public access and its states |
| 10. Logs | What the platform redacts |

## 1. Local configuration

| Where | What |
|---|---|
| `~/.lagecli/config.json` | `{ "platformUrl": "https://<platform address>" }`, saved by `auth login` or `auth set-key`. Without this file lagecli uses the platform address it carries (the platform it was downloaded from) |
| `~/.lagecli/credentials` (0600) | The deploy key |
| `~/.lagecli/announcements.json` | Which of the platform's announcements this computer has shown |
| Environment variables | `LAGECLI_PLATFORM_URL`, `LAGECLI_DEPLOY_KEY`; they win over the files. `LAGECLI_NO_ANNOUNCEMENTS=1` turns announcements off |
| `.lagecli/state.json` in the project | `{ "lastDeploymentId", "importDataConsent": { "applicationId", "granted" } }`; must be in .gitignore and .dockerignore |

`lagecli auth login` lets this computer in from the browser: it opens the platform's authorization page (`--no-wait`: only that, printing `verificationUrl` and `userCode`), then waits up to `--wait-timeout` seconds (100 by default) for the user to approve, and saves the key the platform hands over. Run again while a request is open, it goes on waiting for that request; the request lasts 10 minutes. `--no-browser` only prints the link. `lagecli auth set-key` is the manual way: run by the user in their own terminal, it reads a key from the console without showing it. The platform address is not written: lagecli uses the one it carries; add `--platform <platform address>` only to use another platform. The AI never reads, prints or asks for the deploy key.

### 1.1 Updates

lagecli and this skill both come from the platform. After the platform publishes a new version, what is already installed does not update itself. `updates` in `lagecli version --json --skill-dir <dir>` says which of the two is behind, and the command that updates it:

~~~json
"updates": {
  "lagecli": { "current": "0.2.0", "latest": "0.2.1", "outdated": true, "command": "npm install -g https://<platform address>/downloads/lagecli" },
  "skill": { "name": "code-agent-deploy", "state": "outdated", "outdated": true, "path": "<the directory the skill is in>", "command": "lagecli skill install --dir \"<the same directory>\"" }
}
~~~

- `command` is present only when `outdated` is true. Run it as it is; do not put a command together yourself.
- When the directory the skill was loaded from cannot be written (an AI tool's own place for its skills), `skill install` puts the release in lagecli's own directory instead and its output has `readInstead` (with `notWritable`, the directory it could not write). From then on `updates.skill.readInstead` names that directory while it holds the current release: read SKILL.md there.
- `--skill-dir` names the directory this skill was loaded from, in whichever AI tool and wherever it keeps skills. Every copy of the skill carries `release.json` beside SKILL.md (which release it is); lagecli compares it with the release the platform publishes. `skill install --dir` replaces that directory with the platform's release, and refuses a directory that holds something other than this skill.
- The skill's `state`: `current` is the newest; `outdated`, the platform has a newer one; `unknown`, it is there but carries no record of its release; `missing`, there is no SKILL.md in that directory. The last three all count as behind.
- Without `--skill-dir`, only Claude Code's places are looked at: the project's `.claude/skills/`, then the user's `~/.claude/skills/`.
- When the platform gives no such information (an older platform, or one that cannot be reached), `updates` is empty and nothing is concluded.

## 2. deploy.manifest.json

In the project's root directory. It holds no secret values and can be committed.

~~~json
{
  "applicationId": "todo-app-k3f9",
  "name": "todo-app",
  "containerPort": 3000,
  "healthcheckPath": "/api/health",
  "healthTimeoutSeconds": 120,
  "dockerfile": "Dockerfile",
  "buildContext": ".",
  "resources": { "memory": "512m", "cpus": 1.0 },
  "maxBodySize": "50m",
  "database": { "type": "sqlite", "path": "/app/data/app.db", "localPath": "prisma/dev.db" },
  "storage": [
    { "name": "database",   "mountPath": "/app/data",        "persistence": "persistent" },
    { "name": "uploads",    "mountPath": "/app/uploads",     "persistence": "persistent", "localPath": "public/uploads" },
    { "name": "generated",  "mountPath": "/app/generated",   "persistence": "persistent" },
    { "name": "next-cache", "mountPath": "/app/.next/cache", "persistence": "ephemeral", "sizeMb": 64 }
  ],
  "env": [
    { "name": "SESSION_SECRET",  "required": true,  "secret": true,  "generate": { "bytes": 32, "encoding": "base64url" } },
    { "name": "OPENAI_API_KEY",  "required": true,  "secret": true,  "source": "manual" },
    { "name": "OPENAI_BASE_URL", "required": false, "secret": false, "source": ".env.local" }
  ],
  "buildEnv": [
    { "name": "NEXT_PUBLIC_APP_URL", "from": "publicUrl" },
    { "name": "NEXT_PUBLIC_SITE_NAME", "source": ".env.local" }
  ],
  "backupBeforeDeploy": true
}
~~~

### 2.1 Field rules

lagecli checks what only this computer can (paths inside the project, where values come from); the platform checks the values it accepts, before anything is uploaded (`lagecli validate` and `lagecli deploy` ask it) and again when the deployment is created. A field that does not conform gives `MANIFEST_INVALID`, with `details.field` naming it. A field lagecli does not know is passed on to the platform as written; one the platform does not use either is listed in `ignored` (`validate`) and in the deployment's `notices`, and has no effect.

| Field | Rule |
|---|---|
| applicationId | Empty before the first deployment; lagecli writes it back once the platform has assigned it. Format `^[a-z][a-z0-9-]{2,40}$` |
| containerPort | 1024–65535; the application listens on 0.0.0.0 |
| healthcheckPath | Starts with `/`, only `[A-Za-z0-9/._-]`, at most 128 characters. It must answer 2xx directly, with no login guard and no redirect in the way |
| healthTimeoutSeconds | 10–600, default 120 |
| resources.memory | `^[0-9]{2,5}m$` or `^[0-9]{1,2}g$`, at most the platform's limit (2g by default), default 512m. More than the plan gives each project is not an error: the project runs at the plan's ceiling (the deployment's events have a `[plan]` line) |
| resources.cpus | 0.25 up to the platform's limit (2.0 by default), default 1.0. Above the plan's ceiling: as for memory |
| maxBodySize | `^[0-9]{1,4}m$`, at most the platform's limit (500m by default), default 50m |
| database.type | `sqlite`, `mysql`, `postgres` or `none`; left out means `none`. For mysql / postgres the platform runs the database service, see [stack conventions](stacks.md) |
| database.path | sqlite only, required (by convention `/app/data/app.db`): must lie under the mountPath of the persistent storage named `database`, with no `..` |
| database.version | mysql: `8.4` / postgres: `17`, the one version offered of each; may be left out |
| database.mode | mysql / postgres only: `shared` (default: a database and an account of its own in a shared instance) or `dedicated` (a database container of its own), see stack conventions |
| database.memory | Only with mode dedicated: the database container's memory, default 512m, at least 256m |
| database.localPath | A path relative to the project. For sqlite the database file; for mysql / postgres a SQL dump file. Used only when migrating local data |
| storage[].name | `^[a-z][a-z0-9-]{0,31}$`, no duplicates, at most 6 entries |
| storage[].mountPath | `^/app/[a-z0-9._/-]+$`, no `..`, none inside another |
| storage[].persistence | `persistent` or `ephemeral`; ephemeral needs `sizeMb`, and all ephemeral entries together are at most 256 |
| storage[].localPath | A path relative to the project, pointing at a directory. Used only when migrating local data; not allowed on ephemeral entries |
| env[].name | `^[A-Z_][A-Z0-9_]{0,63}$`; not a variable the platform reserves; does not start with `NEXT_PUBLIC_` |
| env[].source | Where the value comes from, one of three: a local configuration file, as a path relative to the project (read on the first submission and when filling in what is missing); `manual` (the user types it with `lagecli config set`); or left out, with generate used instead |
| env[].generate | Only when secret is true, and never together with source: `{ "bytes": 16–64, "encoding": "base64url" or "hex" }`. When the platform has no value for it, the platform creates one from secure random bytes; the plain value never passes through the developer's computer or the AI |
| buildEnv[] | Public build-time variables, see 2.3 |
| backupBeforeDeploy | Optional, default true: before every deploy and rollback the database is backed up (the SQLite file, or a SQL dump of MySQL / PostgreSQL; the most recent ones are kept). A project setting the user decides; one deployment can override it with `--backup` / `--no-backup` |

When database.type is sqlite, storage must have a persistent entry named `database`. When it is mysql / postgres, storage must not have an entry named `database` (the name is kept for the database service).

### 2.2 Variables the platform reserves

The platform injects these at run time; they cannot be declared in env (`RESERVED_ENV_NAME`):

| Variable | Value | Injected when |
|---|---|---|
| PORT | containerPort | always |
| HOSTNAME | `0.0.0.0` | always |
| PUBLIC_URL | The application's address, **without a trailing slash** (for example `https://<project ID>.<domain>`) | always |
| DATABASE_URL | sqlite: `file:` + database.path; mysql / postgres: a connection string (see stack conventions) | database.type is sqlite, mysql or postgres |
| JDBC_DATABASE_URL, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD | The database service's connection details | database.type is mysql or postgres |
| UPLOAD_DIR | The mountPath of the storage named `uploads` | uploads is declared |
| GENERATED_DIR | The mountPath of the storage named `generated` | generated is declared |

A variable whose condition is not met is still reserved and cannot be declared.

### 2.3 Build-time variables: buildEnv

- Only for values that have to be fixed at build time and may be public (such as `NEXT_PUBLIC_*`). Never a secret, and never a name that is also in env.
- `from: "publicUrl"` takes the address the platform assigned (without a trailing slash); the platform fills it in at build time. `source` reads the value from a local configuration file; lagecli sends it with the deployment request. Exactly one of the two.
- A variable whose `source` file does not contain it is built in empty. lagecli says so on standard error and lists it as `buildEnvMissing` in the output of `deploy`.
- Passed to the build as a build-arg: the Dockerfile's build stage declares `ARG NAME` and `ENV NAME=$NAME`.
- The values are recorded with the deployment (they are not sensitive). A changed value takes effect only with a new deployment.

## 3. States

The project's state in `lagecli status --json`:

| Value | Meaning |
|---|---|
| created | Never deployed successfully (a failed first deployment included) |
| running | A current version is running |
| failed | It has had a successful version, but no healthy version is running now (bringing the previous one back failed as well). Report it to the user; contact the administrator |
| sleeping | Asleep: the platform stopped the container. The data, the address and the earlier versions are kept, and it still takes one of the plan's places. `sleepReason` is `idle` (a light project nobody visited for a while; a visit or `lagecli wake` wakes it) or `plan` (the plan has no room for it; it wakes by itself once the user renews or upgrades) |
| deactivated | Deactivated: the container is stopped and the address closed. The data and the address are kept for 30 days and the administrator can bring it back |

A deployment's states: `build_queued` (waiting to be built) → `building` → `queued` (waiting for the server) → `running` → `succeeded` / `failed` / `cancelled`.

- `lost`: contact with the server was lost while the task ran, so the result is not known for now. It is not a final state. `--wait` returns at once with `status: lost` (exit code 7). Do not deploy the same thing again; look again later with `lagecli deployment <id> --wait`. After 24 hours without a result it becomes failed (`RESULT_UNKNOWN`). While a task is lost, rollback, applying parameters and restoring data are not available.
- A project has one task in progress at a time (`DUPLICATE_DEPLOYMENT`, with the task's ID in `details.deploymentId`).
- Builds are queued on the platform and wait for the builds ahead of them; a plan with a higher build priority goes first.
- `status` also gives: `tier` (`always_on` or `light`: the kind of place the project holds, see operations); `sleepNote` while asleep (why, and what brings it back, as a sentence); `everSucceeded`; `currentDeploymentId` (the version that is live); `activeDeploymentId` (a task in progress, or null) and `unresolvedDeploymentId` (a task that is lost, or null); `savedConfigVersion` and `runningConfigVersion`; `container` (`state`, `restartCount`); `server.online`; `lastVisitAt` (when it was last visited; null when the platform has no record of visits). While asleep there are also `sleepReason` and `asleepAt`, and `externalState` is `asleep`.

The stages (`phase`) in a deployment's output say how far it got: `build`, `export` (the platform builds the image); `download`, `verify`, `validate`, `provision`, `load_image`, `prepare` (the pre-deployment backup, or importing data), `start`, `health_check`, `proxy` (the entry), `finalize`, `restore_previous` (bringing the previous version back after a failure), `stop` (when deactivating or restoring data). A line of the `plan` stage among the events is written by the platform itself: this deployment runs at the plan's memory / CPU ceiling. A line of the `lagecli` stage says this lagecli is behind the one the platform hands out, with the command that updates it. What lagecli does on this computer before the task exists (filling in parameters, packing, exporting data, uploading) is reported as progress lines on standard error.

## 4. Runtime parameters

- `lagecli config get --json` returns `version` (the saved version), `runningVersion` (the live one), `items` (for each: name, required, secret, isSet; sensitive values are never returned in plain) and `missingRequired`.
- An ordinary deployment fills in the parameters that are missing (values that exist are left alone): read from the local file the manifest names, or created by the platform. Parameters with `source: "manual"` need the user to run `lagecli config set NAME`.
- `config set / unset / regenerate` only save a new version and restart nothing. `lagecli config apply --wait` is what makes it live (the container is recreated and health-checked; a failure is undone automatically). A version conflict gives `CONFIG_CONFLICT`: read again, then change.
- The detailed conventions are in [personal project configuration](personal-configuration.md).

## 5. Commands and output

~~~text
lagecli version                                   lagecli's and the platform's versions, features, what is out of date (updates)
lagecli auth login [--no-wait] [--no-browser] [--wait-timeout <s>] [--platform <url>]
lagecli auth set-key [--platform <url>] | status | clear
lagecli validate                                  checks the manifest (section 2.1); with a key, the platform checks it too (checkedByPlatform, ignored; platformCheckSkipped says why it could not)
lagecli deploy [--import-data] [--backup | --no-backup] [--wait] [--wait-timeout <seconds>] [--note <what changed>]
lagecli deployment [<deploymentId>] [--wait] [--wait-timeout <seconds>]   asks about a deployment, or keeps waiting for it
lagecli cancel [<deploymentId>]
lagecli status
lagecli logs [--tail n] [--since <time>] [--follow]
lagecli deployments
lagecli rollback --to <deploymentId> [--wait]
lagecli config get | set <NAME> | unset <NAME> | regenerate <NAME> | apply [--wait]
lagecli backups
lagecli uploads [cancel <uploadId>]   # unfinished upload sessions; cancel frees the upload place (a completed session keeps its artifact)
lagecli restore --backup <backupId> --confirm <applicationId> [--wait]
lagecli restart [--wait]          # restarts the live version as it is (same image, parameters and data), for an application that hangs
lagecli wake [--wait]             # wakes a sleeping project; asleep: false when it was not asleep
lagecli plan                      # the plan, its limits (limits; null means no limit) and what is used (usage)
lagecli tier [always-on | light] [--swap <applicationId>]   # without a kind: which place the project holds; with one: makes it always-on or light (see operations)
lagecli access                    # the address and whether public access is on
lagecli access external on|off    # turns public access (the second-level domain) on or off, at once
lagecli access name <prefix>      # changes the domain's prefix (3 to 63 lower-case letters, digits and hyphens); the new one is enabled before the old one is released
lagecli delete --confirm <applicationId> [--wait]
lagecli console
lagecli skill install [--project | --dir <dir>]   # --dir: into that very directory (see 1.1)
~~~

- Commands are run in the project's root directory and read applicationId from deploy.manifest.json.
- `--help` (or `-h`) prints help and runs nothing, also when a command is named with it: alone, the list of all commands; after a command (or `lagecli help <command>`), what that command does, its options and examples (lagecli 0.1.12 and later). An option lagecli does not have, or a value it cannot use, is refused with `BAD_USAGE` rather than ignored.
- `deployment` and `cancel` without an ID use the last deployment made from this project (`.lagecli/state.json`).
- `--wait-timeout` is 1800 seconds by default. When the wait runs out the task is still going: `WAIT_TIMEOUT` is returned, and `lagecli deployment <id> --wait` keeps waiting.
- A command that creates a task and does not wait (or `lagecli deployment <id>` asked about a task in progress) returns `"ok": false`, `"pending": true` and, in `next`, the command that waits for it. There is no `error`, and the exit code is 0: the task is neither done nor failed.
- `--wait` prints the task's events on standard error as `[stage] message`, from the first one. On a task that is already over, `lagecli deployment <id> --wait` prints them all and returns at once: this is how to read a whole build log.
- deploy writes the deploymentId to `.lagecli/state.json` as soon as the task is created, and prints a line `deploymentId=dep_...` on standard error.
- deploy wakes a sleeping project and waits for it to come up before going on. When waking fails, it returns the result of that wake task (`stage: "wake"`).
- `notices`, in the output of any command that returns a task: what the platform said when it took the task: the release runs at the plan's memory / CPU ceiling (with what was asked and what it got), or this lagecli is behind the one the platform hands out (with the command that updates it; run it before the next command). Tell the user.
- `lagecli deployments` gives each deployment `current` and `canRollback` (its image is still kept; the plan decides how many versions are), and `note` when the deployment was given one (`deploy --note`, at most 50 characters kept): it tells the versions apart when the user asks which one to go back to.
- `lagecli uploads` lists upload sessions that are unfinished, not expired, and in a project the deploy key may still deploy to; each has `uploadId`, `applicationId`, `kind` (`source`, `image` or `data`), `partSize`, `maxBytes` and `expiresAt`. A failed upload does not cancel its session, so it stays for 24 hours to allow resuming; `lagecli uploads cancel <uploadId>` removes its received parts and frees the upload place at once. Cancelling is safe to repeat; a finished session is left alone and keeps its artifact (`cancelled: false`, `completed: true`, `artifactId`).
- Besides the fields below, the output of deploy has: `config` (`submitted`: read from their source file and sent; `generated`: declared as generate, the platform creates a value where it has none; `manual`: for the user to type; `missingInSource`: declared with a source file that does not contain them), `source` (number of files, bytes, and the top-level paths that were left out), `backupBeforeDeploy`, and when they apply `buildEnvMissing` and `dataImport`.
- `logs --since` takes a point in time (for example `2026-11-17T12:00:00+08:00`). Each line has `timestamp`, `stream` and `message`.
- The output of `lagecli plan --json`:

~~~json
{
  "ok": true,
  "command": "plan",
  "plan": { "id": "plan_free", "name": "Free", "expiresAt": null, "expiresInDays": null },
  "limits": {
    "projects": 1,
    "alwaysOn": { "projects": 0, "memoryMb": 512, "cpus": 0.5, "sleeps": false },
    "light": { "projects": 1, "memoryMb": 256, "cpus": 0.25, "idleSleepMinutes": 60 },
    "addons": { "alwaysOn": 0, "light": 0 },
    "database": "none", "versionsKept": 2, "dataMb": 500, "buildsPerDay": 10,
    "memoryMb": 256, "cpus": 0.25, "sleepAfterDays": 0.0417, "idleSleepHours": 1
  },
  "summary": [
    "plan Free",
    "1 light project, each with 256 MB of memory and 0.25 CPU; one goes to sleep after 60 minutes without a visit and wakes when its address is opened (about ten seconds)",
    "no MySQL / PostgreSQL service: projects use SQLite",
    "each project may store 500 MB (files and database together)",
    "10 builds in 24 hours",
    "a paid plan gives more places, and lets more memory, CPU or storage be bought for one project"
  ],
  "usage": { "projects": 1, "alwaysOn": 0, "light": 1, "asleep": 0, "asleepForPlan": 0, "buildsLast24h": 3 },
  "projects": [
    { "applicationId": "todo-app-k3f9", "name": "todo-app", "tier": "light", "status": "running", "publicUrl": "https://todo-app-k3f9.<domain>/" }
  ],
  "plansUrl": "https://<platform address>/plans",
  "notices": [
    "the one project of the plan Free (0 always-on, 1 light) is in use: an existing project can be deployed again, a new one cannot be created. Deactivate one that is no longer needed (lagecli delete, run in that project), buy more places on the plans page, or upgrade the plan (https://<platform address>/plans)"
  ]
}
~~~

  `summary` is what the plan gives, in sentences to pass on to the user as they are; a limit or an offer the platform adds later appears there first. `notices` are the limits about to be met, each with what to do (the plan runs out soon; projects asleep because the plan has no room; the plan's projects all in use; the day's builds nearly or fully used; and whatever else the platform adds). An empty list means nothing is in the way. A notice that begins "tell the user" is something the user should know and nothing is refused for it (for example: the platform's user agreement was updated and they have not agreed to it yet). `plansUrl` is where the user changes plan.

  `limits.alwaysOn` and `limits.light` are the two kinds of places and what a project of each kind gets; `limits.projects` is both together, `addons` the part of them bought beside the plan. The `memoryMb`, `cpus`, `sleepAfterDays` and `idleSleepHours` at the end of `limits` are kept for older skills.

  `projects` are the user's projects that take the plan's places (running, asleep, or created and not deployed yet; deactivated ones take none), oldest first: `applicationId`, `name`, `tier`, `status`, `sleepReason` while asleep, `publicUrl`. They are how to learn which project is in the way when no new one can be created. An older platform does not return the list.

  `plan.name` is the plan's name as the platform has it. `database`: with `none` only SQLite can be used, with `shared` a shared database instance, with `dedicated` both shared and dedicated. `versionsKept` is the number of earlier versions that can be rolled back to. `dataMb` is what one project may store (files and database together; `DATA_QUOTA_EXCEEDED` when it stores more).
- With `--import-data`, the agreement to import is recorded in `.lagecli/state.json` (tied to the project ID). From then on, as long as the project ID is the same and the project has not been deployed successfully, deploy brings the data along by itself; after the first success the record is cleared. With a different project ID the record is void.

Every command takes `--json`: standard output is then a single JSON object (JSON Lines with `--follow`), and progress goes to standard error.

~~~json
{
  "ok": false,
  "command": "deploy",
  "applicationId": "todo-app-k3f9",
  "deploymentId": "dep_8f2kq0xm3n7a1b2c",
  "status": "failed",
  "phase": "health_check",
  "publicUrl": "https://todo-app-k3f9.<domain>/",
  "externalUrl": "https://todo-app-k3f9.<domain>/",
  "externalAccess": true,
  "externalState": "active",
  "restoredPrevious": true,
  "error": { "code": "HEALTHCHECK_FAILED", "category": "app", "retryable": false, "message": "no 2xx from /api/health within 120s", "details": {} },
  "result": { "...": "section 6" }
}
~~~

A failure before a task exists (the manifest, packing, parameters, uploading) has no `result`; the evidence is in `error.details`: `field` for the manifest, `missing` (with `manual` and `notInSource`) for parameters, `path` and `reason` for a failed data export, `excluded` for a package that is too large. A failed build has `error.details.buildLogTail` (the last 200 lines).

Exit codes: 0 success, and also a task still on its way; 2 a wrong argument or an invalid manifest; 3 authentication failed; 4 the source package or the local data could not be made, or was refused; 5 the upload failed; 6 the deployment failed (the build or the application); 7 a problem of the platform or the server, a timeout, a wait that ran out; 1 anything else unexpected.

## 6. The result of a deployment

A deployment's output has `error.category` and `error.retryable` as the platform gives them, also for an error code this lagecli does not know. Fields the platform adds to a deployment later are passed on as they are.

The fields of `result` that serve diagnosis:

| Field | Meaning |
|---|---|
| status, phase, errorCode, message, details | The result, the stage it failed in, the error code (section 7), an explanation, more information |
| restoredPrevious | true: the address is still serving the previous version |
| previousRestoreError | Not empty: the previous version could not be brought back either, and the project's state becomes failed |
| health | The health check: `path`, `lastStatus`, `lastLocation` (where a redirect pointed), `lastError`, `elapsedSeconds` |
| container | The container's `state`, `exitCode`, `restartCount` |
| logTail | The application's last log lines (redacted) |
| backupId | The pre-deployment backup (`predeploy/...`) or the pre-restore backup (`pre-restore/...`) |
| dataImported | Whether local data was imported |

## 7. Error codes

The category decides what the AI does: see SKILL.md, section 6. A code not in this table (the platform adds codes over time) is handled by its category; its message is passed on to the user. The usual causes of a failed build or run, and what to do about errors of the plan, are in [troubleshooting](troubleshooting.md).

| Error code | category | Meaning |
|---|---|---|
| PLATFORM_UNREACHABLE | local_env | The platform address cannot be reached, after lagecli tried again by itself. `retryable` true (`details.requestSent` false): nothing was changed on the platform. `retryable` false: the request may have reached the platform |
| DEPLOY_KEY_MISSING | auth | No key configured; run `lagecli auth login` (SKILL.md, "No key configured") |
| AUTHORIZATION_PENDING | transient | `auth login`: the user has not approved yet; run it again to keep waiting |
| AUTHORIZATION_DENIED | auth | `auth login`: the user turned the request down in the browser |
| AUTHORIZATION_EXPIRED | auth | `auth login`: the request is over 10 minutes old, or already used; start a new one |
| DEPLOY_KEY_INVALID | auth | The key is invalid or revoked |
| DEPLOY_KEY_EXPIRED | auth | The key has expired; the user creates a new one on the console's Deploy keys page (`/keys`) (on a platform that is not open for registration the administrator does) |
| PERMISSION_DENIED | auth | Not the project's owner |
| BAD_USAGE | user_input | A wrong command, option or value on the command line |
| CAPABILITY_UNSUPPORTED | platform | The platform does not support the feature |
| PROJECT_QUOTA_EXCEEDED | platform | The plan's places, always-on and light, are all taken, so no new project can be created: the user deactivates projects that are no longer needed, buys more places, or asks for a larger plan on the console's Plans page (`/plans`). `details`: `reason: "project_quota"`, `limit`, `alwaysOn`, `light`, `used`, `projects` (the projects that take the places, as in `lagecli plan`), `plan`, `plansUrl` |
| APPLICATION_NOT_FOUND | user_input | The applicationId in the manifest does not exist. When the project was the user's own and has been deleted for good, the message says so and `details` has `reason: "purged"` and `purgedAt` |
| APPLICATION_DEACTIVATED | user_input | The project is deactivated |
| APPLICATION_ASLEEP | user_input | The project is asleep: `lagecli wake --wait` first, then retry |
| CLIENT_OUTDATED | local_env | This lagecli is older than the platform still serves: run `details.command` (it updates lagecli), then `lagecli version`, then retry once. `details`: `version`, `minVersion`, `latest`, `command` |
| PLAN_LIMIT_EXCEEDED | platform | The plan has no room for the project. `details.reason` says which limit: `projects` (more projects of its kind running than it allows: deactivate another, or upgrade), `always_on` (from `lagecli tier always-on`: the always-on places are held by `details.alwaysOn`; swap with one of them), `database` (it includes no database service: SQLite, or upgrade), `database_dedicated` (no database instance of its own: use shared, or upgrade). Also `plan` and `plansUrl`. The message says the same in words |
| BUILD_QUOTA_EXCEEDED | platform | The builds of the last 24 hours are used up; deploying is possible again after `details.retryAt`. `details`: `reason: "builds"`, `limit`, `used`, `retryAt`, `plan`, `plansUrl` |
| UPLOAD_LIMIT | transient | Too many uploads in progress at once, or too much uploaded in 24 hours (by default 3 at once and 8 GB a day; the platform sets them). Wait and retry; do not start more uploads meanwhile. `details`: `open`/`bytes`, `limit` |
| TERMS_NOT_ACCEPTED | auth | The platform's user agreement was updated and the user has not agreed to it yet. Run `lagecli console`, give the user the link, and wait until they have agreed on the page it opens; then retry |
| DATA_QUOTA_EXCEEDED | platform | The project stores more than its plan's data space (files and database, measured every 5 minutes); new deployments are refused until it stores less. `details`: `reason: "data"`, `usedMb`, `limitMb`, `plan`, `plansUrl` |
| APPLICATION_NOT_RUNNING | user_input | The project has no current version; deploy successfully once first |
| PREVIOUS_TASK_UNRESOLVED | transient | There is a task whose result is not known (lost); retry later |
| MANIFEST_INVALID | build | A field breaks the rules of 2.1; `details.field` names it |
| RESOURCE_LIMIT_EXCEEDED | build | More resources are asked for than the platform allows |
| RESERVED_ENV_NAME | build | A variable the platform reserves is declared |
| CONFIG_MISSING_REQUIRED | user_input | Required parameters have no value: `details.missing`. Of them, `details.manual` are for the user to type, and `details.notInSource` are declared with a source file that does not contain them |
| CONFIG_CONFLICT | transient | The parameters' version changed underneath; read again, then change |
| SOURCE_INVALID | build | The source package is not acceptable (packing failed, it contains files that are not allowed, it is over the limit, the Dockerfile is not there, and so on) |
| REGISTRY_UNREACHABLE | server | The base image cannot be pulled for the build. First check the image's name and version tag and whether its registry can be reached (see base images); when the platform's own images cannot be pulled either, report to the administrator |
| BUILD_FAILED | build | The build failed; `details.buildLogTail` is the last 200 lines of the build log |
| BUILD_TIMEOUT | build | The build took more than 30 minutes |
| BUILD_INTERRUPTED | transient | The build was cancelled or interrupted; deploy again |
| BUILDER_UNAVAILABLE | server | The build service is not available for now |
| DATA_EXPORT_FAILED | local_env | The snapshot or the packing of the local data failed |
| UPLOAD_TOO_LARGE | build | The package is over the limit |
| UPLOAD_FAILED | transient | The upload was interrupted; it can be resumed |
| UPLOAD_EXPIRED | transient | The upload session expired; upload again |
| ARTIFACT_CHECKSUM_MISMATCH | transient | The checksum does not match; deploy again |
| ARTIFACT_DOWNLOAD_FAILED | transient | The server could not fetch the package; deploy again |
| DUPLICATE_DEPLOYMENT | transient | A task is already in progress (`details.deploymentId`); wait for it with `lagecli deployment` |
| DATA_IMPORT_NOT_ALLOWED | user_input | The project has been deployed successfully; local data can no longer be imported |
| AGENT_OFFLINE | server | The application server is offline |
| AGENT_LOST | server | Contact was lost while the task ran; the result is not known for now (lost) and may be corrected within 24 hours |
| RESULT_UNKNOWN | server | Still no result more than 24 hours after contact was lost |
| AGENT_RESTARTED, RUNNER_UNAVAILABLE, RUNNER_INTERRUPTED | server | The component that runs tasks on the application server was unavailable or restarted midway; the task did not finish, or was recovered by the rules |
| TASK_INVALID | server | The server refused the task |
| PORT_IN_USE | transient | The port was taken before the first deployment; deploy once more, and when it fails again the administrator has to handle it (the platform does not change the port; the address stays the same) |
| PORT_CONFLICT | server | The port of a project that is already live is taken; the address cannot change, so the administrator has to handle it |
| PORT_POOL_EXHAUSTED | server | No ports left to assign |
| DISK_SPACE_LOW | server | The server is short of disk space |
| IMAGE_TAR_INVALID | build | The image that was built does not meet the requirements |
| IMAGE_MISSING | server | The image to run is missing on the server |
| PLATFORM_MISMATCH | build | The image's architecture is not linux/amd64 |
| DATA_ARCHIVE_INVALID | local_env | The local data contains a file type or a path that is not allowed |
| DATA_INTEGRITY_FAILED | user_input | The local SQLite database failed its integrity check |
| CONTAINER_START_FAILED | app | The container exited, or keeps restarting with a non-zero exit code; the exit code is attached |
| HEALTHCHECK_FAILED | app | The container is running, but the health endpoint did not answer 2xx in time |
| PROXY_APPLY_FAILED | server | Configuring the entry failed |
| DEPLOYMENT_TIMEOUT | server | The task timed out |
| CANCELLED | platform | The task was cancelled |
| ROLLBACK_NOT_ALLOWED | platform | The target version is not valid, its image is no longer kept (`details.reason: "versions_kept"`, with `versionsKept`: choose a version that `lagecli deployments` lists with `canRollback` true), or its database service differs from the project's present one |
| SUBDOMAIN_UNAVAILABLE | user_input | The domain prefix is a reserved name or already taken; choose another |
| DATABASE_CHANGE_NOT_ALLOWED | user_input | After the project went live, the type, version or mode of mysql / postgres was changed, or the database removed. Keep the setting as it was; when a change is needed the administrator handles it |
| BACKUP_NOT_FOUND | user_input | The backup does not exist |
| WAIT_TIMEOUT | transient | The local wait ran out; the task is still going. Keep waiting with `lagecli deployment <id> --wait`; do not deploy again |

## 8. Data and backups

- Only persistent storage keeps data. Ephemeral storage is a temporary directory with a size limit, emptied on every restart. Developers cannot choose where on the server it is kept.
- Releases, rollbacks and recovery after a failure do not change data. Data is restored only with `lagecli restore`.
- A backup of a mysql / postgres database service is a SQL dump; a restore replaces the whole content of the database. Migrating local data uses a SQL dump file (see stack conventions).
- There are only two kinds of backup: the pre-deployment backup (as backupBeforeDeploy says; the database only; the most recent ones are kept, how many is set by the platform) and the pre-restore backup (the data a restore replaced; kept 14 days; it can undo that restore). There are no scheduled backups. A restore replaces only the storage the backup contains and leaves the rest alone.
- Business records store the relative storage key of an attachment, not an absolute path.
- Migrating local data: only before the project's first successful deployment, with the user's agreement, through `--import-data`. lagecli makes a consistent snapshot of `database.localPath` and packs the storage directories that have a `localPath` (symbolic links are skipped and listed in the result). After a successful import the platform deletes the data package.

## 9. The entry

- The address is assigned when the project is created and does not change afterwards (not when the administrator brings a deactivated project back either):
  - The address, `externalUrl`: a second-level domain the platform assigns (its form is the platform's, for example `https://<project ID>.<domain>/`). It is the application's only address; with public access turned off the application cannot be reached. Public access (`externalAccess`) is on by default, takes effect after the first successful deployment, and is suspended while the project is deactivated; `lagecli access external off|on` turns it off or on at any time. `externalState`: `active` in effect, `pending` takes effect after the first successful deployment, `binding` taking effect, `releasing` being turned off, `off` turned off, `asleep` the project is asleep, `suspended` the project is deactivated, `unavailable` not provided.
  - `publicUrl` (the injected `PUBLIC_URL`): always the address above.
- The application runs at the root path `/`; no path is rewritten. Build absolute links and callback addresses from `PUBLIC_URL`.
- A successful deployment means: the container is healthy, and the server itself reached it through the address. That the server can reach it does not mean visitors' networks can.
- HTTPS ends at the platform's gateway: the application listens on plain HTTP and configures no domain or certificate of its own. The request header `X-Forwarded-Proto` is the protocol the visitor really used.

## 10. Logs

The logs and deployment results the platform keeps are already redacted for the usual credentials (Authorization, Cookie, password, token, secret, private keys, passwords inside connection strings, strings that start with `dpk_`) and for this project's sensitive parameter values. Even so, the AI never repeats in the conversation something that looks like a secret.
