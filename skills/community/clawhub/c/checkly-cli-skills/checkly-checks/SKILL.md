---
name: checkly-checks
description: Create and configure Checkly checks including API checks, browser checks, and multi-step checks. Covers check types, assertions, retry strategies, and Playwright integration. Use when creating synthetic monitoring checks, validating APIs, testing web applications, or defining check behavior. Triggers on create check, API check, browser check, Playwright, assertions, monitoring.
allowed-tools: Read Bash(checkly whoami:*) Bash(checkly checks list:*) Bash(checkly checks get:*) Bash(checkly account plan:*) Bash(checkly account usage:*)
---

# checkly checks

Commands are written as `checkly <command>`. Install the pinned CLI in the project with `npm install --save-dev --save-exact checkly@10.10.0`, then run each command as `npx --no-install checkly <command>`; the project-local binary is not on `PATH`, and this form never downloads a different version.

Create API checks, browser checks, and multi-step checks.

CLI **10.8.0+** renders unfinished API/browser/multi-step result details without requiring run data: `RUNNING`/`CANCELLED` appear as `running`/`cancelled`, missing response time as `-`, and absent request/response/errors are tolerated. Finished results retain their outcome. This fixes `test-sessions get <session-id> --result <result-id>` and the shared formatter used by `checks get <check-id> --result <result-id>` in detail/Markdown output; it adds no test reporter field or polling guarantee. JSON retains the API payload, including pending data when supplied. [Result formatter](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/formatters/check-result-detail.ts); [result schema](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/rest/check-results.ts).

CLI **10.8.0+** warns when checks set legacy `triggerIncident`, which only works with v2 status pages; the warning does not itself block validation. For v3 automation, use component/tag-matching `StatusPageV3AutomationRule` constructs, not a service-reference substitution. Import preserves object-valued triggers, but old boolean-only payloads cannot recover their settings. Write-back supports scalar trigger edits; CLI **10.10.0+** also supports changes to a check's `group` and to `triggerIncident.service` in an existing object-valued trigger. Whole-trigger additions/removals and removed scalar references remain manual; unsafe references, shared/computed objects and separately reported local conflicts can still be refused. Review every skip and local diff; write-back stops without deployment, and a later deploy requires separate approval. See `checkly-constructs`, “Legacy incident triggers,” and `checkly-deploy`, `references/reference-writeback.md`, for migration and write-back limits. [Immutable base-check validation](https://github.com/checkly/checkly-cli/blob/615054d3a8b91f594ea2f4b1e53ddcd3313b4e9d/packages/cli/src/constructs/check.ts); [reference write-back rules](https://github.com/checkly/checkly-cli/blob/fa9a7426efad40b94bafc6c5ecb262cf6d2ae419/packages/cli/src/services/write-back/plan.ts).

## Check types overview

| Check Type | Use Case | Technology |
|------------|----------|------------|
| **API Check** | HTTP endpoints, REST APIs | HTTP requests + assertions |
| **Browser Check** | Web applications, user flows | Playwright/Puppeteer |
| **Multi-Step Check** | Sequential API workflows | Playwright request API |
| **Playwright Check Suite** | Full test suites | Playwright projects |

## Structured check intent

