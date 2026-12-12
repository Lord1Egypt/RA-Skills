---
name: checkly-groups
description: Organize checks with CheckGroups for shared configuration, settings inheritance, and logical organization. Use when managing multiple related checks, setting group-level defaults, or organizing monitoring by service/team. Triggers on check group, organize checks, shared configuration, group settings.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly groups

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Organize checks with shared configuration.

## Location validation

Group `locations` cannot contain retired `me-south-1` (Bahrain). Remove or replace it, including in inherited `checks.locations` and the project test run location `cli.runLocation`; imports filter it from generated groups.

## Basic check group

```typescript
import { CheckGroup } from 'checkly/constructs'

export const apiChecks = new CheckGroup('api-checks', {
  name: 'API Monitoring',
  activated: true,
  locations: ['us-east-1', 'eu-west-1'],
  frequency: 5,
  tags: ['api', 'backend'],
  environmentVariables: [
    { key: 'API_BASE_URL', value: 'https://api.example.com' },
  ],
})
```

## Assign checks to group

```typescript
import { ApiCheck } from 'checkly/constructs'
import { apiChecks } from './groups'

new ApiCheck('status-check', {
  name: 'API Status',
  group: apiChecks,  // Inherits group settings
  request: {
    url: '{{API_BASE_URL}}/status',
  },
})
```

## Reference an existing group

```typescript
import { CheckGroupV2 } from 'checkly/constructs'

// Existing numeric group ID; use this reference as a check's group property.
export const existingGroup = CheckGroupV2.fromId(123)
```

A reference links the existing group without managing its definition; legacy `CheckGroupV1.fromId()` produces the same reference. For tests of checks using either factory, CLI **10.7.1+** preserves the run-job `group: null`; no group stays `undefined`, while a declared group sends an object. The scheduling error `checkRunJobs[0].group.name is required` can indicate an older project CLI turned the reference into `{}`. Keep the reference rather than creating a replacement group; see `checkly-test`, `references/group-references.md`, for payload guidance.

## Suite grouping and defaults

Use `group` for check membership, including Playwright suites. A `playwrightChecks` config entry can refer to a config-declared `CheckGroupV2` or `CheckGroupV2.fromId()`. Removing a suite's group also removes its deployed membership. Migration warning: `groupId` and `groupName` are removed construct/config properties.

For `CheckGroupV1` (also exported as `CheckGroup`), omitted retry strategy resolves to one immediate retry in another region. Declare `RetryStrategyBuilder.noRetries()` when no retries are intended. Migration warning: `doubleCheck` is removed. Group local-script properties remain supported; the removed local-script properties on `ApiCheck` must migrate to `setupScript` and `tearDownScript`.

## Hierarchical configuration

Group settings override global defaults:

```
1. Check properties (highest priority)
2. CheckGroup properties
3. checkly.config.ts defaults
4. Account defaults (lowest priority)
```

## Alert channels per group

```typescript
import { CheckGroup, EmailAlertChannel } from 'checkly/constructs'

const emailChannel = new EmailAlertChannel('team-email', {
  address: 'team@example.com',
})

export const criticalGroup = new CheckGroup('critical', {
  name: 'Critical Services',
  alertChannels: [emailChannel],
  frequency: 1,
})
```

## Related Skills

- See `checkly-checks` for creating checks
- See `checkly-config` for global defaults
