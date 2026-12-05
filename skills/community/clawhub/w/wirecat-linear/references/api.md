<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# Linear API

Every operation of the Linear API this CLI offers is a command of its own. Read only the group
you need: `lnr skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| agent-activity | `lnr skill show api-agent-activity` | 3 | 2 | 1 | 0 |
| agent-session | `lnr skill show api-agent-session` | 6 | 2 | 4 | 0 |
| agent-skill | `lnr skill show api-agent-skill` | 5 | 2 | 2 | 1 |
| application | `lnr skill show api-application` | 1 | 1 | 0 | 0 |
| attachment, part 1 of 2: `attachment` to `attachment-link-jira-issue` | `lnr skill show api-attachment-1` | 11 | 2 | 8 | 1 |
| attachment, part 2 of 2: `attachment-link-salesforce` to `attachments-for-url` | `lnr skill show api-attachment-2` | 9 | 3 | 6 | 0 |
| audit-entry | `lnr skill show api-audit-entry` | 2 | 2 | 0 | 0 |
| comment | `lnr skill show api-comment` | 7 | 2 | 4 | 1 |
| custom-view | `lnr skill show api-custom-view` | 6 | 3 | 2 | 1 |
| customer | `lnr skill show api-customer` | 8 | 2 | 5 | 1 |
| customer-need | `lnr skill show api-customer-need` | 8 | 2 | 4 | 2 |
| customer-status | `lnr skill show api-customer-status` | 5 | 2 | 2 | 1 |
| customer-tier | `lnr skill show api-customer-tier` | 5 | 2 | 2 | 1 |
| cycle | `lnr skill show api-cycle` | 7 | 2 | 4 | 1 |
| document | `lnr skill show api-document` | 8 | 3 | 4 | 1 |
| document-content-history | `lnr skill show api-document-content-history` | 1 | 1 | 0 | 0 |
| email-intake-address | `lnr skill show api-email-intake-address` | 7 | 2 | 4 | 1 |
| emoji | `lnr skill show api-emoji` | 4 | 2 | 1 | 1 |
| entity-external-link | `lnr skill show api-entity-external-link` | 4 | 1 | 2 | 1 |
| external-user | `lnr skill show api-external-user` | 2 | 2 | 0 | 0 |
| favorite | `lnr skill show api-favorite` | 5 | 2 | 2 | 1 |
| git-automation-state | `lnr skill show api-git-automation-state` | 3 | 0 | 2 | 1 |
| git-automation-target-branch | `lnr skill show api-git-automation-target-branch` | 3 | 0 | 2 | 1 |
| initiative | `lnr skill show api-initiative` | 10 | 3 | 5 | 2 |
| initiative-label | `lnr skill show api-initiative-label` | 7 | 2 | 4 | 1 |
| initiative-relation | `lnr skill show api-initiative-relation` | 5 | 2 | 2 | 1 |
| initiative-to-project | `lnr skill show api-initiative-to-project` | 5 | 2 | 2 | 1 |
| initiative-update | `lnr skill show api-initiative-update` | 6 | 1 | 4 | 1 |
| integration, part 1 of 4: `airbyte-integration-connect` to `integration-github-import-refresh` | `lnr skill show api-integration-1` | 15 | 2 | 11 | 2 |
| integration, part 2 of 4: `integration-github-remove-code-access` to `integration-microsoft-personal-connect` | `lnr skill show api-integration-2` | 15 | 1 | 13 | 1 |
| integration, part 3 of 4: `integration-microsoft-teams` to `integration-slack-post` | `lnr skill show api-integration-3` | 13 | 0 | 13 | 0 |
| integration, part 4 of 4: `integration-slack-project-post` to `integrations` | `lnr skill show api-integration-4` | 3 | 1 | 2 | 0 |
| integration-template | `lnr skill show api-integration-template` | 4 | 2 | 1 | 1 |
| integrations-settings | `lnr skill show api-integrations-settings` | 3 | 1 | 2 | 0 |
| issue, part 1 of 3: `issue` to `issue-repository-suggestions` | `lnr skill show api-issue-1` | 14 | 5 | 7 | 2 |
| issue, part 2 of 3: `issue-search` to `issues` | `lnr skill show api-issue-2` | 10 | 4 | 6 | 0 |
| issue, part 3 of 3: `search-issues` to `search-issues` | `lnr skill show api-issue-3` | 1 | 1 | 0 | 0 |
| issue-import | `lnr skill show api-issue-import` | 11 | 3 | 7 | 1 |
| issue-label | `lnr skill show api-issue-label` | 7 | 2 | 4 | 1 |
| issue-relation | `lnr skill show api-issue-relation` | 5 | 2 | 2 | 1 |
| issue-to-release | `lnr skill show api-issue-to-release` | 5 | 2 | 2 | 1 |
| jira-project | `lnr skill show api-jira-project` | 3 | 2 | 1 | 0 |
| mutation | `lnr skill show api-mutation` | 13 | 0 | 12 | 1 |
| notification | `lnr skill show api-notification` | 13 | 3 | 9 | 1 |
| notification-subscription | `lnr skill show api-notification-subscription` | 5 | 2 | 2 | 1 |
| oauth-application | `lnr skill show api-oauth-application` | 8 | 3 | 4 | 1 |
| organization | `lnr skill show api-organization` | 8 | 2 | 4 | 2 |
| organization-domain | `lnr skill show api-organization-domain` | 1 | 0 | 0 | 1 |
| organization-invite | `lnr skill show api-organization-invite` | 8 | 3 | 4 | 1 |
| project | `lnr skill show api-project` | 12 | 4 | 6 | 2 |
| project-label | `lnr skill show api-project-label` | 7 | 2 | 4 | 1 |
| project-milestone | `lnr skill show api-project-milestone` | 6 | 2 | 3 | 1 |
| project-relation | `lnr skill show api-project-relation` | 5 | 2 | 2 | 1 |
| project-status | `lnr skill show api-project-status` | 6 | 2 | 3 | 1 |
| project-update | `lnr skill show api-project-update` | 7 | 1 | 4 | 2 |
| push-subscription | `lnr skill show api-push-subscription` | 3 | 1 | 1 | 1 |
| query | `lnr skill show api-query` | 8 | 8 | 0 | 0 |
| reaction | `lnr skill show api-reaction` | 2 | 0 | 1 | 1 |
| release | `lnr skill show api-release` | 16 | 5 | 9 | 2 |
| release-note | `lnr skill show api-release-note` | 5 | 2 | 2 | 1 |
| release-pipeline | `lnr skill show api-release-pipeline` | 8 | 3 | 3 | 2 |
| release-stage | `lnr skill show api-release-stage` | 6 | 2 | 3 | 1 |
| roadmap | `lnr skill show api-roadmap` | 7 | 2 | 3 | 2 |
| roadmap-to-project | `lnr skill show api-roadmap-to-project` | 5 | 2 | 2 | 1 |
| sla-configuration | `lnr skill show api-sla-configuration` | 1 | 1 | 0 | 0 |
| team | `lnr skill show api-team` | 9 | 3 | 3 | 3 |
| team-membership | `lnr skill show api-team-membership` | 5 | 2 | 2 | 1 |
| template | `lnr skill show api-template` | 7 | 4 | 2 | 1 |
| time-schedule | `lnr skill show api-time-schedule` | 7 | 2 | 4 | 1 |
| triage-responsibility | `lnr skill show api-triage-responsibility` | 5 | 2 | 2 | 1 |
| usage-alert | `lnr skill show api-usage-alert` | 2 | 2 | 0 | 0 |
| user, part 1 of 2: `available-users` to `user-view-preferences` | `lnr skill show api-user-1` | 18 | 4 | 14 | 0 |
| user, part 2 of 2: `users` to `users` | `lnr skill show api-user-2` | 1 | 1 | 0 | 0 |
| user-settings | `lnr skill show api-user-settings` | 3 | 1 | 2 | 0 |
| view-preferences | `lnr skill show api-view-preferences` | 3 | 0 | 2 | 1 |
| webhook | `lnr skill show api-webhook` | 6 | 2 | 3 | 1 |
| workflow-state | `lnr skill show api-workflow-state` | 5 | 2 | 2 | 1 |