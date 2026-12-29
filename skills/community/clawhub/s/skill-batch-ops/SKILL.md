---
name: skill-batch-ops
slug: skill-batch-ops
displayName: Skill Batch Operations
version: "2.0.0"
description: "Batch operations across many skills (3+): inventory, batch patching, multi-platform publish, version alignment, and per-item verification. Use for stale-skill sweeps, fleet-wide version bumps, or bulk ClawHub / SkillHub / GitHub sync. Trigger keywords: 批量更新 skill, batch publish, 批量补丁, 批量发布, multi-skill sync, version phantom occupation, 版本空占, 429 rate limit, 两周未更新, stale skill sweep, skill 盘点, 批量同步, align versions, bulk publish verify. Companion to skill-audit-publish which handles single-skill governance; includes the platform restriction checklist."
description_zh: "多 skill 批量运维：盘点 → 批量补丁 → 多平台发布 → 逐项验证。包含平台限制清单（版本空占、skillhub 严格校验、60s 限流、显式传参）。适用于陈旧 skill 盘点、批量版本对齐、三平台批量同步。单 skill 治理走 skill-audit-publish，本 skill 只做批量手术。"
read_when: "Operating on 3 or more skills at once: stale-skill sweeps, batch frontmatter patches, fleet-wide version alignment, or bulk platform sync."
not_for:
  - Single-skill audit / publish / sanitize (use skill-audit-publish)
  - Designing a new skill (use skill-design-guide)
  - Patching non-agent-created skills (use skill-local-overlay)
agent_created: true
---

# Skill Batch Operations

Purpose: run the same operation across N skills without repeating known platform traps N times. Division of labor: skill-audit-publish owns single-skill governance; this skill owns repetition, ordering, and rate-limit choreography.

## Workflow

1. [Deterministic] **Inventory**: freeze one observation time and freshness cutoff for the batch. Fetch account-level inventories once per reconciliation pass, then perform exact per-item version, ownership and mirror checks. Never publish blind from memory or add an item solely because it aged across the cutoff while the run was active.
2. [Deterministic] **Version decision:** Reconcile public history, authenticated author-side versions (including rejected or pending submissions), known receipts, and the pinned mirror. Compute one next patch only after identifying the highest occupied number. If author-side visibility or occupation cannot be verified, hold the item.
3. [Deterministic] **Batch patch**: apply file changes via scripts written with the file-write tool. NEVER pass multi-line content through shell heredocs or `python -c` string arguments — newlines get corrupted into literal `/n`. Each patched skill gets frontmatter validated: leading `---`, slug, displayName, version, and quoting on the version value.
4. [Deterministic] **Submit to SkillHub first where applicable.** Follow the platform's documented or observed pacing and rate-limit responses; a submit receipt alone does not advance the item. Check author approval, the public default version, and the matching package bytes. A documented tombstone excludes this platform rather than counting as an approval or authorizing a new listing.
5. [Deterministic] **Advance each verified item to ClawHub** with explicit `--slug`, `--name`, `--version`, and `--changelog`, using the platform-native path format and isolated staging. Exclude platform-generated files. A version conflict invalidates the candidate; reconcile occupied versions, reseal and obtain fresh approval. One item's review wait does not pause independent items.
6. [Deterministic] **Sync the established GitHub mirror** only after all applicable registry versions for that item are public and byte-verified. Use the approved staging tree, never an install or download directory. Update the pinned branch without force, preserving mirror-only files.
7. [Deterministic] **Verify**: distinguish accepted, approved, public, and file-verified. Verify each public version and compare the complete file set and SHA-256 against the sealed package; verify the pinned GitHub branch and preserve mirror-only files. Hold an unknown outcome rather than resubmitting.

8. [LLM] **Freshness pass**: Use the requested freshness threshold on verified release times. Compare the existing packages, make a testable change in isolated staging, and obtain approval for the exact release package. Do not update the original source as part of publication.

## Platform Restriction Checklist

| Platform | Trap | Countermeasure |
|---|---|---|
| ClawHub | Occupied non-public versions | Verify public and author-side version evidence and apply Step 2, not public Latest alone. |
| ClawHub | Platform-generated install files | Exclude them from clean staging; do not modify the installed copy. |
| ClawHub | unquoted version rejected | quote in frontmatter + explicit `--version` |
| SkillHub | strict frontmatter validation | leading `---`, slug, displayName, version |
| SkillHub | 429 on consecutive publishes | Treat the historical 60-second spacing as a starting observation, not a universal limit; follow the current platform response. |
| SkillHub | Known deleted listing | Honor the recorded tombstone. Do not submit, delete, relist, or create a lookalike to test it. Reconcile any unknown state read-only. |
| SkillHub | publish of an ALIVE existing skill = same endpoint, upserts; response `skillId=<old id> status=None`, and `latestVersion` in API only updates after review queue clears | after publish, check `latestVersion` later; do not misread it as failure |
| SkillHub | Interface and metadata may change | Use the currently documented publisher route and an authorized client. Verify the released metadata as well as the bytes. |
| SkillHub | A 503 on a read is different from an ambiguous write outcome | Retry only a safe transient read within the budget. For an ambiguous submit, reconcile that exact submission before any further write |
| GitHub | A matching release slug does not identify an existing mirror | Pin the established owner, repository, numeric ID, branch and baseline; never create a repository in an existing-mirror update |
| GitHub | Mirror-only files may be intentional | Compare the approved package to the pinned tree. Change only approved package files, preserve unrelated paths, and read back the result |
| GitHub | dot-directories get pushed and may contain private content (`.local/`, `.clawhub/`) | exclude dot-directories from the package; if one is already present remotely, stop and report it for a separately approved response |
| All | `\n` corruption in shell args | multi-line content only via written script files |
| ClawHub | New version invisible right after submit | Treat a pending security scan as in-progress: poll that version by slug, never resubmit to force it visible |

## Hard Rules

- Per-item verification is never skipped, even when the batch is large.
- Explicit publish parameters always; no reliance on frontmatter defaults for version-critical fields.
- One failure is logged and the batch continues; systemic failure (auth, network) halts the batch immediately.
- GitHub mirror updates come only from the sealed staging tree and use the pinned branch baseline. Preserve non-package files; do not delete files, rename repositories, or force-push in a maintenance batch.

## Failure Handling

- Item fails on one platform: log with the platform error text, continue the rest, include in the final failure table.
- Same item fails twice on the same platform: stop touching that item, mark MANUAL, move on.
- Auth or permission errors: stop the affected write. Use the platform's supported reauthorization path where appropriate; do not switch accounts or print credentials.
- Async scan makes one version look unpublished while the rest of the batch is public: keep polling that version by slug for at least 20 minutes; do not bump, resubmit, or rewrite batch metadata mid-run.
- If the target changes after review, halt its release and obtain fresh approval for the revised contents, target, and version. If the issue affects the batch manifest or authorization, halt the batch.
- A listing timestamp changes without a new identifiable release: apply the freshness cutoff to the newest verified release timestamp across mirrors, not an analytics or metadata refresh. If the tag and public version list disagree, hold the item.
- An existing mirror lookup returns 404, resolves to a different ID, or lacks an approved mapping: hold that item. A matching slug, default branch name, or repository name is not proof of the intended mirror; never fall back to creating a repository.

## Output Format

Final batch table: skill | ClawHub version + result | SkillHub version + result | GitHub result | verify status. Followed by a failure list (empty = clean run) and the unified version number used.
