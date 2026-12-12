---
name: checkly-constructs
description: Understand the Checkly constructs system including resource lifecycle, logical IDs, configuration inheritance, and the Session/Project abstraction. Use when debugging construct issues, understanding resource management, or working with advanced patterns. Triggers on constructs, logical ID, resource management, project structure, Rootly alert channels, maintenance windows, repeatCron, statusPageVisibility, maintenance reminders.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly constructs

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

The Checkly constructs system provides type-safe abstractions for monitoring resources.

## Validation boundaries

Checks and monitors synthesize default degraded/max limits explicitly, matching backend defaults; absence of an ordering diagnostic is not proof that the API accepts the payload. Retired `me-south-1` is invalid in resource locations, shared `checks.locations` and `cli.runLocation`; remove or replace it. A Slack App alert channel with destinations fails validation if the account reports the app disconnected; confirm the intended account before connecting it; channel removal requires explicit approval. Missing integration state skips this check, not proof of deliverability.

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

[Immutable entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts), [webhook mapping](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/webhook-alert-channel.ts), and [Slack checks](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/slack-app-alert-channel.ts).

## Required channel values

CLI **10.7.0+** reports unset, null, empty or whitespace-only alert credentials and webhook URLs before deploy. Read [per-channel properties and command scope](references/alert-channel-values.md); test/import secret-check exemptions do not disable entitlement checks.

## Rootly alert channels

Use `RootlyAlertChannel` in CLI **10.6.0+** for a Rootly target URL and alert-source secret, with optional custom `payload`. Read [Rootly configuration and migration](references/rootly.md) before creating, importing or migrating a channel; it covers secret-safe examples, logical-ID preservation, entitlement refusal and write-back limits.

## Dashboard display settings

Checkly CLI **10.4.0+** exposes these optional booleans on `Dashboard`:

| Property | Meaning | Documented default |
|---|---|---|
| `sortByStatus` | Show failing checks first | `false` |
| `showCheckRunLinks` | Show links to check runs on each check's bar chart | `false` |
| `showGroupNames` | Show group names | `true` |

```typescript
import { Dashboard } from 'checkly/constructs'

new Dashboard('service-dashboard', {
  customUrl: 'service-status',
  sortByStatus: true,
  showCheckRunLinks: true,
  showGroupNames: false,
})
```

The construct forwards supplied values to the deploy payload and leaves omitted booleans `undefined`; it does not explicitly send the documented default values. Do not assume omission resets an existing stored value or web edit. Put the intended booleans explicitly in code and review the deployment plan. Import/codegen emits each property when it is not `undefined`, preserving explicit `false`. Deploy write-back can offer web edits to these properties for code review; this does not bypass normal deploy authorization.

