# Continuation and exact target identity

Continuation means resuming the same authorized application process and its
application document or scene. A new stats task, DCC-MCP instance, or DCC-CUA
UI `session_id` does not create the same process identity.

## CLI path

Run `dccmcp list` and preserve the exact returned instance and document/scene
metadata. If the prior row is absent, run `dccmcp doctor` and inspect the chosen
profile, registry directory, readiness, and bounded diagnostics. Zero
registration (`total: 0` or `live_instances: 0`) proves only that no matching
adapter row was found. It does not prove that the GUI application is closed.

## MCP path

Read the exact instance-qualified inventory or resource exposed by the connected
MCP server. Do not use a title, display name, process count, or stats session to
manufacture an instance identifier. If the authorization already bound a
DCC-CUA task, reattach the same exact process/document through its advertised
metadata surface before taking a fresh observation.

## Identity rules

- The OS process ID identifies a running process only after current observation.
- The native window handle identifies a window and is not a session ID.
- A DCC-MCP instance ID identifies an adapter routing target.
- A DCC-CUA UI `session_id` scopes control state.
- A stats or agent session ID identifies logical work or attribution.

None of these values is interchangeable. Preserve them separately and never
synthesize or silently substitute one for another.

## Recovery and new work

If reattachment fails, diagnose or repair the adapter and retry the same exact
authorized target. Report the blocker if it remains unrecoverable. Starting or
selecting another instance/document breaks continuation. Do that only when the
user explicitly requests an independent new task, or after the original target
is proven unrecoverable and the user agrees to replacement.

A new instance or document is valid for an explicit independent new task. Such
work is not a continuation of the original target.
