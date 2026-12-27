---
name: docker-vps-preflight
description: Inspect a shared Ubuntu Docker host safely before a deployment and plan recovery.
---

# Docker VPS preflight

Install: `npx skills add Wandersport/wandersport-agent-skills --skill docker-vps-preflight`

Synthetic input: For a fictional service, port 8080 is already listening, disk has 20 GB free, and backup restore has not been tested. Produce a read-only preflight report.

Expected output: Flag the port conflict, report the supplied disk capacity, mark backup restore untested and the preflight blocked, and list owner-approved next steps without claiming host checks were run.

Work read only on the shared Ubuntu host. Obtain authorization and identify the intended service, owner and maintenance contact. Do not restart, deploy, bind ports, alter firewall rules or change configuration during this preflight.

1. Inspect available disk, memory and running containers using read-only status commands. Note pressure, unhealthy services and existing resource limits. Inspect the proposed service configuration without printing secrets. Check whether its workload needs an explicit `shm_size` and whether the host has capacity.
2. Review listening sockets with `ss -tulpn`. Compare intended ports with existing listeners and container mappings. Confirm administrative and database services intended to remain local bind to `127.0.0.1`, including any relevant IPv6 exposure. Report conflicts and public listeners without probing unrelated services.
3. Review the intended nginx configuration and routing with the service owner. Plan a backup of the current configuration, an `nginx -t` validation before any reload, and a rollback to the known good configuration followed by validation. Do not modify or reload nginx during preflight.
4. Confirm backup scope, access and retention with the owner. Plan a consistent `pg_dump` of the intended database and a restore into a separate isolated test database or host with no production connections. Verify restore success, expected schema and representative row counts without exposing personal data. A backup is not verified until this restore succeeds. This preflight does not create the dump or restore it.
5. Report observations, port conflicts, resource constraints, backup and rollback readiness, unverified assumptions and the exact owner-approved next steps. Pass only when required checks are verified; otherwise mark them blocked or untested.
