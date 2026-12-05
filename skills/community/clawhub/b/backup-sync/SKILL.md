---
name: backup-sync
description: Copy, verify, and restore local file backups; compare or sync explicitly selected directory trees.
version: 1.0.10
permissions: [env, filesystem.read, filesystem.write]
metadata:
  openclaw:
    requires:
      bins: [node]
    envVars:
      - name: BACKUP_DIR
        required: false
        description: Alternate workspace for default backup and incremental hash state.
---

# Smart Backup

Run `node {baseDir}/smart-backup.js` with approved source and destination directories. Sync and restore require separate trees. Backup excludes its destination if it is under the source. Avoid roots being modified concurrently by another process. Backup copies are uncompressed. Links and special files are skipped when collecting files.

| Options | Effect |
| --- | --- |
| `--backup <source> [destination] [--dry-run]` | Create a dated backup under the selected destination; the default is `backups/smart-backups`. |
| `--backup <source> [destination] --incr [--from-manifest <manifest>]` | Copy changed files only. An incremental backup contains only its copied files. |
| `--verify <backup-directory>` | Verify copied files using the manifest. Valid legacy manifests with truncated digests report that limitation. Verification detects mismatch; it does not authenticate a backup's origin. |
| `--restore <backup-directory> <destination> [--force]` | Check manifest and hashes first, then copy. Existing files are skipped unless the user approves `--force`. |
| `--sync <source> <destination> [--dry-run] [--force] [--delete]` | Preview first. Existing files are overwritten only with `--force`; removing destination-only files also requires `--delete` and user approval. |
| `--list`, `--status`, `--dedup <directory>` | List backups, inspect status, or find duplicate file content. Deduplication requires a directory explicitly approved by the user; it reports matching paths without content or hashes. |

`--dir <path>` selects the default backup destination and listing location. Incremental hash state is local to the workspace.

Version 1.0.10 removes implicit workspace scanning and content hash output from deduplication.