`ApiCheck`, `BrowserCheck`, `MultiStepCheck`, and `PlaywrightCheck` accept an `intent` property for durable root-cause-analysis and check-repair guidance:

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
    assertions: [AssertionBuilder.statusCode().equals(200)],
  },
})
```

Intent is separate from the check description and executable assertions. Provide an object to set or update intent; omit it or set `intent: null` to have none. Both omission and `null` clear any web-authored intent on deployment. The CLI trims values and rejects unknown fields. `goal` is required and limited to 2,000 characters. Constraint types are exact uppercase `REQUIRED_OUTCOME` or `MUST_PRESERVE`, with at most 20 of each type and 1,000 characters per statement.

## Automatic check repair

`BrowserCheck` and `MultiStepCheck` can manage their automatic-repair override with `aiAutoRepairEnabled`:

```typescript
new BrowserCheck('checkout-browser', {
  name: 'Checkout browser flow',
  code: { entrypoint: './checkout.spec.ts' },
  aiAutoRepairEnabled: true,
})
```

- Omit the property to reset the check to account-level inheritance on deployment.
- Use `true` or `false` to override the account default for that check.
- Use `null` to make the check inherit the account-level setting explicitly.

Only `true`, `false` or `null` are accepted; other values fail validation. Use this property only on `BrowserCheck` and `MultiStepCheck`. Do not infer support from `intent`, which has a wider construct surface. Deployment resets omitted overrides to account inheritance; preserve a desired per-check web setting by declaring it in code.

On unsupported constructs such as `ApiCheck`, `PlaywrightCheck`, and monitors, TypeScript rejects `aiAutoRepairEnabled`, but plain JavaScript (or a type assertion) can pass it without a diagnostic. The unsupported input is ignored; synthesis sends the base account-inheritance value, not the requested override. A clean local validation, test, or deployment therefore does not prove automatic repair was enabled. This is different from the explicit diagnostics for removed properties.

## API Checks

Monitor HTTP endpoints with assertions.

### Basic API check

```typescript
// __checks__/api-status.check.ts
import { ApiCheck, AssertionBuilder } from 'checkly/constructs'

new ApiCheck('api-status-check', {
  name: 'API Status Check',
  request: {
    url: 'https://api.example.com/status',
    method: 'GET',
    assertions: [
      AssertionBuilder.statusCode().equals(200),
      AssertionBuilder.responseTime().lessThan(500),
    ],
  },
})
```

### API check with headers

```typescript
// Note: API_TOKEN is a user-defined environment variable for YOUR API checks.
// It is NOT required by Checkly CLI itself. Define it in your .env or CI secrets
// based on your application's authentication needs.

new ApiCheck('authenticated-api-check', {
  name: 'Authenticated API',
  request: {
    url: 'https://api.example.com/user/profile',
    method: 'GET',
    headers: [
      { key: 'Authorization', value: 'Bearer {{API_TOKEN}}' },  // Your custom token
      { key: 'Content-Type', value: 'application/json' },
    ],
    assertions: [
      AssertionBuilder.statusCode().equals(200),
      AssertionBuilder.jsonBody('$.user.id').isNotNull(),
      AssertionBuilder.jsonBody('$.user.email').contains('@'),
    ],
  },
  environmentVariables: [
    { key: 'API_TOKEN', value: process.env.API_TOKEN!, locked: true },
  ],
})
```

### API check with request body

**Warning:** a check that sends `POST`, `PUT`, `PATCH` or `DELETE` changes data in the target application on every scheduled run. Point it at a test tenant or an endpoint built for synthetic traffic, and clean up what it creates.

```typescript
new ApiCheck('create-user-api', {
  name: 'Create User API',
  request: {
    url: 'https://api.example.com/users',
    method: 'POST',
    headers: [
      { key: 'Content-Type', value: 'application/json' },
    ],
    body: JSON.stringify({
      name: 'Test User',
      email: 'test@example.com',
    }),
    assertions: [
      AssertionBuilder.statusCode().equals(201),
      AssertionBuilder.jsonBody('$.id').isNotNull(),
      AssertionBuilder.headers('Location', '(/users/[0-9]+)').notEmpty(),
    ],
  },
})
```

### Advanced assertions

```typescript
new ApiCheck('advanced-assertions', {
  name: 'Advanced API Assertions',
  request: {
    url: 'https://api.example.com/products',
    method: 'GET',
    assertions: [
      // Status code
      AssertionBuilder.statusCode().equals(200),
      
      // Response time
      AssertionBuilder.responseTime().lessThan(1000),
      
      // Headers
      AssertionBuilder.headers('Content-Type').contains('application/json'),
      AssertionBuilder.headers('X-RateLimit-Remaining').greaterThan(0),
      
      // JSON body (JSONPath)
      AssertionBuilder.jsonBody('$.products[0].id').isNotNull(),
      AssertionBuilder.jsonBody('$.products.length').greaterThan(0),
      AssertionBuilder.jsonBody('$.products[0].name').isNotNull(),
      AssertionBuilder.jsonBody('$.products[*].price').greaterThan(0),
      
      // Text body
      AssertionBuilder.textBody().contains('success'),
      
      // JSON Schema validation
      AssertionBuilder.jsonBody('$').hasSchema({
        type: 'object',
        properties: {
          products: { type: 'array' },
          total: { type: 'number' },
        },
        required: ['products', 'total'],
      }),
    ],
  },
})
```

### Setup and teardown scripts

```typescript
new ApiCheck('with-setup-teardown', {
  name: 'API with Setup/Teardown',
  setupScript: {
    content: `
      // Setup: Generate auth token
      const response = await fetch('https://api.example.com/auth/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_id: process.env.CLIENT_ID,
          client_secret: process.env.CLIENT_SECRET,
        }),
      })
      const { access_token } = await response.json()
      process.env.AUTH_TOKEN = access_token
    `,
  },
  request: {
    url: 'https://api.example.com/protected',
    method: 'GET',
    headers: [
      { key: 'Authorization', value: 'Bearer {{AUTH_TOKEN}}' },
    ],
    assertions: [
      AssertionBuilder.statusCode().equals(200),
    ],
  },
  tearDownScript: {
    content: `
      // Teardown: Log result
      console.log('Check completed:', response.status)
    `,
  },
})
```

## Browser Checks

Monitor web applications with Playwright.

### Basic browser check

```typescript
// __checks__/homepage.spec.ts
import { test, expect } from '@playwright/test'

