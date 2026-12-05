<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API

Every operation of the GitHub API this CLI offers is a command of its own. Read only the group
you need: `gthb skill show api-<group>` prints it, as does the file `api/api-<group>.md` beside
this one. Each command lists its usage and flags as `--help` prints them. A large group is cut into parts,
runs of its commands in name order: read the part whose range holds the command.

Effects: `read` changes nothing; `write` changes the service; `destructive` deletes or overwrites there.

## Groups

| Group | Read with | Commands | read | write | destructive |
|---|---|---|---|---|---|
| actions, part 1 of 6: `get-actions-cache-list` to `get-environment-public-key` | `gthb skill show api-actions-1` | 20 | 20 | 0 | 0 |
| actions, part 2 of 6: `get-environment-secret` to `get-repo-actions-policy` | `gthb skill show api-actions-2` | 23 | 23 | 0 | 0 |
| actions, part 3 of 6: `get-repo-public-key` to `list-concurrency-groups-for-workflow-run` | `gthb skill show api-actions-3` | 18 | 18 | 0 | 0 |
| actions, part 4 of 6: `list-custom-image-versions-for-org` to `list-repo-organization-secrets` | `gthb skill show api-actions-4` | 12 | 12 | 0 | 0 |
| actions, part 5 of 6: `list-repo-secrets` to `list-self-hosted-runners-in-group-for-org` | `gthb skill show api-actions-5` | 11 | 11 | 0 | 0 |
| actions, part 6 of 6: `list-workflow-run-artifacts` to `list-workflow-runs-for-repo` | `gthb skill show api-actions-6` | 3 | 3 | 0 | 0 |
| activity, part 1 of 2: `check-repo-is-starred-by-authenticated-user` to `list-received-public-events-for-user` | `gthb skill show api-activity-1` | 16 | 16 | 0 | 0 |
| activity, part 2 of 2: `list-repo-events` to `list-watchers-for-repo` | `gthb skill show api-activity-2` | 8 | 8 | 0 | 0 |
| agent-automations | `gthb skill show api-agent-automations` | 8 | 8 | 0 | 0 |
| agent-merge | `gthb skill show api-agent-merge` | 1 | 1 | 0 | 0 |
| agent-tasks | `gthb skill show api-agent-tasks` | 4 | 4 | 0 | 0 |
| agents | `gthb skill show api-agents` | 8 | 8 | 0 | 0 |
| apps | `gthb skill show api-apps` | 19 | 19 | 0 | 0 |
| billing | `gthb skill show api-billing` | 10 | 10 | 0 | 0 |
| campaigns | `gthb skill show api-campaigns` | 2 | 2 | 0 | 0 |
| checks | `gthb skill show api-checks` | 5 | 5 | 0 | 0 |
| classroom | `gthb skill show api-classroom` | 6 | 6 | 0 | 0 |
| code-quality | `gthb skill show api-code-quality` | 3 | 3 | 0 | 0 |
| code-scanning, part 1 of 2: `get-ai-scan-enablement` to `list-alerts-for-org` | `gthb skill show api-code-scanning-1` | 12 | 12 | 0 | 0 |
| code-scanning, part 2 of 2: `list-alerts-for-repo` to `list-recent-analyses` | `gthb skill show api-code-scanning-2` | 3 | 3 | 0 | 0 |
| code-security | `gthb skill show api-code-security` | 9 | 9 | 0 | 0 |
| codes-of-conduct | `gthb skill show api-codes-of-conduct` | 2 | 2 | 0 | 0 |
| codespaces, part 1 of 2: `check-permissions-for-devcontainer` to `list-repo-secrets` | `gthb skill show api-codespaces-1` | 17 | 17 | 0 | 0 |
| codespaces, part 2 of 2: `list-repositories-for-secret-for-authenticated-user` to `repo-machines-for-authenticated-user` | `gthb skill show api-codespaces-2` | 5 | 5 | 0 | 0 |
| copilot | `gthb skill show api-copilot` | 25 | 25 | 0 | 0 |
| copilot-spaces | `gthb skill show api-copilot-spaces` | 6 | 6 | 0 | 0 |
| dependabot, part 1 of 2: `get-alert` to `list-alerts-for-repo` | `gthb skill show api-dependabot-1` | 9 | 9 | 0 | 0 |
| dependabot, part 2 of 2: `list-org-secrets` to `repository-access-for-org` | `gthb skill show api-dependabot-2` | 5 | 5 | 0 | 0 |
| dependency-graph | `gthb skill show api-dependency-graph` | 2 | 2 | 0 | 0 |
| emojis | `gthb skill show api-emojis` | 1 | 1 | 0 | 0 |
| gitignore | `gthb skill show api-gitignore` | 2 | 2 | 0 | 0 |
| hosted-compute | `gthb skill show api-hosted-compute` | 3 | 3 | 0 | 0 |
| interactions | `gthb skill show api-interactions` | 6 | 6 | 0 | 0 |
| issues, part 1 of 3: `check-user-can-be-assigned` to `list-dependencies-blocking` | `gthb skill show api-issues-1` | 15 | 15 | 0 | 0 |
| issues, part 2 of 3: `list-events` to `list-labels-for-milestone` | `gthb skill show api-issues-2` | 9 | 9 | 0 | 0 |
| issues, part 3 of 3: `list-labels-for-repo` to `list-suggestions` | `gthb skill show api-issues-3` | 6 | 6 | 0 | 0 |
| licenses | `gthb skill show api-licenses` | 2 | 2 | 0 | 0 |
| meta | `gthb skill show api-meta` | 5 | 5 | 0 | 0 |
| migrations | `gthb skill show api-migrations` | 9 | 9 | 0 | 0 |
| oidc | `gthb skill show api-oidc` | 3 | 3 | 0 | 0 |
| orgs, part 1 of 4: `api-insights-get-route-stats-by-actor` to `custom-properties-for-repos-get-organization-definitions` | `gthb skill show api-orgs-1` | 14 | 14 | 0 | 0 |
| orgs, part 2 of 4: `custom-properties-for-repos-get-organization-values` to `list-attestations` | `gthb skill show api-orgs-2` | 18 | 18 | 0 | 0 |
| orgs, part 3 of 4: `list-blocked-users` to `list-pat-grant-request-repositories` | `gthb skill show api-orgs-3` | 15 | 15 | 0 | 0 |
| orgs, part 4 of 4: `list-pat-grant-requests` to `list-security-manager-teams` | `gthb skill show api-orgs-4` | 5 | 5 | 0 | 0 |
| packages, part 1 of 2: `get-all-package-versions-for-package-owned-by-authenticated-user` to `list-packages-for-authenticated-user` | `gthb skill show api-packages-1` | 13 | 13 | 0 | 0 |
| packages, part 2 of 2: `list-packages-for-organization` to `list-packages-for-user` | `gthb skill show api-packages-2` | 2 | 2 | 0 | 0 |
| projects, part 1 of 2: `get-field-for-org` to `list-items-for-user` | `gthb skill show api-projects-1` | 12 | 12 | 0 | 0 |
| projects, part 2 of 2: `list-view-items-for-org` to `list-view-items-for-user` | `gthb skill show api-projects-2` | 2 | 2 | 0 | 0 |
| pulls, part 1 of 2: `check-if-merged` to `pull-request-stacks-get` | `gthb skill show api-pulls-1` | 14 | 14 | 0 | 0 |
| pulls, part 2 of 2: `pull-request-stacks-list` to `pull-request-stacks-list` | `gthb skill show api-pulls-2` | 1 | 1 | 0 | 0 |
| rate-limit | `gthb skill show api-rate-limit` | 1 | 1 | 0 | 0 |
| reactions | `gthb skill show api-reactions` | 5 | 5 | 0 | 0 |
| repos, part 1 of 7: `check-automated-security-fixes` to `get-branch-protection` | `gthb skill show api-repos-1` | 18 | 18 | 0 | 0 |
| repos, part 2 of 7: `get-branch-rules` to `get-latest-pages-build` | `gthb skill show api-repos-2` | 19 | 19 | 0 | 0 |
| repos, part 3 of 7: `get-latest-release` to `get-repo-ruleset` | `gthb skill show api-repos-3` | 18 | 18 | 0 | 0 |
| repos, part 4 of 7: `get-repo-ruleset-history` to `list-branches-for-head-commit` | `gthb skill show api-repos-4` | 14 | 14 | 0 | 0 |
| repos, part 5 of 7: `list-collaborators` to `list-deployment-statuses` | `gthb skill show api-repos-5` | 10 | 10 | 0 | 0 |
| repos, part 6 of 7: `list-deployments` to `list-release-assets` | `gthb skill show api-repos-6` | 14 | 14 | 0 | 0 |
| repos, part 7 of 7: `list-releases` to `list-teams` | `gthb skill show api-repos-7` | 3 | 3 | 0 | 0 |
| search | `gthb skill show api-search` | 6 | 6 | 0 | 0 |
| secret-scanning, part 1 of 2: `get-alert` to `list-locations-for-alert` | `gthb skill show api-secret-scanning-1` | 5 | 5 | 0 | 0 |
| secret-scanning, part 2 of 2: `list-org-custom-patterns` to `list-repo-custom-patterns` | `gthb skill show api-secret-scanning-2` | 3 | 3 | 0 | 0 |
| security-advisories | `gthb skill show api-security-advisories` | 7 | 7 | 0 | 0 |
| teams | `gthb skill show api-teams` | 17 | 17 | 0 | 0 |
| users, part 1 of 2: `check-blocked` to `list-public-emails-for-authenticated-user` | `gthb skill show api-users-1` | 23 | 23 | 0 | 0 |
| users, part 2 of 2: `list-public-keys-for-user` to `list-ssh-signing-keys-for-user` | `gthb skill show api-users-2` | 6 | 6 | 0 | 0 |