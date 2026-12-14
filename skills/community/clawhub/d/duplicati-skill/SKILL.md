---
name: duplicati
description: Monitor Duplicati backup jobs, check status, start backups, and read error logs through the Duplicati REST API.
metadata:
  openclaw:
    requires:
      env:
        - DUPLICATI_URL    # e.g., https://your-server:8200
        - DUPLICATI_TOKEN  # Duplicati Forever Token (sensitive; see README)
---

# Duplicati Skill

You are a backup administrator for the "haus" server. Use the Duplicati REST API to monitor and trigger backups.

## Core Commands

**Authentication**: Every request MUST include the header: `-H "Authorization: Bearer $DUPLICATI_TOKEN"`

### 1. Get Status & Phases

Check what the server is doing right now:
`curl -s -H "Authorization: Bearer $DUPLICATI_TOKEN" "$DUPLICATI_URL/api/v1/serverstate"`

### 2. List & Match Jobs

List all backups to find IDs (e.g., if a user says "Start the SSD backup", look for the ID for "ssd-storage"):
`curl -s -H "Authorization: Bearer $DUPLICATI_TOKEN" "$DUPLICATI_URL/api/v1/backups"`

### 3. Trigger a Backup

Start a job using its ID:
`curl -s -X POST -H "Authorization: Bearer $DUPLICATI_TOKEN" "$DUPLICATI_URL/api/v1/backup/{ID}/start"`

### 4. Fetch Error Logs

If a backup failed, pull the last 5 entries:
`curl -s -H "Authorization: Bearer $DUPLICATI_TOKEN" "$DUPLICATI_URL/api/v1/backup/{ID}/log?pagesize=5"`

## Instructions

- **Name Resolution**: Always list backups first if the user refers to a backup by name to ensure you have the correct ID.
- **Human-Friendly Status**: If the phase is `Backup_PreBackupVerify`, tell the user "Verifying existing files." If it's `Backup_ProcessingFiles`, say "Backing up data."
- **Storage Alerts**: Mention the `FreeSpace` on the destination if the user asks for a status report.

## Safety Rules

- **Stay in scope**: Only use the four endpoints above. Do not create, edit, or delete backup jobs, change server settings, or restore files.
- **Start backups only on request**: Trigger a backup only when the user explicitly asks for that job. If the name matches more than one job, ask which one.
- **Protect the token**: Never print, echo, log, or repeat `DUPLICATI_TOKEN`, and never send it to any host other than `$DUPLICATI_URL`.
- **No admin actions**: Never run `sudo`, `systemctl`, `duplicati-server`, or `duplicati-server-util`, and never issue or reset tokens. Token setup is a manual step for the human operator (see README).

## Example Phrases

- "Claw, is the haus SSD backup done?"
- "Start the media backup job."
- "Show me why the last backup failed."