test('homepage loads successfully', async ({ page }) => {
  // Navigate
  const response = await page.goto('https://example.com')
  expect(response?.status()).toBeLessThan(400)
  
  // Verify title
  await expect(page).toHaveTitle(/Example Domain/)
  
  // Take screenshot
  await page.screenshot({ path: 'homepage.jpg' })
})
```

### Login flow check

```typescript
// __checks__/login.spec.ts
import { test, expect } from '@playwright/test'

// Note: TEST_EMAIL and TEST_PASSWORD are user-defined environment variables
// for YOUR specific checks - NOT required by Checkly CLI itself.
// Set them in your local .env or CI/CD secrets as needed for your app.
// Use a dedicated test account, never a real user's credentials.

test('user can login', async ({ page }) => {
  // Navigate to login page
  await page.goto('https://app.example.com/login')
  
  // Fill credentials (using your own env vars)
  await page.fill('input[name="email"]', process.env.TEST_EMAIL!)
  await page.fill('input[name="password"]', process.env.TEST_PASSWORD!)
  
  // Submit form
  await page.click('button[type="submit"]')
  
  // Verify redirect to dashboard
  await expect(page).toHaveURL(/\/dashboard/)
  
  // Verify user is logged in
  await expect(page.locator('.user-name')).toContainText('Test User')
})
```

### E-commerce flow check

**Warning:** this check submits an order on every scheduled run. Point it only at a sandbox or test-mode storefront with a test payment method; never run it against live checkout.

```typescript
// __checks__/checkout.spec.ts
import { test, expect } from '@playwright/test'

