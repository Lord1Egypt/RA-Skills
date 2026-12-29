---
name: private-github-repo-upload
description: "Back up an explicitly scoped project to a verified private GitHub repository. Review allowed paths and all outgoing history, exclude credentials and unapproved data, and verify the authorized target and branch before a non-forced push."
description_zh: "安全上传私有项目到 GitHub"
description_en: "Secure private GitHub upload"
version: "1.1.7"
disable: false
agent_created: true
read_when:
  - "上传本地项目到 GitHub 私有仓库"
  - "建立私人库并和公开 Skill 分开"
  - "push a data-bearing local project to a private GitHub repository"
  - "backup a private runtime project without exposing secrets"
not_for:
  - "publishing a public Skill"
  - "uploading credentials or a whole home directory"
  - "force-pushing or rewriting an existing remote repository without explicit approval"
slug: "private-github-repo-upload"
displayName: "private-github-repo-upload"
---

# Private GitHub Project Backup

Use only for a user-authorized backup of one specifically named project to one verified private GitHub repository. Local approval of scope does not authorize creating a repository, changing visibility or pushing independently.

1. **Scope.** Identify the exact project root, owner, existing repository, branch and allowed paths. Exclude the home directory and broad personal folders; never recurse through symlinks, junctions, submodules or unrelated roots. Private project data is excluded unless the user approved its exact scope. Exclude credential stores, keys, environment files, app memory, caches and public Skill copies.
2. **Review staging.** Use explicit path allowlists and inspect the actual staged files, not only `.gitignore`. Check size and content for secrets without echoing matches. For an existing Git repository, entire history reachable from the proposed push may leave the device; verify those outgoing objects too. If old history is not approved or cannot be audited, stop; propose a separately reviewed clean snapshot instead. Do not rewrite history.
3. **Verify the destination.** Use normal configured authentication. Confirm the exact owner, repository ID, private visibility, expected branch and remote tip. Explicitly look up an existing target; 404 is ambiguous and does not authorize creating or renaming. Only create a new private repository when the exact owner/name and creation operation are separately approved; prove private visibility before transmitting files or commits.
4. **Approve and push.** Present allowed paths, exclusions, the commit/tag range that will leave the device, and the destination. Use a supported non-persistent authentication channel and a credential-free remote URL. Push only the approved branch with a normal fast-forward update. If the branch advanced, the target changed, permission was denied, or a write result is unknown, stop. Reconcile the outcome read-only; never force, reset, change credentials to bypass denial, or send through a second route while status is unknown.
   - Bind the approved range to the resolved local commit ID, the observed remote tip, and the single destination ref. Verify that the configured client will not include implicit tags, other ref updates, or additional destinations. If the tip or effective ref set differs from the approval, stop and review the changed range or scope; a clean worktree by itself does not make it safe to proceed.
5. **Read back.** Verify repository identity, private visibility, branch head, and approved content at the actual remote revision. Compare raw file bytes or Git blob IDs after accounting for line-ending policy. A dirty worktree or matching tree is not proof of commit identity. Report successful, blocked and unresolved results without transmitting source content in the status report.

Fictional example: an allowlist may include `src/`, `tests/` and `docs/`, while excluding `local-state/` unless explicitly approved. A private repository is still a remote disclosure; verify who can access it before including sensitive project data.
