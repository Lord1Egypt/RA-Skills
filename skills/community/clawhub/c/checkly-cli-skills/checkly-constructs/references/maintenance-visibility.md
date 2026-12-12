# Maintenance visibility on status pages

Requires CLI **10.9.0+** for v3 pages and CLI **10.10.0+** for deprecated v2 pages. `MaintenanceWindow.statusPageVisibility` controls status-page display separately from check pausing (`tags`/`pauseAllChecks`) and alert silencing (`silenceAlertsTags`/`silenceAllAlerts`). A visibility-only window still warns that it affects no checks. Showing windows requires a Communicate Team or Enterprise plan, according to the [official release](https://github.com/checkly/checkly-cli/releases/tag/10.9.0). Local validation does not establish account entitlement or successful delivery of notifications.

## Ownership and defaults

Synthesis always sends the complete visibility object. **Omitting `statusPageVisibility` hides the window and unlinks every page, service and component on the next deploy**, replacing web settings. Removing individual settings resets them to these defaults:

| Property | Synthesized default |
| --- | --- |
| `enabled`, `affectAllServices`, `notifyOnStart`, `notifyOnEnd`, `suppressAutoIncidents` | `false` |
| `autoStart`, `autoEnd`, `showAffectedServices` | `true` |
| `severity` | `null` |
| `notifyBefore`, `statusPages`, `services`, `componentConfigs` | Empty arrays |
| Per-page `affectAllComponents` / component `status` | `false` / `UNDER_MAINTENANCE`; when true, all-components includes future additions |

Settings other than linked pages/services/components take effect when `enabled: true`. Setting `enabled: false` does not bypass reminder, reference, or scope validation. `showAffectedServices: false` also makes the maintenance period count as regular downtime in service uptime. Review resets, affected resources, severity, timing, subscriber emails and automation settings before authorizing deployment. Saving local source or accepting write-back does not deploy it. Existing authentication, project execution, preview and exact-plan approval requirements still apply; no plan upgrade or reference substitution is authorized by a validation failure.

## Authoring and validation

```typescript
import { MaintenanceWindow, StatusPageV3, StatusPageV3Component } from 'checkly/constructs'

const page = StatusPageV3.fromId('11111111-1111-4111-8111-111111111111')
const component = StatusPageV3Component.fromId('22222222-2222-4222-8222-222222222222')
new MaintenanceWindow('database-upgrade', {
  name: 'Database upgrade',
  tags: ['database'],
  startsAt: new Date('2027-02-15T02:00:00Z'),
  endsAt: new Date('2027-02-15T04:00:00Z'),
  statusPageVisibility: {
    enabled: true,
    notifyBefore: [{ days: 1 }, { hours: 2 }],
    notifyOnStart: true,
    notifyOnEnd: true,
    statusPages: [page],
    componentConfigs: [{
      statusPage: page,
      components: [{ component, status: 'DEGRADED_PERFORMANCE' }],
    }],
  },
})
```

Replace the example IDs with approved existing resources; references do not adopt or create them. Every `fromId()` value in `statusPageVisibility` must be the referenced resource's UUID, not a name or slug. Pages accept project `StatusPageV3` constructs or `StatusPageV3.fromId()`, services accept `StatusPageService` or its `fromId()`, and components accept `StatusPageV3Component` or its `fromId()`. CLI **10.10.0+** also accepts deprecated v2 `StatusPage` constructs or `StatusPage.fromId()` UUID references in `statusPages`. v2 pages use `services` or `affectAllServices`; `componentConfigs` remain v3-only. Mixed v2/v3 page lists are supported. A v2 reference does not adopt the page and still emits a deprecation warning; plan any v3 migration separately. The backend checks referenced page versions and service/component membership that local validation cannot establish.

- `severity`: `MINOR`, `MEDIUM`, `MAJOR` or `CRITICAL`.
- Component `status`: `OPERATIONAL`, `UNDER_MAINTENANCE`, `DEGRADED_PERFORMANCE`, `PARTIAL_OUTAGE` or `MAJOR_OUTAGE`.
- `notifyBefore`: at most three distinct durations, each totaling **60–10,080 minutes inclusive**. Use only `days`, `hours`, `minutes`, with nonnegative integer values and at least one supplied unit. Units add together; `{ days: 1 }` duplicates `{ hours: 24 }` and is refused. Empty, fractional, negative, unknown-unit and out-of-range durations fail validation.
- Linked pages require services, `affectAllServices: true`, or component configs. `affectAllServices: true` conflicts with a nonempty `services` list.
- Each component config's page must appear in `statusPages`; specify either nonempty `components` or `affectAllComponents: true`, not both. `affectAllComponents: true` includes components added to that page later; approve that continuing scope as well as current membership. Duplicate pages/services, multiple configs for one page, duplicate components within a config and declared components belonging to another page fail validation. Backend membership checks still apply to `fromId()` references.

### Existing v2 pages (CLI 10.10.0+)

```typescript
import { MaintenanceWindow, StatusPage, StatusPageService } from 'checkly/constructs'

new MaintenanceWindow('legacy-database-upgrade', {
  name: 'Legacy database upgrade',
  tags: ['database'],
  startsAt: new Date('2027-02-15T02:00:00Z'),
  endsAt: new Date('2027-02-15T04:00:00Z'),
  statusPageVisibility: {
    enabled: true,
    statusPages: [StatusPage.fromId('11111111-1111-4111-8111-111111111111')],
    services: [StatusPageService.fromId('22222222-2222-4222-8222-222222222222')],
  },
})
```

Replace both placeholder UUIDs with approved existing resources. Keep v2 page references as `StatusPage`; `StatusPageV3.fromId()` is for v3 pages only.

## Import and write-back

Import generates this block from v3 visibility payloads (and v2 in CLI **10.10.0+**), eliding default values (including an entirely default object), preserving nondefault false values, and converting API minutes to the largest whole unit: 1440 → `{ days: 1 }`, 120 → `{ hours: 2 }`, 90 → `{ minutes: 90 }`. With `affectAllServices: true`, generation omits the API's expanded service list. References prefer generated variables, then exported project friends where available, then `fromId()` with known names as comments. Public codegen does not accept project friends.

CLI **10.9.0** refused reported v2 links; **10.10.0+** generates them using the correct page class. Import requests auxiliary `status-page` entries with string ID/name and version 2 or 3, using the page name as a comment for `fromId()`. Generated/project page declarations determine their generation; legacy `statusPageVersions` does not. Without known generation, import/diff rendering falls back to v3, so inspect uncertain links instead of relabeling v2 IDs. Linked pages affecting nothing and v2 component configs are refused. Inspect failures; migration, unlinking or scope changes require separate authorization. Public codegen writes no files or account state.

CLI **10.9.0** writes only safe scalar/reminder leaves in an existing visibility block. CLI **10.10.0+** also writes page/service/component references and `affectAllServices` together, and can insert a missing literal block. It refuses unsafe references, unknown linked-page generation, invalid affected scope and separately reported local link conflicts; a missing block removed locally is not silently restored. Safe unrelated settings may still be written. Null scalar removals remain manual; empty reminder/reference lists can be written. Review every skip and local diff. See `checkly-deploy`, `references/reference-writeback.md`, for full scope and reference resolution. Authorize the account/project read and local files to edit; errors may leave partial local writes. Accepting source edits stops without deployment; any later deploy needs its own reviewed approval.

Sources: [construct and synthesis](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/constructs/maintenance-window.ts), [reminder conversion](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/constructs/internal/maintenance-window-reminders.ts), [generation](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/constructs/maintenance-window-codegen.ts), [write-back planner](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/plan.ts), [write-back cases](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/__tests__/plan.spec.ts). Source-backed summary only; no binary execution or new help capture.