test('complete purchase flow', async ({ page }) => {
  // Browse products
  await page.goto('https://shop-staging.example.com')
  await page.click('text=Shop Now')
  
  // Add to cart
  await page.click('button[data-testid="add-to-cart"]')
  await expect(page.locator('.cart-count')).toHaveText('1')
  
  // Go to checkout
  await page.click('a[href="/cart"]')
  await page.click('text=Proceed to Checkout')
  
  // Fill payment info (sandbox test card only)
  await page.fill('input[name="cardNumber"]', '4242424242424242')
  await page.fill('input[name="expiry"]', '12/25')
  await page.fill('input[name="cvc"]', '123')
  
  // Complete order
  await page.click('button[type="submit"]')
  
  // Verify success
  await expect(page.locator('.order-confirmation')).toBeVisible()
  await expect(page).toHaveURL(/\/orders\/\d+/)
})
```

### Browser check with construct

```typescript
// __checks__/homepage-browser.check.ts
import { BrowserCheck } from 'checkly/constructs'

new BrowserCheck('homepage-browser-check', {
  name: 'Homepage Browser Check',
  frequency: 5,
  locations: ['us-east-1', 'eu-west-1'],
  code: {
    entrypoint: './homepage.spec.ts',
  },
})
```

## Multi-Step Checks

Sequential API workflows use Playwright's request fixture. Use a Browser Check when the workflow needs a browser page.

```typescript
// __checks__/multi-step.check.ts
import { MultiStepCheck } from 'checkly/constructs'

new MultiStepCheck('multi-step-check', {
  name: 'Multi-Step API Flow',
  locations: ['us-east-1'],
  code: { entrypoint: './multi-step.spec.ts' },
  runtimeId: '2025.04',
})
```

```typescript
// __checks__/multi-step.spec.ts
import { test, expect } from '@playwright/test'

test('API status and catalog', async ({ request }) => {
  const health = await request.get('https://api.example.com/status')
  expect(health.ok()).toBeTruthy()
  const catalog = await request.get('https://api.example.com/products')
  expect(catalog.ok()).toBeTruthy()
})
```

## Check configuration

### Schedule configuration

Retired `me-south-1` is invalid in check locations, including inherited defaults and test-only checks. Choose a supported location before validation or deployment.

```typescript
new ApiCheck('scheduled-check', {
  frequency: 5,  // minutes: 1, 5, 10, 15, 30, 60, 120, 1440
  locations: [
    'us-east-1',
    'us-west-1',
    'eu-west-1',
    'ap-southeast-1',
  ],
  activated: true,  // Schedule check to run
  muted: false,     // Send alerts
})
```

### Response-time validation

`degradedResponseTime` and `maxResponseTime` are top-level `ApiCheck` properties. Omitted values are sent explicitly as 5000 ms degraded and 20000 ms maximum, matching existing backend defaults. They control check-state thresholds and are separate from `AssertionBuilder.responseTime()` request assertions.

The standard client-side ceiling for both API-check properties is 30 seconds. When the authenticated account advertises extended response-time limits, the CLI skips that fixed ceiling and lets the Checkly API enforce the account-specific limit. Do not assume that entitlement is present: run `checkly test` with the target account and treat its validation or API response as authoritative. Older or self-hosted APIs that do not expose account feature flags keep the standard ceiling.

`ApiCheck` checks ordering only when both values are explicit: degraded must not exceed maximum. For example, only `degradedResponseTime: 25000` produces no ordering diagnostic, but synthesis still sends the default maximum of 20000 ms. Absence of that diagnostic is not proof of total project validity or live API acceptance. Set both thresholds to an ordered pair.

### Tags and organization

```typescript
new ApiCheck('tagged-check', {
  name: 'Tagged Check',
  tags: ['production', 'critical', 'api'],
})
```

### Alert configuration

`SlackAppAlertChannel.slackChannels` accepts real `#channel` names, channel IDs such as `C0123456789`, or `@handles`. Invite the Checkly app to private channels. With nonempty destinations, `validate`, `deploy`, `test`, `pw-test` and normal `import plan` execution fail if the account reports the app as disconnected, even for a previously deployed channel. Confirm the intended account before connecting the app at its integration settings; channel removal requires explicit approval. Connection does not establish plan entitlement. Missing integration state in an older API response skips this connection check; it does not prove alerts can be delivered.