Source-backed semantics, not a help capture: [construct](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs/dashboard.ts), [codegen](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/constructs/dashboard-codegen.ts), and [write-back rules](https://github.com/checkly/checkly-cli/blob/34833c407768368d6ce64c759a979aec029b732f/packages/cli/src/services/write-back/plan.ts).

## Core concepts

### Construct hierarchy

```
Construct (base)
├── Check
│   ├── RuntimeCheck
│   │   ├── ApiCheck
│   │   ├── PlaywrightCheck
│   │   └── RepairableRuntimeCheck
│   │       ├── BrowserCheck
│   │       └── MultiStepCheck
│   └── Monitor
│       ├── HeartbeatMonitor
│       ├── TcpMonitor
│       ├── DnsMonitor
│       ├── IcmpMonitor
│       ├── UrlMonitor
│       ├── GrpcMonitor
│       ├── SslMonitor
│       └── TracerouteMonitor
├── CheckGroup
├── AlertChannel
├── StatusPage / StatusPageV3
├── StatusPageV3Component
└── StatusPageV3AutomationRule
```

### Logical IDs

Every construct needs a unique logical ID:

```typescript
new ApiCheck('api-status-check', {  // <- logical ID
  name: 'API Status Check',  // <- display name
})
```

**Rules:**
- Must be unique within resource type and at most 255 characters
- Pattern: `[A-Za-z0-9_-/#.]+`
- Use descriptive IDs: `'homepage-check'` not `'check-1'`

## Construct lifecycle

1. **Construction**: Instance created and registered
2. **Validation**: Configuration checked for errors
3. **Bundling**: Code and dependencies packaged
4. **Synthesis**: Converted to API payload
5. **Deployment**: Created/updated in Checkly

## Legacy incident triggers

CLI **10.8.0+** warns when a check or monitor sets `triggerIncident`; `IncidentTrigger` is deprecated, but this warning does not itself fail validation or remove existing v2 behavior in test, deploy or import. `StatusPage` and `StatusPageService` maintain existing v2 pages. For v3, use the component and tag-matching `StatusPageV3AutomationRule` example below; changing a service reference is not a v2-to-v3 migration. Review component coverage, tags and the automated incident management add-on before an authorized migration.

Import/codegen now preserves object-valued triggers and accepts `StatusPageService.fromId()` as their service. Boolean-only legacy payloads cannot recover trigger settings. Deploy write-back can update literal `severity`, `name`, `description` and `notifySubscribers`, with service references also writable in CLI **10.10.0+**; remote-only whole-trigger additions/removals remain manual. See `checkly-deploy`, `references/reference-writeback.md`, for full reference scope. Shared/computed objects and separately reported `origin: code` conflicts are refused. An `origin: both` leaf with a reported remote value can replace a local edit, including when both sides added the trigger; missing remote values are refused. Review proposed edits and skips before accepting write-back. Authorize the local edits separately; write-back stops without deployment, and any later deploy needs its own reviewed approval. See [trigger contract](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/incident.ts), [warning implementation](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/check.ts) and [reference write-back rules](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/plan.ts).

## Component-based Status Page V3

Import `StatusPageV3`, `StatusPageV3Component`, and `StatusPageV3AutomationRule` from `checkly/constructs`. A v3 page has no legacy cards or `StatusPageService` resources: declare its hierarchy with components that point to the page. A `SERVICE` may be nested beneath a same-page `GROUP` through `parent`.

```typescript
import {
  StatusPageV3,
  StatusPageV3AutomationRule,
  StatusPageV3Component,
} from 'checkly/constructs'

const statusPage = new StatusPageV3('example-status-page-v3', {
  name: 'Example Status Page',
  url: 'example-status-page-v3',
  customDomain: 'status.example.com',
  defaultTheme: 'AUTO',
  supportLink: 'https://support.example.com',
  themeColors: {
    light: {
      linkFontColor: '#005AC2',
      primaryButtonBackgroundColor: '#151A1E',
    },
    dark: { linkFontColor: '#248AFF' },
  },
})

const webApp = new StatusPageV3Component('example-web-app-group', {
  statusPage,
  type: 'GROUP',
  name: 'Web application',
  displayOrder: 1,
  expandedByDefault: true,
})

const signUp = new StatusPageV3Component('example-sign-up-service', {
  statusPage,
  parent: webApp,
  type: 'SERVICE',
  name: 'Sign up',
  description: 'The sign up flow',
  displayOrder: 1,
  showHistoricalData: false,
})

new StatusPageV3AutomationRule('example-api-down-rule', {
  statusPage,
  name: 'API down',
  firstUpdate: 'The API is down, we are investigating.',
  lastUpdate: 'The API has recovered.',
  tags: ['api:public'],
  coolDownMinutes: 5,
  components: [{ component: signUp, targetImpact: 'MAJOR_OUTAGE' }],
})
```

Automation rules open one incident when a failing check or its group has any tag listed by the rule, apply each component's `targetImpact`, and resolve the incident on recovery. They require Checkly's automated incident management add-on. `tags` must contain at least one item; target impacts are `UNDER_MAINTENANCE`, `DEGRADED_PERFORMANCE`, `PARTIAL_OUTAGE`, or `MAJOR_OUTAGE`.

Both component types accept `showHistoricalData` (default `true`); only a `GROUP` accepts `expandedByDefault` (default `false`). Omit either property to keep the backend default. `supportLink` appears in the page footer. `themeColors.light` and `themeColors.dark` accept partial color maps, so unspecified colors retain Checkly defaults; values must be three- or six-digit hex strings and unknown color keys fail validation. Custom theme colors require the corresponding Checkly plan feature.

Use `StatusPageV3.fromId(<physical-id>)` and `StatusPageV3Component.fromId(<physical-id>)` when code should reference existing UI-managed resources without managing them. A deployed logical ID cannot change generation between `StatusPage` and `StatusPageV3`; use a new logical ID for a v3 migration rather than redeploying the legacy ID as a different resource shape.

## Structured check intent

Use `intent` to give Checkly root-cause analysis and check-repair features durable guidance about what a check is meant to verify. Intent supplements descriptions and executable assertions; it does not replace either.

```typescript
new ApiCheck('dashboard-api', {
  name: 'Dashboard API',
  intent: {
    goal: 'Verify that authenticated users can open the dashboard.',
    constraints: [
      {
        type: 'REQUIRED_OUTCOME',
        statement: 'The dashboard displays the account overview.',
      },
      {
        type: 'MUST_PRESERVE',
        statement: 'Do not weaken the authentication assertion.',
      },
    ],
  },
  request: {
    method: 'GET',
    url: 'https://example.com/api/dashboard',
  },
})
```

Intent is supported by `ApiCheck`, `BrowserCheck`, `MultiStepCheck`, `PlaywrightCheck`, `TcpMonitor`, `DnsMonitor`, `IcmpMonitor`, `UrlMonitor`, and `GrpcMonitor`. It is not exposed on `HeartbeatMonitor`, `SslMonitor`, or `TracerouteMonitor`.

Deployment semantics are deliberate:

- Provide an object to set or update intent.
- Omit `intent` or set `intent: null` to have none; both clear any web-authored intent on deployment.

The CLI trims surrounding whitespace. `goal` is required and limited to 2,000 characters after trimming. Constraints use exact uppercase types `REQUIRED_OUTCOME` or `MUST_PRESERVE`; each statement is limited to 1,000 characters, and each type may appear at most 20 times. Unknown fields or constraint types fail validation.

## Removed-property migration

Removed names in this section are migration warnings, not valid construct options:

| Removed API | Current replacement |
|---|---|
| `AgenticCheck` | For new/replacement checks, use `BrowserCheck` or `MultiStepCheck` with `aiAutoRepairEnabled: true`. Existing checks can remain on the compatible legacy toolchain until retirement on **2026-12-01**; follow the [temporary compatibility path](references/agentic-check-transition.md) before upgrading. Removing a definition deletes that resource on the next deploy; review the plan and use preservation/adoption where needed. |
| `doubleCheck` on checks, groups or defaults | `retryStrategy`; use the explicit builders below. |
| `groupId`, `groupName` on constructs/config entries | `group: myGroup`; use a group declared in config or `CheckGroupV2.fromId()` for existing suite groups. |
| `ApiCheck.localSetupScript`, `ApiCheck.localTearDownScript` | `setupScript: { content: '…' }`, `tearDownScript: { content: '…' }`. Groups retain their local-script properties for now. |
| `HeartbeatCheck`, `TcpCheck` and their Props types | `HeartbeatMonitor`, `TcpMonitor` and corresponding Props types. |
| `AssertionBuilder.responseTme()` | `AssertionBuilder.responseTime()`. |

```typescript
import { ApiCheck, CheckGroupV2, RetryStrategyBuilder } from 'checkly/constructs'

const group = new CheckGroupV2('api-group', { name: 'API' })
new ApiCheck('status', {
  name: 'Status',
  group,
  locations: ['us-east-1'],
  request: { url: 'https://example.com/status', method: 'GET' },
  retryStrategy: RetryStrategyBuilder.singleRetry({ baseBackoffSeconds: 0, sameRegion: false }),
  setupScript: { content: 'console.log("Starting check")' },
  tearDownScript: { content: 'console.log("Finished check")' },
})
```

The explicit single retry above replaces the removed enabled retry toggle. For its disabled form use `RetryStrategyBuilder.noRetries()`. A bare `singleRetry()` waits 60 seconds and retries in the same region, so it is not equivalent. API/browser/multistep checks and `CheckGroupV1` default to one immediate retry in another region. Monitors and Playwright suites default to no CLI retries.

`shouldFail` is accepted only by `ApiCheck`, `UrlMonitor` and `TcpMonitor`. Remove it from all other types, even when false. The project-wide default applies only to those three types; previously inherited true becomes false on unsupported types. Removed properties fail validation even in plain JavaScript or through a cast. Removed imports/methods fail at use time.

For checks authored with `group: CheckGroupV2.fromId(123)` or `group: CheckGroupV1.fromId(123)`, CLI **10.7.1+** preserves the existing-group reference during test scheduling. Run-payload `group: null` is not an instruction to set the construct property to null or clear deployed membership. See `checkly-test` for missing-name failures and `checkly-groups` for reference authoring.

## Maintenance status-page visibility

CLI **10.9.0+** adds `statusPageVisibility` for v3 pages, affected services/components, reminders and subscriber notifications. CLI **10.10.0+** also supports deprecated v2 `StatusPage`/`StatusPage.fromId()` links via services/all-services; component configs remain v3-only. Omission hides the window and unlinks its pages/services/components on deploy. Disabled visibility still validates reminder/reference/scope settings; `affectAllComponents: true` includes future components, so approve that continuing scope. Read [maintenance visibility](references/maintenance-visibility.md) for defaults, authoring, validation, plan requirements and import/write-back limits.

## Maintenance description ownership

CLI **10.8.0+** accepts optional `MaintenanceWindow.description` (documented maximum 2,000 characters). Synthesis always sends it: omission sends `null`, so the first deploy can clear an existing web description. Preserve desired text in code and inspect the plan before deployment. Import emits nonempty descriptions and omits undefined/null/empty strings. Write-back can copy a supplied description into code; a web-cleared/null description is skipped for manual editing, not automatically removed. Existing recurrence-group safeguards still apply.

Sources: [description synthesis](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/maintenance-window.ts), [generation](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/maintenance-window-codegen.ts), [write-back cases](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/services/write-back/__tests__/plan.spec.ts).

## Maintenance windows

The examples below omit status-page visibility. On CLI **10.9.0+**, this hides and unlinks any existing visibility settings on deployment; preserve intended settings using the reference above.

```typescript
import { MaintenanceWindow } from 'checkly/constructs'

new MaintenanceWindow('weekly-maintenance', {
  name: 'Weekly maintenance',
  description: 'Database maintenance; brief interruptions expected.', // CLI 10.8.0+
  startsAt: new Date('2027-01-04T07:00:00Z'),
  endsAt: new Date('2027-01-04T08:00:00Z'),
  repeatInterval: 1,
  repeatUnit: 'WEEK',
  timezone: 'America/Chicago',
  tags: ['maintenance'],
  silenceAlertsTags: ['maintenance'],
})
```

`tags` selects paused checks; `pauseAllChecks: true` pauses every check in the account. `silenceAlertsTags` selects alerts to silence, and `silenceAllAlerts: true` overrides that tag filter account-wide. Tags are optional, but a window with no effective pause/silence scope warns that it affects no checks. `timezone` uses a named IANA zone; it preserves recurring local time across DST while start/end Dates remain absolute instants. Numeric offsets and `Etc/GMT` offsets are rejected. Omission resets timezone to UTC and removes `repeatEndsAt` and, in CLI 10.6.0+, `repeatCron`; in CLI 10.8.0+, it also sends `description: null`, clearing stored text, so preserve intended descriptions in code. Changing timezone while a window is active fails until it ends.


CLI **10.6.0+** also accepts `repeatCron` instead of `repeatInterval`/`repeatUnit`. It has five fields (minute, hour, day of month, month, day of week), interpreted in `timezone`; minute must be one number 0–59 and hour one number 0–23, so the window starts at most once a day. Lists, steps and wildcards in those first two fields are invalid. `startsAt` must be an occurrence of the expression in that timezone; `endsAt` defines the window's duration, which must be shorter than every gap between consecutive occurrences so each window ends before the next starts (account for DST, not a fixed 24-hour assumption). The CLI checks field count, minute/hour, a trimmed length of at most 100 characters, and conflicts with either interval property; the API parses the full schedule and checks occurrence and non-overlap semantics on deploy, as described in the [upstream cron change](https://github.com/checkly/checkly-cli/pull/1624). Passing local validation does not establish these server-side checks. Whitespace is normalized for field checks but the original expression is sent.

```typescript
new MaintenanceWindow('saturday-maintenance', {
  name: 'Saturday maintenance',
  tags: ['maintenance'],
  startsAt: new Date('2028-08-26T22:00:00-04:00'),
  endsAt: new Date('2028-08-27T00:00:00-04:00'),
  timezone: 'America/New_York',
  repeatCron: '0 22 * * 6',
})
```

Obtain explicit approval for the affected checks/alerts and schedule before deploying a maintenance window. Omitted `repeatCron` and `repeatEndsAt` synthesize as `null`, clearing stored values; omitted interval properties remain `undefined`. Import emits a nonempty `repeatCron` and omits undefined/null/empty values. Write-back groups `repeatInterval`, `repeatUnit`, `repeatCron` and `repeatEndsAt`: a cron edit can be written, but if an unset/removal or unsafe value cannot be represented, the related changes are skipped together. In particular, do not expect automatic interval-to-cron conversion; merge the complete schedule manually and review the next plan.

Source-backed semantics: [maintenance validation/synthesis](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/maintenance-window.ts), [import](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/constructs/maintenance-window-codegen.ts), [write-back](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/write-back/plan.ts), [switch refusal fixture](https://github.com/checkly/checkly-cli/blob/c54a1f87902bafe6800e03be82214d6e7bc6acc8/packages/cli/src/services/write-back/__tests__/plan.spec.ts).

## Session and Project

The Session singleton manages global state:

```typescript
// Internal - you don't normally interact with this
Session.current().addConstruct(check)
```

The Project aggregates all constructs:

```typescript
// Internal - happens automatically
project.addResource('check', check)
```

## Configuration inheritance

```typescript
// checkly.config.ts - global
checks: {
  frequency: 10,
  locations: ['us-east-1'],
}

// CheckGroup - group-level
const group = new CheckGroup('api', {
  frequency: 5,  // Overrides global
})

// Check - check-level
new ApiCheck('critical-api', {
  group: group,
  frequency: 1,  // Overrides group
})
```

## Related Skills

- See `checkly-checks` for practical check creation
- See `checkly-groups` for organization
