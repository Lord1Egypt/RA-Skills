# Reconnect broken accounts

Check every connected account's health, reconnect the ones that need it, and publish again the posts
they failed.

**Sign-in happens only in the user's browser.** The user signs in to the platform on Ampost's page;
nothing from that sign-in is typed into the chat.

## Steps

1. **Check health.** `ampost accounts list --status all --json`. For each account read `status` and
   `health`: `canPost`, `needsReconnect` and `issues[]` (`code`, `severity`, `message`).
2. **Sort the accounts** and show the user a table: platform, username, problem
   (`issues[].message`), fix.
   - `needsReconnect: true` (`TOKEN_EXPIRED`, `MISSING_SCOPE:<scope>`, `REFRESH_TOKEN_EXPIRING`,
     `TOKEN_EXPIRING`, ...): reconnect.
   - `status: "revoked"`: disconnected on purpose or by the platform. Ask before reconnecting.
   - `BOARD_NOT_SELECTED` (Pinterest): no reconnect. `GET /api/accounts/<id>/boards` lists the boards
     ([api-requests.md](api-requests.md)); ask which one and save it with
     `PATCH /api/accounts/<id>/board` and `{ "boardId": "..." }`, or let the user pick it in the
     dashboard.
   - `ACCOUNT_LIMIT_REACHED`: no reconnect helps. The plan's account limit is reached: disconnect
     another account or upgrade.
   - `PLATFORM_COMING_SOON`: no reconnect helps until the platform opens for the user.
   - Healthy accounts: say they are fine.
3. **Reconnect one account at a time.** The simplest way: the user opens the
   [dashboard's connections](https://ampost.io/app/settings/connections?ref=clawhub) and clicks
   Reconnect. From the agent: `POST /api/accounts/connect` with `{ "accountId": "<id>" }` and a new
   idempotency key gives a `connectUrl`. Show it and ask the user to open it and sign in to the same
   account as before (another account fails with `ACCOUNT_MISMATCH` and changes nothing). The account
   keeps its id, so scheduled posts keep pointing at it.
4. **Wait for the result.** `GET /api/accounts/connect/<connectRequestId>` every 2-5 seconds until the
   status is `connected`, `failed` or `expired`. On `failed` or `expired`, show `error.message` as it
   is. If `error.report` is present, offer to report it with `POST /api/feedback`, including the
   request id. `SUPERSEDED` means a newer
   request replaced this one; follow the newer one. `USER_CANCELLED` means the user declined; ask if
   they want to try again.
5. **Check again.** `ampost accounts get <id> --json`: `health.canPost` should be true now.
6. **Publish what failed.** `ampost posts list --status failed --json` and `--status partial` list the
   posts some accounts did not publish. For each post with a failed `platformPosts` entry of the
   reconnected account, offer `ampost posts retry <post-id> --account <account-id> --wait --json`.
   Retry only after the user agrees, since it publishes. Report each account's new status.

## Edge cases

- **Free plan, account used by another Ampost account** (or disconnected there less than 30 days ago):
  `SOCIAL_ACCOUNT_IN_USE`. A reconnect within the same Ampost account is always allowed; a paid plan can connect it.
- **Instagram and Threads** have no revoke endpoint. After a disconnect
  (`ampost accounts disconnect <id>`) the user removes Ampost in the platform's own settings.
