# Migration retention checklist (planning only)

Discover configured roots through supported metadata rather than assuming one home path or one agent. Do not change configuration or scan other identities as a side effect.

## Portable authored material

Retain identity/persona/operating instructions, authorized memory and its provenance, project/source/Git history, unique documents/data/media, and complete custom skill bundles including scripts, references, schemas, assets and licenses. Learned-skill archives and change metadata may live outside workspaces. Personal libraries and external symlink targets may not be included in a state archive. Do not combine other users' private memory with the requesting agent.

## Protected runtime recovery

Consult the currently installed OpenClaw backup documentation for config/includes, shared/per-agent stores, channel/provider credential state and plugin-declared resources. Use a supported consistent capture and verify coverage. Do not copy live SQLite/WAL files as a claimed consistent backup, expose keys in notes, or treat config-only export as full recovery. Local tar archives are not inherently encrypted.

Record backup existence, age, coverage, integrity and restore proof independently; unknown remains unknown. This skill does not create or restore backups. If an engine requires stopping a service, treat that as a separate operator-controlled decision.

## Host dependencies

Record tool/app/runtime versions, external project and library locations, absolute paths/symlinks, protected secret providers/keychains, service environment and required OS permissions. Preserve active repair/rollback dependencies until replacement is proven. A copied workspace cannot recreate OS consent or an unavailable external secret store.

## Activation plan

Restore into isolated staging, verify inventories and database roles, inspect path references, and obtain the necessary new-host permissions. Avoid two active old/new installations using the same messaging identity. Review restored pending work, approval and delivery state before activation. Test actual model/tool/channel behavior, not just file presence.

Document each of these as planned, passed, failed, blocked or not_run. Do not claim migration complete from Markdown portability alone.
