# Reference write-back (CLI 10.10.0+)

The interactive deploy alternative **Update my code with the changes made in Checkly** writes local source and stops without deploying. Authorize the exact account/project read and local files to edit, inspect changes and skips (including partial writes on error), then obtain separate approval for a later reviewed deployment plan. Loading project/config code still executes it; this is not an offline preview. Existing authentication, secrets, validation, entitlement and deployment gates remain in force.

| Resource | Newly writable references |
| --- | --- |
| Check/monitor | `group`, existing object-valued `triggerIncident.service` |
| `StatusPageV3Component` | `statusPage`, `parent` |
| `StatusPageV3AutomationRule` | `statusPage`, `components` and their impacts |
| `MaintenanceWindow` | `statusPageVisibility.statusPages`, `services`, `componentConfigs`, together with `affectAllServices`; a missing visibility block can be inserted |

`alertChannels`, `privateLocations` and deprecated v2 `StatusPage.cards` (including card service lists) remain manual. Removed scalar references (such as group/parent/service), whole-trigger additions/removals, secrets, unsafe computed/shared expressions and separately reported local conflicts are not automatically repaired. Supported reference arrays can reflect removals using updated or empty arrays. A reported `origin: both` value can replace a local edit under the existing rules; review it explicitly.

A construct declared earlier in the same file uses its top-level variable, exported or not. A construct in another file uses its export, adding/reusing an ESM import or CommonJS require with collision-safe names. Resources not managed by the project use `<Construct>.fromId()`; this references them without adoption. Missing exports, later same-file declarations, unknown declaration files, import cycles, unreadable dependency files or unresolved aliases that prevent ruling out cycles cause refusal with manual guidance. Do not replace a refused project reference with `fromId()` merely to bypass the refusal.

Maintenance links are written together to keep page/service/component scope consistent with `affectAllServices`. Equivalent links (including ordering/default differences) are left alone; expanded services are suppressed for all-services scope. A refused link or a local link conflict holds the group back, while safe scalar settings may still be written. Missing blocks are refused if removed locally, if links affect nothing, or if their references cannot be written. v2 pages use services/all-services, never component configs. Project page classes and valid preview auxiliary metadata determine v2/v3 generation; unknown generation refuses changed links even though import/diff rendering can fall back to v3. Legacy `statusPageVersions` is not authoritative. This does not migrate deprecated v2 pages.

Write-back output shows import changes before the construct diff and retains the construct’s opening line as context, including for distant edits. These are source-described output semantics, not a terminal capture.

Source-backed summary, not binary output: [planner](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/plan.ts), [reference resolution](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/references.ts), [import handling](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/imports.ts), [regression cases](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/__tests__/plan.spec.ts), [deploy alternative](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/commands/deploy.ts).