CLI **10.5.0+** refuses managed alert channels with `Integration not included in your plan` when the account reports their integration as `entitled: false`, including previously deployed channels. This blocks `validate`, `test`, `pw-test`, `deploy` (including `--no-plan`) and normal `import plan` execution (including `--preview`, when the existing local project contains an unentitled managed channel). Slack `connected` and `entitled` are separate: a connected app can still be refused, and a disconnected, unentitled app can report both errors. Email, plain webhook channels and `AlertChannel.fromId()` references are exempt from this entitlement check. An omitted integration or `entitled` field skips it; absence of a diagnostic is not proof that alerts work. Never bypass the gate by changing channel type, reference style or validation behavior. Obtain explicit approval before removing alert channels or changing plans; never automatically upgrade or pay.

[Immutable entitlement source](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/alert-channel.ts), [webhook mapping](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/webhook-alert-channel.ts), and [Slack checks](https://github.com/checkly/checkly-cli/blob/0d8b571a18ee1ef2a35b6ac991349ab2abdb4384/packages/cli/src/constructs/slack-app-alert-channel.ts).

```typescript
import {
  EmailAlertChannel,
  SlackAppAlertChannel,
  TelegramAlertChannel,
} from 'checkly/constructs'

const emailChannel = new EmailAlertChannel('email-alerts', {
  address: 'team@example.com',
})

// For new Slack notifications, prefer the Checkly Slack App channel.
// Use project-discovered #channels, channel IDs or @handles; do not invent them.
const slackAppChannel = new SlackAppAlertChannel('slack-app-alerts', {
  name: 'Slack App alerts',
  slackChannels: ['#alerts'],
})

// Keep bot credentials in the environment. messageThreadId routes alerts to
// one forum topic inside a Telegram group; omit it for the main chat.
function requireEnv(name: string): string {
  const value = process.env[name]
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`)
  }
  return value
}

const telegramChannel = new TelegramAlertChannel('telegram-alerts', {
  name: 'Telegram topic alerts',
  chatId: requireEnv('CHECKLY_TELEGRAM_CHAT_ID'),
  apiKey: requireEnv('CHECKLY_TELEGRAM_BOT_TOKEN'),
  messageThreadId: process.env.CHECKLY_TELEGRAM_TOPIC_ID,
})

new ApiCheck('check-with-alerts', {
  name: 'Check with Alerts',
  alertChannels: [emailChannel, slackAppChannel, telegramChannel],
})
```

### Retry strategies

```typescript
import { RetryStrategyBuilder } from 'checkly/constructs'

new ApiCheck('check-with-retries', {
  name: 'Check with Retries',
  retryStrategy: RetryStrategyBuilder.fixedStrategy({
    baseBackoffSeconds: 60,
    maxRetries: 2,
    maxDurationSeconds: 600,
    sameRegion: true,
  }),
})
```

## Check patterns

### Check groups

```typescript
// __checks__/groups.ts
import { CheckGroup } from 'checkly/constructs'

export const criticalChecks = new CheckGroup('critical-checks', {
  name: 'Critical Checks',
  activated: true,
  muted: false,
  locations: ['us-east-1', 'eu-west-1'],
  frequency: 1,
  tags: ['critical'],
  environmentVariables: [
    { key: 'ENV', value: 'production' },
  ],
})

// __checks__/api.check.ts
import { ApiCheck } from 'checkly/constructs'
import { criticalChecks } from './groups'

new ApiCheck('critical-api', {
  name: 'Critical API',
  group: criticalChecks,  // Inherits group settings
  request: {
    url: 'https://api.example.com/health',
    method: 'GET',
  },
})
```

### Environment-specific checks

```typescript
const environment = process.env.NODE_ENV || 'production'

