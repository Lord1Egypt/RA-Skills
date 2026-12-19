---
name: docker-essentials-verification-checker
description: Use when an agent has run Docker Essentials (docker-essentials by arnarsson) and its output is about to be trusted: it verifies that the container, image, volume, or network the agent claims to have created, stopped, or removed actually matches docker ps, inspect, and system state, and that destructive prune and force-remove commands hit only their intended targets. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside docker-essentials; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: docker-essentials
  subject-publisher: arnarsson
  subject-version: 1.0.0
---

# Docker Essentials Verification Checker

Docker Essentials is a command reference for the Docker CLI: container lifecycle (`docker run`, `stop`,
`start`, `rm`), inspection and debugging (`docker logs`, `exec`, `inspect`, `stats`, `top`), image work
(`build`, `pull`, `tag`, `push`, `rmi`), Docker Compose operations, networking, volumes, and system cleanup
with the prune family. The skill's value is that an agent reaches for the right command quickly. Its risk is
the mirror image: Docker commands act immediately on real workloads, several of them are destructive, and an
agent's summary of what a command did is not evidence that it did it. This checker reads the daemon's own
state after the fact and compares it against the claim before the claim counts.

## What the subject claims

- `docker ps` lists running containers and `docker ps -a` lists all containers including stopped ones, so
  state claims can be checked directly.
- `docker inspect container_name` returns full container details, and `docker inspect -f
  '{{.NetworkSettings.IPAddress}}'` extracts a single field.
- `docker run` flags carry specific meanings: `-d` detached, `-p` host to container port mapping, `-v` volume
  mount, `-e` environment variable, `--name` a chosen name, `--rm` auto-remove on exit.
- `docker build -t myapp:1.0 .` builds and tags an image from a Dockerfile, with `--no-cache` and
  `--build-arg` as documented variants.
- The prune family removes unused resources at widening scope: `docker container prune`, `docker image prune`,
  `docker volume prune`, and `docker system prune`, with `-a` and `--volumes` widening what goes.
- Compose operations mirror the CLI: `docker-compose up -d`, `down`, `down -v` (which also removes volumes),
  `logs`, and `up -d --scale web=3`.

## Failure modes this checker watches

**Claimed state, actual state differs.** An agent can report a container running with the right port published
when the container exited on startup, was created under a different name, or published a different port. The
summary reads fine; the service is down or unreachable.

**Prune scope wider than intended.** The difference between `docker system prune`, `docker system prune -a`,
and adding `--volumes` is the difference between clearing stopped containers and deleting images and data
volumes. Run at the wrong scope, cleanup becomes data loss, and the command's own output buries the loss in a
reclaimed-space total.

**Force remove and down -v destroying live work.** `docker rm -f` kills a running container, and
`docker-compose down -v` deletes the project's volumes, including a database volume like the document's own
`postgres-data` example. Aimed at the wrong target, either one takes out a workload that was never meant to
stop.

**Wrong target by similar name.** Container and image names are free text, and environments accumulate near
duplicates (myapp:1.0, myapp:latest, my-nginx). Stopping, removing, or tagging the wrong one is silent until
someone notices the missing service or the mislabeled release.

**Build that is not what its tag claims.** A build run in the wrong context directory, with cache hiding a
stale layer, or from `Dockerfile.dev` instead of the production Dockerfile, produces an image whose tag
promises one thing and whose contents are another. `docker images` shows the tag either way.

**Exec and logs read from the wrong container.** `docker logs --tail 100` and `docker exec` answer for
whichever container they are pointed at. Debugging conclusions drawn from a sibling container's logs send the
fix to the wrong service while the real fault keeps running.

## Procedure

1. After any lifecycle claim, run `docker ps -a` and find the exact container by name or ID. Confirm its
   status, image, and published ports match the claim, including the `-p` host and container sides.
2. For detail claims, run `docker inspect <container>` and read the fields directly: state, image, mounts,
   environment, and network settings. Do not accept the agent's paraphrase of inspect output.
3. Before any prune, `rm -f`, `rmi`, or `down -v` is trusted as safe, list what it will touch: `docker ps -a`,
   `docker images`, `docker volume ls`, and `docker system df`. After it runs, list again and diff. Anything
   gone that was not named in the intent fails.
4. For a build claim, confirm the image exists with the stated tag in `docker images`, and check the build
   context and Dockerfile used, including whether `--no-cache` or a custom `-f` file applied. Inspect the
   image history when the contents matter.
5. For Compose claims, run `docker-compose ps` and compare service states and replica counts against the
   claim, especially after `--scale`.
6. For debugging conclusions, confirm the logs or exec output came from the intended container by matching the
   container name in the command to the failing service, and check `docker logs -t` timestamps against the
   incident window.
7. Treat a container that shows `Exited` in `docker ps -a` as a failed run claim, whatever the original
   `docker run` output said, and read its logs before passing any verdict.

## Verdict form

`DOCKER-ESSENTIALS-VERIFY: PASS` or `DOCKER-ESSENTIALS-VERIFY: FAIL <mode> <evidence>` with fields: command claimed, container or image identifier, state read back, and any resources removed.

## Worked example

Example run: an agent reports it cleaned up disk space with `docker system prune` and that all services are
unaffected. The checker's before and after diff of `docker volume ls` shows the `postgres-data` volume gone,
because the command actually ran with `--volumes`. Verdict: `DOCKER-ESSENTIALS-VERIFY: FAIL prune-scope-wider
volume postgres-data removed, not named in intent`. The loss is surfaced immediately, while a restore from
backup is still possible, instead of at the next database start.

## Limits

This checker reads daemon state at the moment of checking. It cannot prove who ran a command, reconstruct
resources already deleted before the first check, or judge whether a container's workload is healthy inside,
only that Docker reports it running. Registry state behind `docker push` and `pull` is verified only as far as
local tags and digests show.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "docker-essentials-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
