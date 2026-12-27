---
name: agent-skill-lifecycle-manager
description: "Plan skill releases, migration and rollback. Use for versioning, deprecation, dependency changes and evidence-based retirement."
---

# Manage versions
Inventory current version, consumers, aliases, required resources, known failures and last verified working revision. Compare the candidate's inputs, defaults, permissions and outputs. Missing use records cannot establish disuse.

Choose patch for compatible fixes, minor for additive behaviour or major for breaking contracts. Call out expanded authority separately and require explicit scope before using it. Hold a release on unresolved critical failures. Keep a migration map from old calls to new calls, including a representative example.

Produce release notes, preflight checks, rollback trigger, previous recoverable version and post-change readback. For a rename, test an old call and a new call before retiring the alias. If an output key disappears unexpectedly, restore the compatible version and verify consumers against the original fixture.

For planning requests make no changes. For authorised actions touch only the named target. Confirm the saved revision and rerun acceptance checks. Distinguish proposed, saved, installed and verified status. Never delete or schedule work implicitly.

## Decision checks

Record current and proposed versions, consumer compatibility, immutable recovery reference and owner. Run a small canary with a predeclared failure threshold. On breach freeze promotion, verify permission and restore the known-good version only when authorised. Recheck the failing case and a control. Keep the failed release available for diagnosis.

## Worked example

A canary breaks an existing output field. Plan recovery.

Halt rollout and verify a compatible recovery reference.

**Boundary case** — The prior reference is missing. Stop and locate a verified recovery point.