new ApiCheck(`api-check-${environment}`, {
  name: `API Check (${environment})`,
  request: {
    url: `https://api.${environment}.example.com/status`,
    method: 'GET',
  },
  tags: [environment],
})
```

### Shared helpers

```typescript
// __checks__/helpers.ts
import { AssertionBuilder } from 'checkly/constructs'

export const standardAssertions = [
  AssertionBuilder.statusCode().equals(200),
  AssertionBuilder.responseTime().lessThan(500),
]

// __checks__/api.check.ts
import { ApiCheck } from 'checkly/constructs'
import { standardAssertions } from './helpers'

new ApiCheck('api-check', {
  request: {
    url: 'https://api.example.com/status',
    assertions: standardAssertions,
  },
})
```

## Run deployed checks now

`checks run` starts live check sessions immediately for already deployed checks, using their configured locations and alerting rules. It is not the same as `checkly test`, which evaluates project definitions. It has no `--dry-run`, no `--force`, and no confirmation prompt. A live run consumes account usage and may alert real on-call recipients. Require explicit user approval before running it.

Never run `checks run` without a `--check-id` or `--tags` selector because no selector targets every activated deployed check in the account. Use one selector type at a time; combining `--check-id` and `--tags` has unverified server-side selection semantics.

```bash
# Preview tag matches before running. checks list uses singular --tag,
# while checks run uses plural --tags.
checkly checks list --tag production --output json

# Run one or more deployed checks by ID
checkly checks run --check-id <check-id>
checkly checks run --check-id <check-id-1>,<check-id-2> --output json

# Match all tags in one filter; repeat --tags to OR multiple filters
checkly checks run --tags production,api
checkly checks run --tags production,api --tags staging,browser

# Start the selected sessions and exit without waiting for results
checkly checks run --check-id <check-id> --detach
```

Useful controls:

- `--refresh-cache` refreshes the selected-check cache before the run.
- `--timeout <seconds>` controls how long the CLI waits for sessions (default `600`); a timeout does not cancel sessions still running in Checkly.
- `--output table|json|md` selects the result format.
- A completed failed, timed-out, or cancelled session produces a non-zero exit status. A `DEGRADED` session exits `0`, so green CI does not prove every check was fully healthy.
- No matches fail by default. Use `--no-fail-on-no-matching` only when an empty selection is intentionally acceptable.
- `--detach` exits after the sessions start instead of polling for their results; trigger-request failures still return non-zero.

## Inspect deployed checks

Use these commands when you need to inspect checks that are already deployed in Checkly.

### List checks

```bash
checkly checks list
checkly checks list --status failing
checkly checks list --tag production --type PLAYWRIGHT
checkly checks list --search "Homepage" --output json
```

### Get check details

```bash
checkly checks get <check-id>
checkly checks get <check-id> --output json
checkly checks get <check-id> --stats-range last7Days --group-by location
checkly checks get <check-id> --results-limit 20 --filter-status failure
```

Look for `errorGroups`, `rootCause`, or `RCA` in the output when investigating failures. If Rocky AI already evaluated the issue, reuse that context in your diagnosis instead of restating the same first-pass analysis.

For `checks get`, detail and markdown output use an internal field projection for the recent-results table to avoid fetching full result bodies. Use `--output json` when you need complete result payloads; `--result <result-id>` and `--include-attempts` still request the full detail payloads.

### Investigate alerting behavior

Use this read-only flow when a user asks why an alert did or did not fire:

```bash
checkly checks list --output json --limit 100 --search "<check-name>"
checkly checks get <check-id> --output json
checkly api /v1/checks/<check-id>
checkly alert-channels list --output json --limit 100
```

If the raw REST check payload has a non-null `groupId`, fetch groups once and match that ID:

```bash
checkly api /v1/check-groups
```

Analyze only fields actually returned: `activated`, `muted`, `groupId`, `alertSettings`, `useGlobalAlertSettings`, `alertChannelSubscriptions`, `doubleCheck`, and `retryStrategy`. These are REST payload fields, not construct properties: `groupId` and the legacy `doubleCheck` remain API fields even though authoring those properties on constructs is rejected. Inspect both retry fields on existing checks; do not infer that the legacy toggle is absent or disabled merely because it was removed from construct inputs. For channels, explain whether subscriptions are check-local, group-scoped, active, inactive, or unrelated. Do not use write methods, trigger checks, mutate incidents, or probe guessed account/global alerting endpoints. If output only shows `useGlobalAlertSettings: true`, report that global alert settings are selected but their policy details were not available in the inspected CLI/API output.

### Drill into a result or error group

```bash
checkly checks get <check-id> --result <result-id>
checkly checks get <check-id> --result <result-id> --include-attempts
checkly checks get <check-id> --error-group <error-group-id>
```

Use `--include-attempts` with `--result` when retry strategy details matter; the output surfaces individual retry-attempt detail for a selected result.

### Delete a deployed check

**Warning:** `checks delete --force` permanently deletes the deployed check without a confirmation prompt. Run the `--dry-run` form first and get explicit approval for the exact check ID.

```bash
checkly checks delete <check-id> --dry-run
checkly checks delete <check-id> --force
```

Deletion is destructive. Checks managed by a CLI project are recreated on the next deploy, so remove those from project code instead of deleting only the deployed copy. Always run `--dry-run` first and get explicit user approval before running `--force`.

### Result assets

```bash
checkly assets list --check-id <check-id> --result-id <result-id>
checkly assets download --check-id <check-id> --result-id <result-id> --type trace --dir ./checkly-assets
```

Use `checkly-assets` when you need logs, traces, videos, screenshots, pcap captures, reports, or files attached to a failed result.

### View check stats

```bash
checkly checks stats
checkly checks stats --range last7Days --tag production
checkly checks stats <check-id-1> <check-id-2>
checkly checks stats --output json
checkly checks stats --type GRPC
checkly checks stats --type SSL
checkly checks stats --type TRACEROUTE
```

Stats support `GRPC`, `SSL`, and `TRACEROUTE` type filters. Traceroute table output includes a `Hops` column in addition to response-time metrics; use `--output json` for stable machine-readable analytics.

For `checks get --result` and test output, gRPC, SSL, and traceroute failures include type-specific diagnostics when the runner returns them. Look for gRPC status/health/metadata, TLS certificate and handshake fields, or traceroute hops/latency/packet-loss data before treating the failure as a generic connection error. The SSL security-baseline block colors normalized `pass`/`warn`/`fail` verdicts and displays observed scalar values such as minimum TLS version, key size, or a weak cipher suite; treat those observed values as result evidence rather than confusing them with config-time severity.

## Troubleshooting

### Check fails locally but passes in UI

**Solution**: Test in Checkly runtime (not just Playwright):
```bash
checkly test  # Uses Checkly runtime
```

### Environment variables not working

**Solution**:
```typescript
environmentVariables: [
  { key: 'API_KEY', value: process.env.API_KEY!, locked: true },
]
```

### Browser check selector fails

**Solution**: Use more robust selectors:
```typescript
// ❌ Fragile
await page.click('.button')

// ✅ Better
await page.click('button[data-testid="submit"]')
await page.click('text=Submit')
```

## Rocky AI disabled

When `rca run` is refused because Rocky AI is disabled, the CLI reports `Rocky AI is disabled for this account.`, links the account's Rocky AI settings, and exits 1. With `--output json`, inspect `code: "ERR_ROCKY_AI_DISABLED"`. An account owner must enable the feature; changing check definitions or retrying the request does not resolve this account setting.

## Related Skills

- See `checkly-test` to test checks locally
- See `checkly-deploy` to deploy checks
- See `checkly-usage` to inspect the contract-credit usage consumed by deployed `checks run` sessions
- See `checkly-playwright` for full test suites
- See `checkly-advanced` for retry strategies
